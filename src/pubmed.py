"""PubMed search through NCBI E-utilities, shared by methods 2 and 3.

search_pubmed(query) returns up to 3 {pmid, title, abstract} records. Each NCBI request is tried up to
ATTEMPTS times before the error is raised.
save_retrieval(...) writes what was retrieved for one question to pubmed_retrieved/<split>/<method>/<id>.md.
"""
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TOOL = "medxpertqa_take_home"
RETRIEVED_DIR = Path(__file__).parent.parent / "pubmed_retrieved"
SECONDS_BETWEEN_REQUESTS = 0.4  # NCBI allows about 3 requests per second without an API key
ATTEMPTS = 3  # NCBI sometimes returns a transient error (e.g. HTTP 400) that works on a second try
SECONDS_BETWEEN_ATTEMPTS = 3


def _get(endpoint, **params):
    for attempt in range(1, ATTEMPTS + 1):
        time.sleep(SECONDS_BETWEEN_REQUESTS)
        try:
            r = requests.get(BASE_URL + endpoint, params={"tool": TOOL, **params}, timeout=30)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if attempt == ATTEMPTS:
                raise
            print(f"   PubMed request failed ({e}); retrying ({attempt}/{ATTEMPTS - 1})")
            time.sleep(SECONDS_BETWEEN_ATTEMPTS)


def _fetch_records(pmids):
    root = ET.fromstring(_get("efetch.fcgi", db="pubmed", id=",".join(pmids), retmode="xml").content)
    records = {}
    # Journal papers are <PubmedArticle>, StatPearls and other book entries are <PubmedBookArticle>.
    for article in root:
        pmid = article.find(".//PMID").text
        title = "".join(article.find(".//ArticleTitle").itertext())
        parts = []
        for t in article.findall(".//Abstract/AbstractText"):
            text = "".join(t.itertext())
            parts.append(f"{t.get('Label')}: {text}" if t.get("Label") else text)
        records[pmid] = {"pmid": pmid, "title": title, "abstract": "\n".join(parts)}
    return records


def search_pubmed(query, retmax=3):
    r = _get("esearch.fcgi", db="pubmed", term=f"({query}) AND hasabstract", retmax=retmax, sort="relevance", retmode="json")
    pmids = r.json()["esearchresult"]["idlist"]
    if not pmids:
        return []
    records = _fetch_records(pmids)
    return [records[p] for p in pmids]


def save_retrieval(split, method, row_id, searches, cited):
    """searches: list of (query, records), one per search made for this question."""
    lines = [f"# {row_id} ({method})"]
    if not searches:
        lines += ["", "No searches made."]
    for i, (query, records) in enumerate(searches, 1):
        lines += ["", f"## Search {i}", f"Query: {query}"]
        if not records:
            lines += ["", "No abstracts found."]
        for rec in records:
            lines += ["", f"### PMID {rec['pmid']}: {rec['title']}", rec["abstract"]]
    lines += ["", "Cited by the model: " + (", ".join(str(c) for c in cited) or "none")]
    path = RETRIEVED_DIR / split / method / f"{row_id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
