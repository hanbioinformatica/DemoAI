import json
import os
import time
from datetime import date
from itertools import combinations
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


class PubMedError(Exception):
    """Raised when the PubMed API cannot return usable search results."""


def _read_url(url: str) -> bytes:
    request = Request(
        url,
        headers={"User-Agent": "PubMedBrowser/0.1 (Python web application)"},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=15) as response:
                return response.read()
        except HTTPError as error:
            if error.code not in (429, 503) or attempt == 2:
                raise
            retry_after = error.headers.get("Retry-After")
            try:
                delay = max(float(retry_after), 1.0) if retry_after else 1.0 * (attempt + 1)
            except (TypeError, ValueError):
                delay = 1.0 * (attempt + 1)
            time.sleep(delay)


def _api_parameters() -> dict[str, str]:
    parameters = {"tool": os.getenv("PUBMED_TOOL", "PubMedBrowser")}
    email = os.getenv("PUBMED_EMAIL")
    if email:
        parameters["email"] = email
    api_key = os.getenv("PUBMED_API_KEY")
    if api_key:
        parameters["api_key"] = api_key
    return parameters


def _text(element: ET.Element | None) -> str:
    if element is None:
        return ""
    return " ".join(" ".join(element.itertext()).split())


def _article_data(article: ET.Element) -> dict[str, str]:
    pmid = _text(article.find(".//PMID"))
    title = _text(article.find(".//ArticleTitle")) or "Untitled article"
    abstract_parts = [
        _text(part) for part in article.findall(".//Abstract/AbstractText")
    ]
    abstract = " ".join(part for part in abstract_parts if part)

    authors = []
    for author in article.findall(".//AuthorList/Author"):
        name = _text(author.find("CollectiveName"))
        if not name:
            name = " ".join(
                part
                for part in (
                    _text(author.find("ForeName")),
                    _text(author.find("LastName")),
                )
                if part
            )
        if name:
            authors.append(name)

    journal = _text(article.find(".//Journal/Title"))
    publication_date = _text(article.find(".//JournalIssue/PubDate"))
    return {
        "pmid": pmid,
        "title": title,
        "abstract": abstract,
        "authors": ", ".join(authors),
        "journal": journal,
        "publication_date": publication_date,
    }


def search_pubmed(query: str, limit: int = 20) -> list[dict[str, str]]:
    parameters = {
        "db": "pubmed",
        "term": query,
        "retmax": str(limit),
        "retmode": "json",
        **_api_parameters(),
    }
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
    try:
        search_data = json.loads(_read_url(search_url + urlencode(parameters)))
        ids = search_data["esearchresult"]["idlist"]
        if not isinstance(ids, list) or not all(
            isinstance(pmid, str) and pmid.isdigit() for pmid in ids
        ):
            raise ValueError("Invalid PubMed search response")
        if not ids:
            return []

        fetch_parameters = {
            "db": "pubmed",
            "id": ",".join(ids),
            "retmode": "xml",
            **_api_parameters(),
        }
        fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"
        xml_data = _read_url(fetch_url + urlencode(fetch_parameters))
        articles = ET.fromstring(xml_data).findall(".//PubmedArticle")
    except (
        HTTPError,
        URLError,
        TimeoutError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
        ET.ParseError,
    ) as error:
        raise PubMedError(
            "PubMed could not be reached or returned an invalid response. Please try again."
        ) from error

    return [_article_data(article) for article in articles]


def _search_count(query: str, **filters: str) -> int:
    parameters = {
        "db": "pubmed",
        "term": query,
        "retmax": "0",
        "retmode": "json",
        **filters,
        **_api_parameters(),
    }
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
    try:
        search_data = json.loads(_read_url(search_url + urlencode(parameters)))
        count = search_data["esearchresult"]["count"]
        if not isinstance(count, str) or not count.isdigit():
            raise ValueError("Invalid PubMed count response")
    except (
        HTTPError,
        URLError,
        TimeoutError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as error:
        raise PubMedError(
            "PubMed could not be reached or returned an invalid response. Please try again."
        ) from error
    return int(count)


def publication_counts(query: str, years: int = 10) -> list[dict[str, int]]:
    current_year = date.today().year
    counts = []

    for index, year in enumerate(
        range(current_year - years + 1, current_year + 1)
    ):
        if index:
            time.sleep(0.35)
        count = _search_count(
            query,
            datetype="pdat",
            mindate=str(year),
            maxdate=str(year),
        )
        counts.append({"year": year, "count": count})

    return counts


def query_terms(query: str) -> list[str]:
    terms = []
    seen = set()
    for term in query.split():
        normalized_term = term.casefold()
        if normalized_term not in seen:
            terms.append(term)
            seen.add(normalized_term)
    return terms


def publication_counts_by_term(
    terms: list[str], years: int = 10
) -> dict[str, list[dict[str, int]]]:
    counts_by_term = {}
    for index, term in enumerate(terms):
        if index:
            time.sleep(0.35)
        counts_by_term[term] = publication_counts(term, years)
    return counts_by_term


def term_cooccurrence_counts(terms: list[str]) -> dict[tuple[str, str], int]:
    counts = {}
    for index, pair in enumerate(combinations(terms, 2)):
        if index:
            time.sleep(0.35)
        first_term, second_term = pair
        query = f"({first_term}) AND ({second_term})"
        counts[pair] = _search_count(query)
    return counts
