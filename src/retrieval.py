"""Pieces shared by methods 2 and 3: the PubMed query generator and the formatting of retrieved abstracts."""
import json

from common import build_content, call_model, usage_record

# Query-writing guidance shared by method 2's query generator and method 3's first prompt.
QUERY_STYLE = (
    "Use 3 to 6 specific medical keywords (for example the suspected diagnosis, finding, procedure or "
    "drug), not a full sentence."
)
QUERY_INSTRUCTION = (
    "You are helping answer a multiple-choice medical question by searching PubMed. The images referred to "
    "in the question are attached. Write one PubMed search query likely to find literature that helps answer "
    "it. " + QUERY_STYLE + ' Reply with JSON only, in the form {"query": "<search query>"}.\n\n'
)


def generate_query(client, row, effort, method):
    """One model call (question + images) that returns (PubMed query, token usage)."""
    messages = [{"role": "user", "content": build_content(row, QUERY_INSTRUCTION)}]
    r = call_model(client, messages, effort, row["id"], method)
    return json.loads(r.choices[0].message.content)["query"], usage_record(r)


def format_evidence(records):
    if not records:
        return "\n\nNo PubMed abstracts were found for this question."
    abstracts = "\n\n".join(f"[PMID {r['pmid']}] {r['title']}\n{r['abstract']}" for r in records)
    return "\n\nRetrieved PubMed abstracts:\n\n" + abstracts
