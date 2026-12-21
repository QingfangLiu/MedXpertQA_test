"""Method 1: direct answer. Question + all images go to the model, no external evidence.

Usage: python src/direct_answer.py [reasoning_effort] [split] [run] [resume]   (defaults: medium, dev)
Reads data/<split>.jsonl, writes results/<split>/direct/<effort>.jsonl.
With a run number (e.g. 1), the method is named direct-1 and results go to results/<split>/direct-1/, so repeat runs never overwrite earlier ones.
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
from prompts import DIRECT_INSTRUCTION, SYSTEM_DIRECT


def answer_direct(client, row, effort, method):
    """Return (predicted letter, token usage) for one question."""
    messages = [
        {"role": "system", "content": SYSTEM_DIRECT},
        {"role": "user", "content": build_content(row, DIRECT_INSTRUCTION)},
    ]
    r = call_model(client, messages, effort, row["id"], method)
    return json.loads(r.choices[0].message.content)["answer"], usage_record(r)


def main():
    effort = sys.argv[1] if len(sys.argv) > 1 else "medium"
    split = sys.argv[2] if len(sys.argv) > 2 else "dev"
    resume = "resume" in sys.argv[3:]
    run = [a for a in sys.argv[3:] if a != "resume"]
    method = f"direct-{run[0]}" if run else "direct"  # a run number gives a separate method name, e.g. direct-1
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
                predicted, usage = answer_direct(client, row, effort, method)
            except BadRequestError as e:
                if e.code != "content_policy_violation":
                    raise
                out.write(json.dumps({"id": row["id"], "method": method, "reasoning_effort": effort, "predicted": None, "skipped": e.code}) + "\n")
                print(row["id"], "skipped:", e.code)
                continue
            record = {"id": row["id"], "method": method, "reasoning_effort": effort, "predicted": predicted, **usage}
            out.write(json.dumps(record) + "\n")
            run_cost += cost_usd(usage)
            if split == "dev":
                correct += predicted == row["label"]
                print(row["id"], "predicted:", predicted, "label:", row["label"], usage["prompt_tokens"], usage["completion_tokens"], f"${cost_usd(usage):.4f}")
            else:
                print(row["id"], "predicted:", predicted, usage["prompt_tokens"], usage["completion_tokens"], f"${cost_usd(usage):.4f}")

    if split == "dev":
        print(f"dev accuracy ({effort}): {correct}/{len(rows)}")
    print_cost_summary(run_cost)


if __name__ == "__main__":
    main()
