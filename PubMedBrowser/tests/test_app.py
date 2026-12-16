from unittest.mock import patch
from datetime import date

from pubmed_browser.app import create_app
from pubmed_browser.graph import (
    _edge_linewidth,
    render_publication_chart,
    render_term_graph,
    render_term_publication_chart,
)
from pubmed_browser.pubmed import (
    PubMedError,
    publication_counts,
    publication_counts_by_term,
    query_terms,
    search_pubmed,
    term_cooccurrence_counts,
)


def test_homepage_renders_search_form():
    app = create_app()
    response = app.test_client().get("/")

    assert response.status_code == 200
    assert b"PubMed Browser" in response.data
    assert b'name="q"' in response.data
    assert b'<html lang="nl">' in response.data
    assert b'\xf0\x9f\x87\xb3\xf0\x9f\x87\xb1 NL' in response.data
    assert b"Wat kun je zoeken?" in response.data
    assert b"breast cancer immunotherapy" in response.data
    assert b'id="search-progress"' in response.data
    assert b"PubMed doorzoeken..." in response.data


@patch("pubmed_browser.app.publication_counts")
@patch("pubmed_browser.app.search_pubmed")
def test_whitespace_only_search_shows_initial_hint_without_search(
    mock_search, mock_counts
):
    response = create_app().test_client().get("/?q=%20%20%20")

    assert response.status_code == 200
    assert b"Voer hierboven een zoekopdracht in" in response.data
    mock_search.assert_not_called()
    mock_counts.assert_not_called()


@patch("pubmed_browser.app.publication_counts", return_value=[])
@patch("pubmed_browser.app.search_pubmed", return_value=[])
def test_language_switch_preserves_query_and_translates_page(
    _mock_search, _mock_counts
):
    response = create_app().test_client().get("/?lang=en&q=breast")

    assert response.status_code == 200
    assert b'<html lang="en">' in response.data
    assert b"What can you search for?" in response.data
    assert "Results for “breast”".encode() in response.data
    assert b'href="/?lang=nl&amp;q=breast"' in response.data


def test_unknown_language_defaults_to_dutch():
    response = create_app().test_client().get("/?lang=fr")

    assert b'<html lang="nl">' in response.data
    assert b"Wat kun je zoeken?" in response.data


@patch("pubmed_browser.app.publication_counts", return_value=[])
@patch("pubmed_browser.app.search_pubmed", return_value=[])
def test_search_shows_no_results(mock_search, _mock_counts):
    response = create_app().test_client().get("/?q=heart+health")

    assert response.status_code == 200
    assert b"Geen artikelen gevonden" in response.data
    mock_search.assert_called_once_with("heart health")


@patch(
    "pubmed_browser.app.search_pubmed",
    return_value=[
        {
            "pmid": "12345",
            "title": "Example study",
            "abstract": "Useful findings.",
            "authors": "Ada Lovelace",
            "journal": "Example Journal",
            "publication_date": "2025",
        }
    ],
)
@patch(
    "pubmed_browser.app.publication_counts",
    return_value=[{"year": 2025, "count": 37}],
)
@patch(
    "pubmed_browser.app.render_publication_chart",
    return_value="data:image/png;base64,dGVzdA==",
)
def test_search_displays_articles_and_pubmed_link(
    _mock_chart, _mock_counts, _mock_search
):
    response = create_app().test_client().get("/?q=heart")

    assert response.status_code == 200
    assert b"Example study" in response.data
    assert b"Useful findings." in response.data
    assert b"https://pubmed.ncbi.nlm.nih.gov/12345/" in response.data
    assert b"Artikelen per publicatiejaar" in response.data
    assert b"data:image/png;base64,dGVzdA==" in response.data
    assert b"Artikelen per publicatiejaar: heart." in response.data


@patch(
    "pubmed_browser.app.render_term_graph",
    return_value='<svg class="term-graph-svg"></svg>',
)
@patch(
    "pubmed_browser.app.render_term_publication_chart",
    return_value="data:image/png;base64,terms",
)
@patch(
    "pubmed_browser.app.publication_counts_by_term",
    return_value={
        "heart": [{"year": 2025, "count": 12}],
        "health": [{"year": 2025, "count": 8}],
    },
)
@patch(
    "pubmed_browser.app.term_cooccurrence_counts",
    return_value={("heart", "health"): 5},
)
@patch("pubmed_browser.app.search_pubmed", return_value=[])
def test_multiword_search_shows_term_chart_and_graph(
    _mock_search, _mock_cooccurrences, mock_term_counts, _mock_chart, _mock_graph
):
    response = create_app().test_client().get("/?q=heart+health")

    assert response.status_code == 200
    assert b"Artikelen per publicatiejaar en zoekterm" in response.data
    assert b"Zoektermgrafiek" in response.data
    assert b"termen die samen in PubMed-artikelen voorkomen" in response.data
    assert b"Dikkere lijnen" in response.data
    assert b'id="graph-details"' in response.data
    assert b"Selecteer een knoop om de termgegevens te bekijken." in response.data
    assert b'"term": "heart"' in response.data
    assert b"data:image/png;base64,terms" in response.data
    assert b'<svg class="term-graph-svg"></svg>' in response.data
    mock_term_counts.assert_called_once_with(["heart", "health"])


