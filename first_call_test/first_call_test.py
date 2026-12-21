"""One-time test: how often does each method's first (deciding) call choose to search on dev question MM-2000?

Repeats only the first call of method 3 (agentic) and of the modular controller N times each. No PubMed,
no query writer, no follow-up calls. Calls go through common.call_model, so they are appended to
results/usage_log.jsonl under the methods first_call_test_agentic and first_call_test_modular.
Nothing else in the repo is written; per-call output goes to first_call_test_results.jsonl next to this script.

Usage (venv active, Azure env vars set): python first_call_test.py [N] [reasoning_effort]   (defaults: 10, medium)
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).parent.parent
sys.dont_write_bytecode = True  # do not create __pycache__ inside the repo
sys.path.insert(0, str(REPO / "src"))

from common import build_content, call_model, cost_usd, load_rows, make_client, print_cost_summary, usage_record
from prompts import AGENTIC_FIRST, MODULAR_FIRST, SYSTEM_AGENTIC, SYSTEM_MODULAR

QUESTION_ID = "MM-2000"
VARIANTS = {
    "agentic": (SYSTEM_AGENTIC, AGENTIC_FIRST),
    "modular": (SYSTEM_MODULAR, MODULAR_FIRST),
}

n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
effort = sys.argv[2] if len(sys.argv) > 2 else "medium"
out_path = Path(__file__).parent / "first_call_test_results.jsonl"

client = make_client()
row = next(r for r in load_rows("dev") if r["id"] == QUESTION_ID)
run_cost = 0
summary = {}

with open(out_path, "w") as out:
    for name, (system, first) in VARIANTS.items():
        searches = 0
        for i in range(n):
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": build_content(row, first)},
            ]
            r = call_model(client, messages, effort, row["id"], f"first_call_test_{name}")
            reply = json.loads(r.choices[0].message.content)
            usage = usage_record(r)
            run_cost += cost_usd(usage)
            searches += reply["action"] == "search"
            record = {"variant": name, "run": i + 1, "action": reply["action"], "reason": reply["reason"], "answer": reply.get("answer"), **usage}
            out.write(json.dumps(record) + "\n")
            print(f"{name} {i + 1}/{n}: {reply['action']}  {reply['reason']}")
        summary[name] = searches

print()
for name, searches in summary.items():
    print(f"{name}: searched in {searches}/{n} first calls")
print_cost_summary(run_cost)
