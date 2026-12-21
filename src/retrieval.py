"""Pieces shared by methods 2 and 3: the PubMed query generator and the formatting of retrieved abstracts."""
import json

from common import build_content, call_model, usage_record
from prompts import QUERY_INSTRUCTION, SYSTEM_QUERY_WRITER


def generate_query(client, row, effort, method):
    """One model call (question without answer choices + images) that returns (PubMed query, token usage)."""
    messages = [
        {"role": "system", "content": SYSTEM_QUERY_WRITER},
        {"role": "user", "content": build_content(row, QUERY_INSTRUCTION, with_options=False)},
    ]
    r = call_model(client, messages, effort, row["id"], method)
    return json.loads(r.choices[0].message.content)["query"], usage_record(r)


def format_evidence(records):
    if not records:
        return "\n\nNo PubMed abstracts were found for this question."
    abstracts = "\n\n".join(f"[PMID {r['pmid']}] {r['title']}\n{r['abstract']}" for r in records)
    return "\n\nRetrieved PubMed abstracts:\n\n" + abstracts