@patch("pubmed_browser.app.search_pubmed", side_effect=PubMedError("Service unavailable"))
def test_search_shows_api_error(_mock_search):
    response = create_app().test_client().get("/?q=heart")

    assert response.status_code == 200
    assert b"Service unavailable" in response.data


@patch(
    "pubmed_browser.pubmed._read_url",
    side_effect=[
        b'{"esearchresult":{"idlist":["12345"]}}',
        b"""<PubmedArticleSet>
        <PubmedArticle><MedlineCitation><PMID>12345</PMID><Article>
          <ArticleTitle>Example &amp; study</ArticleTitle>
          <Abstract><AbstractText>Useful findings.</AbstractText></Abstract>
          <AuthorList><Author><ForeName>Ada</ForeName><LastName>Lovelace</LastName></Author></AuthorList>
          <Journal><Title>Example Journal</Title><JournalIssue><PubDate><Year>2025</Year></PubDate></JournalIssue></Journal>
        </Article></MedlineCitation></PubmedArticle>
        </PubmedArticleSet>""",
    ],
)
def test_search_parses_article_metadata(_mock_read_url):
    results = search_pubmed("heart health")

    assert results == [
        {
            "pmid": "12345",
            "title": "Example & study",
            "abstract": "Useful findings.",
            "authors": "Ada Lovelace",
            "journal": "Example Journal",
            "publication_date": "2025",
        }
    ]


@patch("pubmed_browser.pubmed._read_url", return_value=b'{"esearchresult":{"idlist":[]}}')
def test_empty_search_does_not_fetch_article_details(mock_read_url):
    assert search_pubmed("no matching article") == []
    mock_read_url.assert_called_once()


@patch(
    "pubmed_browser.pubmed._read_url",
    side_effect=[
        b'{"esearchresult":{"count":"17"}}',
        b'{"esearchresult":{"count":"23"}}',
    ],
)
def test_publication_counts_returns_counts_for_each_year(_mock_read_url):
    counts = publication_counts("heart", years=2)
    current_year = date.today().year

    assert counts == [
        {"year": current_year - 1, "count": 17},
        {"year": current_year, "count": 23},
    ]


def test_query_terms_deduplicates_without_changing_original_order():
    assert query_terms("Heart health heart") == ["Heart", "health"]


@patch("pubmed_browser.pubmed.time.sleep")
@patch(
    "pubmed_browser.pubmed.publication_counts",
    side_effect=[
        [{"year": 2024, "count": 12}],
        [{"year": 2024, "count": 8}],
    ],
)
def test_publication_counts_by_term_collects_each_term(
    mock_publication_counts, _mock_sleep
):
    assert publication_counts_by_term(["heart", "health"], years=1) == {
        "heart": [{"year": 2024, "count": 12}],
        "health": [{"year": 2024, "count": 8}],
    }
    assert [call.args[0] for call in mock_publication_counts.call_args_list] == [
        "heart",
        "health",
    ]


@patch("pubmed_browser.pubmed.time.sleep")
@patch(
    "pubmed_browser.pubmed._read_url",
    side_effect=[
        b'{"esearchresult":{"count":"42"}}',
        b'{"esearchresult":{"count":"7"}}',
        b'{"esearchresult":{"count":"0"}}',
    ],
)
def test_term_cooccurrence_counts_searches_each_pair(
    mock_read_url, _mock_sleep
):
    counts = term_cooccurrence_counts(["53", "cancer", "BRCA1"])

    assert counts == {
        ("53", "cancer"): 42,
        ("53", "BRCA1"): 7,
        ("cancer", "BRCA1"): 0,
    }
    query = mock_read_url.call_args_list[0].args[0].split("term=")[1].split("&")[0]
    assert query == "%2853%29+AND+%28cancer%29"


def test_render_publication_chart_returns_png_data_uri():
    chart = render_publication_chart(
        [{"year": 2024, "count": 12}, {"year": 2025, "count": 28}]
    )

    assert chart.startswith("data:image/png;base64,")


def test_publication_chart_supports_dutch_labels():
    chart = render_publication_chart([{"year": 2025, "count": 12}], language="nl")

    assert chart.startswith("data:image/png;base64,")


def test_render_term_charts_returns_png_data_uris():
    term_counts = {
        "heart": [{"year": 2024, "count": 12}, {"year": 2025, "count": 19}],
        "health": [{"year": 2024, "count": 8}, {"year": 2025, "count": 15}],
    }

    assert render_term_publication_chart(term_counts, language="nl").startswith(
        "data:image/png;base64,"
    )
    graph = render_term_graph(["heart", "health"], {("heart", "health"): 10})
    assert graph.startswith('<svg class="term-graph-svg"')
    assert 'role="button" tabindex="0"' in graph
    assert 'data-term-index="0"' in graph
    assert ">10</text>" in graph
    assert _edge_linewidth(10, 100) > _edge_linewidth(5, 100)


def test_render_term_graph_escapes_search_terms():
    graph = render_term_graph(["<script>", "health"], {})

    assert "&lt;script&gt;" in graph
    assert "<script>" not in graph
