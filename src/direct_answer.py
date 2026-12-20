"""Method 1: direct answer. Question + all images go to the model, no external evidence.

Usage: python src/direct_answer.py [reasoning_effort]   (default: medium)
Reads data/dev.jsonl, writes results/dev/direct/<effort>.jsonl.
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

INSTRUCTION = (
    "Answer the following multiple-choice medical question. The images referred to in the "
    'question are attached. Reply with JSON only, in the form {"answer": "<letter>"}.\n\n'
)


def answer_direct(client, row, effort):
    """Return (predicted letter, token usage) for one question."""
    messages = [{"role": "user", "content": build_content(row, INSTRUCTION)}]
    r = call_model(client, messages, effort, row["id"], "direct")
    return json.loads(r.choices[0].message.content)["answer"], usage_record(r)


def main():
    effort = sys.argv[1] if len(sys.argv) > 1 else "medium"
    out_path = RESULTS_DIR / "dev" / "direct" / f"{effort}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    client = make_client()
    rows = load_rows("dev")
    correct = 0
    run_cost = 0
    with open(out_path, "w") as out:
        for row in rows:
            predicted, usage = answer_direct(client, row, effort)
            record = {"id": row["id"], "method": "direct", "reasoning_effort": effort, "predicted": predicted, **usage}
            out.write(json.dumps(record) + "\n")
            correct += predicted == row["label"]
            run_cost += cost_usd(usage)
            print(row["id"], "predicted:", predicted, "label:", row["label"], usage["prompt_tokens"], usage["completion_tokens"], f"${cost_usd(usage):.4f}")

    print(f"dev accuracy ({effort}): {correct}/{len(rows)}")
    print_cost_summary(run_cost)


if __name__ == "__main__":
    main()
