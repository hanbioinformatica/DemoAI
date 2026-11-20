# PubMed Browser

A small Flask web app for searching PubMed and viewing article abstracts.
Search results come from the NCBI E-utilities API.
Multiword searches also show annual per-term counts and a color-indexed graph
with edges weighted by how many PubMed articles match both terms.
The interface is available in Dutch (default) and English.

## Run locally

From this directory, create and activate a virtual environment, then install
the app:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install .
pubmed-browser
```

Open <http://127.0.0.1:5000> in your browser. You can also start the app with
`python -m pubmed_browser`.

To identify requests to NCBI, optionally set `PUBMED_EMAIL` to your contact
email. Set `PUBMED_TOOL` to override the default tool name. Set
`PUBMED_API_KEY` to an NCBI API key for a higher request limit.

## Tests

```bash
python -m pip install ".[dev]"
pytest
```
