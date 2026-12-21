"""Method 3: agentic retrieval. The model decides whether to search, answer, or revise its query after
reading the results, with at most MAX_SEARCHES PubMed searches per question.

Usage: python src/agentic.py [reasoning_effort] [split] [run] [resume]   (defaults: medium, dev)
Reads data/<split>.jsonl, writes results/<split>/agentic/<effort>.jsonl.
With a run number (e.g. 1), the method is named agentic-1 and results go to results/<split>/agentic-1/, so repeat runs never overwrite earlier ones.
With "resume", questions already in the output file are skipped and new results are appended.
Questions rejected by the content filter are recorded with predicted null and skipped.
On the test split, labels and accuracy are not printed.
"""
import json
import sys

from openai import BadRequestError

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
from prompts import AGENTIC_AFTER_LAST_SEARCH, AGENTIC_AFTER_SEARCH, AGENTIC_FIRST, MAX_SEARCHES, SYSTEM_AGENTIC
from pubmed import save_retrieval, search_pubmed
from retrieval import format_evidence


def answer_agentic(client, row, effort, split, method):
    """Return (result fields, token usage summed over all model calls) for one question."""
    messages = [
        {"role": "system", "content": SYSTEM_AGENTIC},
        {"role": "user", "content": build_content(row, AGENTIC_FIRST)},
    ]
    searches = []  # (query, records) for each search made
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}

    for turn in range(MAX_SEARCHES + 1):
        r = call_model(client, messages, effort, row["id"], method)
        usage = {k: usage[k] + v for k, v in usage_record(r).items()}
        text = r.choices[0].message.content
        reply = json.loads(text)
        if turn == 0:
            first_reason = reply["reason"]  # why the model answered or searched on its first reply
        if reply["action"] == "answer":
            break

        query = reply["query"]
        records = search_pubmed(query)
        searches.append((query, records))

        left = MAX_SEARCHES - len(searches)
        note = AGENTIC_AFTER_SEARCH.replace("{left}", str(left)) if left else AGENTIC_AFTER_LAST_SEARCH
        messages += [
            {"role": "assistant", "content": text},
            {"role": "user", "content": note + format_evidence(records)},
        ]

    save_retrieval(split, method, row["id"], searches, reply["cited_pmids"])
    result = {
        "predicted": reply["answer"],
        "first_reason": first_reason,
        "search_queries": [query for query, _ in searches],
        "pmids_retrieved": [rec["pmid"] for _, records in searches for rec in records],
        "pmids_cited": reply["cited_pmids"],
    }
    return result, usage


def main():
    effort = sys.argv[1] if len(sys.argv) > 1 else "medium"
    split = sys.argv[2] if len(sys.argv) > 2 else "dev"
    resume = "resume" in sys.argv[3:]
    run = [a for a in sys.argv[3:] if a != "resume"]
    method = f"agentic-{run[0]}" if run else "agentic"  # a run number gives a separate method name, e.g. agentic-1
    out_path = RESULTS_DIR / split / method / f"{effort}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    client = make_client()
    rows = load_rows(split)
    done = {json.loads(line)["id"] for line in open(out_path)} if resume else set()
    correct = 0
    run_cost = 0
    with open(out_path, "a" if resume else "w") as out:
        for row in rows:
            if row["id"] in done:
                continue
            try:
                result, usage = answer_agentic(client, row, effort, split, method)
            except BadRequestError as e:
                if e.code != "content_policy_violation":
                    raise
                out.write(json.dumps({"id": row["id"], "method": method, "reasoning_effort": effort, "predicted": None, "skipped": e.code}) + "\n")
                print(row["id"], "skipped:", e.code)
                continue
            record = {"id": row["id"], "method": method, "reasoning_effort": effort, **result, **usage}
            out.write(json.dumps(record) + "\n")
            run_cost += cost_usd(usage)
            if split == "dev":
                correct += result["predicted"] == row["label"]
                print(row["id"], "predicted:", result["predicted"], "label:", row["label"], f"${cost_usd(usage):.4f}", f"searches: {len(result['search_queries'])}")
            else:
                print(row["id"], "predicted:", result["predicted"], f"${cost_usd(usage):.4f}", f"searches: {len(result['search_queries'])}")
            print("   reason:", result["first_reason"])
            for query in result["search_queries"]:
                print("   query:", query)
            print("   retrieved:", result["pmids_retrieved"], "cited:", result["pmids_cited"])

    if split == "dev":
        print(f"dev accuracy ({effort}): {correct}/{len(rows)}")
    print_cost_summary(run_cost)


if __name__ == "__main__":
    main()
