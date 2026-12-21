#!/usr/bin/env bash
# Reproduce the whole experiment: build the data, then run all methods on the 100 test questions.
# Needs the Python packages installed and the four AZURE_OPENAI_* variables exported (see README).
# Predictions go to results/test/<method>/<effort>.jsonl.
set -euo pipefail
cd "$(dirname "$0")"

EFFORT=medium

python src/load_data.py
python src/direct_answer.py "$EFFORT" test
python src/one_step.py "$EFFORT" test
python src/agentic.py "$EFFORT" test
python src/agentic_modular.py "$EFFORT" test
