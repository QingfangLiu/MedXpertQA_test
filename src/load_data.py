"""Download MedXpertQA-MM dev data and images at a pinned revision, and check the images are there.

Usage: python src/load_data.py
Only the dev file is read. The test file is not downloaded here.
"""
import json
import shutil
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download

REPO = "TsinghuaC3I/MedXpertQA"
REVISION = "7e7c465a68eb2b866926bfa59c8c9d17a8daba65"
DATA_DIR = Path(__file__).parent.parent / "data"
IMAGE_DIR = DATA_DIR / "images"

dev_path = hf_hub_download(REPO, "MM/dev.jsonl", repo_type="dataset", revision=REVISION)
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
