"""Download MedXpertQA-MM data and images at a pinned revision, and sample the 100 test questions.

Usage: python src/load_data.py
Writes (all but test_sample.json under data/, which is not tracked by git):
  data/dev.jsonl           the dev questions, with labels
  data/test.jsonl          the 100 sampled test questions, WITHOUT labels (this is what the methods read)
  data/test_labels.jsonl   the labels of those 100 questions; no run script reads it
  test_sample.json         dataset, revision, seed and the sampled IDs (tracked by git)
"""
import json
import random
import shutil
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download

REPO = "TsinghuaC3I/MedXpertQA"
REVISION = "7e7c465a68eb2b866926bfa59c8c9d17a8daba65"
SEED = 42
N_TEST = 100
DATA_DIR = Path(__file__).parent.parent / "data"
IMAGE_DIR = DATA_DIR / "images"
SAMPLE_PATH = DATA_DIR.parent / "test_sample.json"

dev_path = hf_hub_download(REPO, "MM/dev.jsonl", repo_type="dataset", revision=REVISION)
test_path = hf_hub_download(REPO, "MM/test.jsonl", repo_type="dataset", revision=REVISION)
zip_path = hf_hub_download(REPO, "images.zip", repo_type="dataset", revision=REVISION)

with zipfile.ZipFile(zip_path) as z:
    names = z.namelist()
    print("images.zip entries:", len(names), "first few:", names[:5])
    z.extractall(DATA_DIR)

shutil.copy(dev_path, DATA_DIR / "dev.jsonl")
found = {p.name: p for p in IMAGE_DIR.rglob("*") if p.is_file()}

with open(DATA_DIR / "dev.jsonl") as f:
    rows = [json.loads(line) for line in f]

print("revision:", REVISION)
print("dev rows:", len(rows))
for row in rows:
    print(row["id"], "label:", row["label"], "images:", {name: name in found for name in row["images"]})

# Test sample: sort by ID as strings (MM-0, MM-1, MM-10, MM-100, ...), not numerically, then sample 100.
with open(test_path) as f:
    test_rows = [json.loads(line) for line in f]
sorted_rows = sorted(test_rows, key=lambda r: r["id"])
sample = random.Random(SEED).sample(sorted_rows, N_TEST)

with open(DATA_DIR / "test.jsonl", "w") as f, open(DATA_DIR / "test_labels.jsonl", "w") as g:
    for row in sample:
        f.write(json.dumps({k: v for k, v in row.items() if k != "label"}) + "\n")
        g.write(json.dumps({"id": row["id"], "label": row["label"]}) + "\n")

SAMPLE_PATH.write_text(json.dumps({
    "dataset": REPO,
    "revision": REVISION,
    "seed": SEED,
    "sort": "by id as strings (default Python string order), not numerically",
    "n": N_TEST,
    "ids": [r["id"] for r in sample],
}, indent=2) + "\n")

print("test rows:", len(test_rows), "| first 5 sorted ids:", [r["id"] for r in sorted_rows[:5]])
print("sampled", len(sample), "test questions, first 5:", [r["id"] for r in sample[:5]])
print("sampled images missing:", [n for r in sample for n in r["images"] if n not in found])
print("wrote data/test.jsonl (no labels), data/test_labels.jsonl and", SAMPLE_PATH.name)

with zipfile.ZipFile(zip_path) as z:
    names = z.namelist()
    print("images.zip entries:", len(names), "first few:", names[:5])
    z.extractall(DATA_DIR)

shutil.copy(dev_path, DATA_DIR / "dev.jsonl")
found = {p.name: p for p in IMAGE_DIR.rglob("*") if p.is_file()}

with open(DATA_DIR / "dev.jsonl") as f:
    rows = [json.loads(line) for line in f]

print("revision:", REVISION)
print("dev rows:", len(rows))
for row in rows:
    print(row["id"], "label:", row["label"], "images:", {name: name in found for name in row["images"]})
