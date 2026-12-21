"""Method 2: one-step retrieval. The model writes one PubMed query, we retrieve up to 3 abstracts,
and the model answers with the question, images and abstracts.

Usage: python src/one_step.py [reasoning_effort] [split] [resume]   (defaults: medium, dev)
Reads data/<split>.jsonl, writes results/<split>/one_step/<effort>.jsonl.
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
from prompts import ONE_STEP_INSTRUCTION, SYSTEM_ONE_STEP
from pubmed import save_retrieval, search_pubmed
from retrieval import format_evidence, generate_query


def answer_one_step(client, row, effort, split):
    """Return (result fields, token usage summed over both model calls) for one question."""
    query, query_usage = generate_query(client, row, effort, "one_step")
    records = search_pubmed(query)
    content = build_content(row, ONE_STEP_INSTRUCTION) + [{"type": "text", "text": format_evidence(records)}]
    messages = [{"role": "system", "content": SYSTEM_ONE_STEP}, {"role": "user", "content": content}]
    r = call_model(client, messages, effort, row["id"], "one_step")
    reply = json.loads(r.choices[0].message.content)
    save_retrieval(split, "one_step", row["id"], [(query, records)], reply["cited_pmids"])
    answer_usage = usage_record(r)
    result = {
        "predicted": reply["answer"],
        "search_queries": [query],
        "pmids_retrieved": [rec["pmid"] for rec in records],
        "pmids_cited": reply["cited_pmids"],
    }
    return result, {k: query_usage[k] + answer_usage[k] for k in query_usage}


def main():
    effort = sys.argv[1] if len(sys.argv) > 1 else "medium"
    split = sys.argv[2] if len(sys.argv) > 2 else "dev"
    out_path = RESULTS_DIR / split / "one_step" / f"{effort}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    client = make_client()
    rows = load_rows(split)
    resume = len(sys.argv) > 3 and sys.argv[3] == "resume"
    done = {json.loads(line)["id"] for line in open(out_path)} if resume else set()
    correct = 0
    run_cost = 0
    with open(out_path, "a" if resume else "w") as out:
        for row in rows:
            if row["id"] in done:
                continue
            try:
                result, usage = answer_one_step(client, row, effort, split)
            except BadRequestError as e:
                if e.code != "content_policy_violation":
                    raise
                out.write(json.dumps({"id": row["id"], "method": "one_step", "reasoning_effort": effort, "predicted": None, "skipped": e.code}) + "\n")
                print(row["id"], "skipped:", e.code)
                continue
            record = {"id": row["id"], "method": "one_step", "reasoning_effort": effort, **result, **usage}
            out.write(json.dumps(record) + "\n")
            run_cost += cost_usd(usage)
            if split == "dev":
                correct += result["predicted"] == row["label"]
                print(row["id"], "predicted:", result["predicted"], "label:", row["label"], f"${cost_usd(usage):.4f}")
            else:
                print(row["id"], "predicted:", result["predicted"], f"${cost_usd(usage):.4f}")
            print("   query:", result["search_queries"][0])
            print("   retrieved:", result["pmids_retrieved"], "cited:", result["pmids_cited"])

    if split == "dev":
        print(f"dev accuracy ({effort}): {correct}/{len(rows)}")
    print_cost_summary(run_cost)


if __name__ == "__main__":
    main()
