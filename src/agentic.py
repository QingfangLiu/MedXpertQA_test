"""Method 3: agentic retrieval. The model decides whether to search, answer, or revise its query after
reading the results, with at most MAX_SEARCHES PubMed searches per question.

Usage: python src/agentic.py [reasoning_effort] [split]   (defaults: medium, dev)
Reads data/<split>.jsonl, writes results/<split>/agentic/<effort>.jsonl.
On the test split, labels and accuracy are not printed.
"""
import json
import sys

from common import (
    RESULTS_DIR,
    build_content,
    call_model,
    cost_usd,
    load_rows,
    make_client,
    print_cost_summary,
    usage_record,
)
from pubmed import save_retrieval, search_pubmed
from retrieval import QUERY_STYLE, format_evidence

MAX_SEARCHES = 2

FIRST_INSTRUCTION = (
    "Answer the following multiple-choice medical question. The images referred to in the question are "
    f"attached. You may search PubMed (at most {MAX_SEARCHES} searches in total) before answering. Reply with "
    'JSON only: either {"action": "answer", "answer": "<letter>", "cited_pmids": []} to answer now, or '
    '{"action": "search", "query": "<PubMed search query>"} to search PubMed first. ' + QUERY_STYLE + "\n\n"
)
ANSWER_FORMAT = '{"action": "answer", "answer": "<letter>", "cited_pmids": ["<pmid>", ...]}'
AFTER_SEARCH = (
    "PubMed abstracts from your search follow. They may or may not be relevant, so use them only if they "
    "help. You may now answer, or revise your query ({left} search left). Reply with JSON only: "
    + ANSWER_FORMAT
    + ", listing in cited_pmids the PMIDs of the abstracts you relied on (or []), or "
    '{"action": "search", "query": "<revised PubMed query, 3 to 6 keywords>"}.'
)
AFTER_LAST_SEARCH = (
    "PubMed abstracts from your last search follow. No searches are left, so answer now. Reply with JSON "
    "only: " + ANSWER_FORMAT + ", listing in cited_pmids the PMIDs of the abstracts you relied on (or [])."
)


def answer_agentic(client, row, effort, split):
    """Return (result fields, token usage summed over all model calls) for one question."""
    messages = [{"role": "user", "content": build_content(row, FIRST_INSTRUCTION)}]
    searches = []  # (query, records) for each search made
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}

    for turn in range(MAX_SEARCHES + 1):
        r = call_model(client, messages, effort, row["id"], "agentic")
        usage = {k: usage[k] + v for k, v in usage_record(r).items()}
        text = r.choices[0].message.content
        reply = json.loads(text)
        if reply["action"] == "answer":
            break

        query = reply["query"]
        records = search_pubmed(query)
        searches.append((query, records))

        left = MAX_SEARCHES - len(searches)
        note = AFTER_SEARCH.replace("{left}", str(left)) if left else AFTER_LAST_SEARCH
        messages += [
            {"role": "assistant", "content": text},
            {"role": "user", "content": note + format_evidence(records)},
        ]

    save_retrieval(split, "agentic", row["id"], searches, reply["cited_pmids"])
    result = {
        "predicted": reply["answer"],
        "search_queries": [query for query, _ in searches],
        "pmids_retrieved": [rec["pmid"] for _, records in searches for rec in records],
        "pmids_cited": reply["cited_pmids"],
    }
    return result, usage


def main():
    effort = sys.argv[1] if len(sys.argv) > 1 else "medium"
    split = sys.argv[2] if len(sys.argv) > 2 else "dev"
    out_path = RESULTS_DIR / split / "agentic" / f"{effort}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    client = make_client()
    rows = load_rows(split)
    correct = 0
    run_cost = 0
    with open(out_path, "w") as out:
        for row in rows:
            result, usage = answer_agentic(client, row, effort, split)
            record = {"id": row["id"], "method": "agentic", "reasoning_effort": effort, **result, **usage}
            out.write(json.dumps(record) + "\n")
            run_cost += cost_usd(usage)
            if split == "dev":
                correct += result["predicted"] == row["label"]
                print(row["id"], "predicted:", result["predicted"], "label:", row["label"], f"${cost_usd(usage):.4f}", f"searches: {len(result['search_queries'])}")
            else:
                print(row["id"], "predicted:", result["predicted"], f"${cost_usd(usage):.4f}", f"searches: {len(result['search_queries'])}")
            for query in result["search_queries"]:
                print("   query:", query)
            print("   retrieved:", result["pmids_retrieved"], "cited:", result["pmids_cited"])

    if split == "dev":
        print(f"dev accuracy ({effort}): {correct}/{len(rows)}")
    print_cost_summary(run_cost)


if __name__ == "__main__":
    main()
