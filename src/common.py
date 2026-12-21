"""Pieces shared by all three methods: client, data loading, images, fixed settings, token logging.

Required env vars: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT,
AZURE_OPENAI_API_VERSION.
"""
import base64
import json
import os
from datetime import datetime
from pathlib import Path

from openai import AzureOpenAI

DATA_DIR = Path(__file__).parent.parent / "data"

# Generation settings kept fixed across methods (temperature is left at the endpoint default).
MAX_COMPLETION_TOKENS = 16000

MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}

RESULTS_DIR = Path(__file__).parent.parent / "results"
USAGE_LOG = RESULTS_DIR / "usage_log.jsonl"

# gpt-5.5 list price, USD per 1M tokens. Reasoning tokens are billed as output.
PRICE_INPUT_PER_M = 5.00
PRICE_OUTPUT_PER_M = 30.00
BUDGET_USD = 100


def make_client():
    return AzureOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    )


def load_rows(split):
    with open(DATA_DIR / f"{split}.jsonl") as f:
        return [json.loads(line) for line in f]


def image_part(filename):
    path = DATA_DIR / "images" / filename
    mime = MIME[path.suffix.lower()]
    b64 = base64.b64encode(path.read_bytes()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}


def build_content(row, instruction, with_options=True):
    """Instruction + question text, followed by all of the question's images. with_options=False drops the answer choices."""
    question = row["question"] if with_options else row["question"].split("\nAnswer Choices:")[0]
    content = [{"type": "text", "text": instruction + question}]
    content += [image_part(name) for name in row["images"]]
    return content


def cost_usd(usage):
    """Cost of one usage record (dict with prompt_tokens and completion_tokens)."""
    return (usage["prompt_tokens"] * PRICE_INPUT_PER_M + usage["completion_tokens"] * PRICE_OUTPUT_PER_M) / 1_000_000


def usage_record(response):
    return {
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "reasoning_tokens": response.usage.completion_tokens_details.reasoning_tokens,
    }


def call_model(client, messages, effort, row_id, method):
    """One chat call with the fixed settings. Every call is appended to results/usage_log.jsonl."""
    r = client.chat.completions.create(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        messages=messages,
        response_format={"type": "json_object"},
        reasoning_effort=effort,
        max_completion_tokens=MAX_COMPLETION_TOKENS,
    )
    usage = usage_record(r)
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "method": method,
        "id": row_id,
        "reasoning_effort": effort,
        **usage,
        "cost_usd": cost_usd(usage),
    }
    with open(USAGE_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return r


def total_spent():
    """Total cost of every API call in the usage log."""
    with open(USAGE_LOG) as f:
        return sum(json.loads(line)["cost_usd"] for line in f)


def print_cost_summary(run_cost):
    print(f"cost of this run: ${run_cost:.4f}")
    print(f"total spent (usage log): ${total_spent():.4f} of ${BUDGET_USD}")
