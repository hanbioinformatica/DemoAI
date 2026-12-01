import os

from flask import Flask, render_template, request

TRANSLATIONS = {
    "nl": {
        "eyebrow": "LITERATUUR ZOEKEN",
        "subtitle": "Doorzoek biomedische literatuur in PubMed.",
        "search_label": "Zoeken in PubMed",
        "search_placeholder": "Onderwerp, auteur of PMID",
        "search_button": "Zoeken",
        "searching": "Zoeken...",
        "search_progress": "PubMed doorzoeken...",
        "pubmed_error": "PubMed is niet bereikbaar of heeft een ongeldig antwoord gegeven. Probeer het opnieuw.",
        "guidance_title": "Wat kun je zoeken?",
        "guidance": "Zoek op een biomedisch onderwerp, auteursnaam of PMID. Meerdere woorden tonen ook aantallen per term en artikelen waarin termen samen voorkomen.",
        "example_topic": "Onderwerp",
        "example_author": "Auteur",
        "example_pmid": "PMID",
        "results_for": "Resultaten voor",
        "articles_by_year": "Artikelen per publicatiejaar",
        "annual_matches": "Jaarlijkse PubMed-resultaten voor",
        "articles_by_term": "Artikelen per publicatiejaar en zoekterm",
        "bar_explanation": "Elke gekleurde balk toont het jaartotaal voor een zoekterm. De legenda koppelt kleuren aan termnummers.",
        "bar_alt": "Gegroepeerde staafgrafiek met jaarlijkse PubMed-resultaten per zoekterm in",
        "term_graph": "Zoektermgrafiek",
        "graph_explanation": "Elke genummerde knoop is een zoekterm. Verbindingen tonen termen die samen in PubMed-artikelen voorkomen. Dikkere lijnen en labels betekenen meer gezamenlijke artikelen. Kleuren en nummers komen overeen met de staafgrafiek.",
        "graph_select_term": "Selecteer een knoop om de termgegevens te bekijken.",
        "graph_details_title": "Termgegevens",
        "graph_total_matches": "Artikelen in de getoonde periode",
        "graph_period": "Periode",
        "graph_related_terms": "Termen die samen voorkomen",
        "graph_no_related_terms": "Geen gezamenlijke artikelen gevonden met andere termen.",
        "article_count": "artikelen",
        "abstract_missing": "Voor dit artikel is geen samenvatting beschikbaar.",
        "no_articles": "Geen artikelen gevonden. Probeer een andere zoekopdracht.",
        "initial_hint": "Voer hierboven een zoekopdracht in om recente PubMed-artikelen te bekijken.",
        "footer": "Zoekresultaten afkomstig van NCBI PubMed.",
        "flag_label": "Taal kiezen",
        "dutch": "Nederlands",
        "english": "Engels",
    },
    "en": {
        "eyebrow": "LITERATURE SEARCH",
        "subtitle": "Search biomedical literature in PubMed.",
        "search_label": "Search PubMed",
        "search_placeholder": "Topic, author, or PMID",
        "search_button": "Search",
        "searching": "Searching...",
        "search_progress": "Searching PubMed...",
        "pubmed_error": "PubMed could not be reached or returned an invalid response. Please try again.",
        "guidance_title": "What can you search for?",
        "guidance": "Search for a biomedical topic, author name, or PMID. Multiple words also show counts per term and articles where terms occur together.",
        "example_topic": "Topic",
        "example_author": "Author",
        "example_pmid": "PMID",
        "results_for": "Results for",
        "articles_by_year": "Articles by publication year",
        "annual_matches": "Annual PubMed matches for",
        "articles_by_term": "Articles by publication year and search term",
        "bar_explanation": "Each colored bar shows the annual count for one term. The legend maps colors to term numbers.",
        "bar_alt": "Grouped bar chart comparing annual PubMed results for each search term in",
        "term_graph": "Search term graph",
        "graph_explanation": "Each numbered node is a search term. Edges connect terms found together in PubMed articles. Thicker edges and labels indicate more matching articles. Colors and indices match the bar chart.",
        "graph_select_term": "Select a node to inspect its term information.",
        "graph_details_title": "Term details",
        "graph_total_matches": "Articles in the displayed period",
        "graph_period": "Period",
        "graph_related_terms": "Co-occurring terms",
        "graph_no_related_terms": "No matching articles were found with the other terms.",
        "article_count": "articles",
        "abstract_missing": "No abstract is available for this article.",
        "no_articles": "No articles found. Try another search.",
        "initial_hint": "Enter a search above to browse recent PubMed articles.",
        "footer": "Search results provided by NCBI PubMed.",
        "flag_label": "Choose language",
        "dutch": "Dutch",
        "english": "English",
    },
}

if __package__:
    from .graph import (
        render_publication_chart,
        render_term_graph,
        render_term_publication_chart,
    )
    from .pubmed import (
        PubMedError,
        publication_counts,
        publication_counts_by_term,
        query_terms,
        search_pubmed,
        term_cooccurrence_counts,
    )
else:
    from graph import (
        render_publication_chart,
        render_term_graph,
        render_term_publication_chart,
    )
    from pubmed import (
        PubMedError,
        publication_counts,
        publication_counts_by_term,
        query_terms,
        search_pubmed,
        term_cooccurrence_counts,
    )


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        query = request.args.get("q", "").strip()
        language = request.args.get("lang", "nl")
        if language not in TRANSLATIONS:
            language = "nl"
        translations = TRANSLATIONS[language]
        results = []
        annual_counts = []
        term_counts = {}
        term_cooccurrences = {}
        graph_data = {"terms": [], "cooccurrences": []}
        chart_image = None
        term_graph_image = None
        error = None

        if query:
            try:
                results = search_pubmed(query)
                terms = query_terms(query)
                if len(terms) > 1:
                    term_counts = publication_counts_by_term(terms)
                    term_cooccurrences = term_cooccurrence_counts(terms)
                    graph_data = {
                        "terms": [
                            {
                                "term": term,
                                "count": sum(item["count"] for item in counts),
                                "years": [item["year"] for item in counts],
                            }
                            for term, counts in term_counts.items()
                        ],
                        "cooccurrences": [
                            {
                                "first": first_term,
                                "second": second_term,
                                "count": count,
                            }
                            for (first_term, second_term), count
                            in term_cooccurrences.items()
                        ],
                    }
                    chart_image = render_term_publication_chart(
                        term_counts, language=language
                    )
                    term_graph_image = render_term_graph(
                        terms, term_cooccurrences, language=language
                    )
                else:
                    annual_counts = publication_counts(query)
                    if annual_counts:
                        chart_image = render_publication_chart(
                            annual_counts, language=language
                        )
            except PubMedError as exception:
                error = str(exception)
                if error == TRANSLATIONS["en"]["pubmed_error"]:
                    error = translations["pubmed_error"]

        return render_template(
            "index.html",
            query=query,
            language=language,
            translations=translations,
            results=results,
            annual_counts=annual_counts,
            term_counts=term_counts,
            term_cooccurrences=term_cooccurrences,
            graph_data=graph_data,
            chart_image=chart_image,
            term_graph_image=term_graph_image,
            error=error,
        )

    return app


def main() -> None:
    app = create_app()
    app.run(
        host=os.getenv("PUBMED_HOST", "127.0.0.1"),
        port=int(os.getenv("PUBMED_PORT", "5000")),
        debug=os.getenv("PUBMED_DEBUG", "").lower() in {"1", "true", "yes"},
    )


if __name__ == "__main__":
    main()
