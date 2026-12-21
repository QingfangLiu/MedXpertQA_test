# Literature retrieval for multimodal medical questions (MedXpertQA-MM)

Compares three methods on 100 MedXpertQA-MM test questions: direct answer, one-step PubMed retrieval, and agentic PubMed retrieval.

![The three methods side by side: direct answer, one-step PubMed retrieval, agentic PubMed retrieval](docs/methods.png)

## IMPORTANT: sampling order for the 100 test questions

The test records are sorted **by ID as strings** (Python's default string order), NOT numerically. IDs are not zero-padded, so the order is `MM-0, MM-1, MM-10, MM-100, MM-1000, ...`, not `MM-0, MM-1, MM-2, ...`. Then `random.Random(42).sample(sorted_records, 100)` is applied. A numeric sort would select a different set of 100 questions. The sampled IDs, seed and dataset revision are saved in `test_sample.json` at the repo root.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/load_data.py      # downloads dev and test data and images at the pinned dataset revision, and samples the 100 test questions
```

`load_data.py` writes `data/test.jsonl` with the 100 sampled questions **without labels**, which is what the methods read. Their labels go to `data/test_labels.jsonl`, which no run script reads, so the labels stay unopened until the predictions are saved. It also writes `test_sample.json` (tracked by git) with the sampled IDs, seed and dataset revision.

Set the Azure OpenAI environment variables in the terminal you will run the scripts from (the API key is never stored in the repo):

```bash
cd ~/MedXpertQA_test
source .venv/bin/activate

export AZURE_OPENAI_ENDPOINT="https://<your-resource>.openai.azure.com/"
export AZURE_OPENAI_API_KEY="<your key>"
export AZURE_OPENAI_DEPLOYMENT="<your deployment name>"
export AZURE_OPENAI_API_VERSION="2024-02-01"
```

- Endpoint and key are on the Azure OpenAI resource's "Keys and Endpoint" page in the Azure portal. The deployment name is the name given to the model deployment, which can differ from the model name.
- `2024-02-01` is the API version that worked in our endpoint test.
- `export` only lasts for the current terminal session, so repeat it in each new terminal. To avoid retyping, put the four `export` lines in a file outside the repo (for example `~/.medxpertqa_env`) and run `source ~/.medxpertqa_env`.

Before running the full experiment, check the endpoint with `python endpoint_test/test_endpoint.py`. It checks text, one and several images, JSON output, temperature, seed and reasoning effort. Results from our run are in `endpoint_test/endpoint_test_notes.md`.

## Run

Code is in `src/`; `data/`, `results/` and `pubmed_retrieved/` are at the repo root. Implemented: method 1, method 2, method 3 and the method 3 variant `agentic_modular`. Each script takes the reasoning effort as the first argument and, optionally, the data split as the second (`dev` by default; use `test` for the 100 test questions).

```bash
# python src/<script>.py <effort> [split]
#   effort: low | medium | high      split: dev (default) | test

# Method 1: direct answer
python src/direct_answer.py medium           # dev split
python src/direct_answer.py medium test      # the 100 test questions

# Method 2: one-step PubMed retrieval
python src/one_step.py medium
python src/one_step.py medium test

# Method 3: agentic PubMed retrieval
python src/agentic.py medium
python src/agentic.py medium test

# Method 3 variant: agentic_modular
python src/agentic_modular.py medium
python src/agentic_modular.py medium test

# First-call check (dev MM-2000): python first_call_test/first_call_test.py [N] [effort]
python first_call_test/first_call_test.py 10 medium
```

On the test split the scripts print no labels or accuracy, and predictions go to `results/test/<method>/<effort>.jsonl`.

`first_call_test/` holds a one-question check (dev MM-2000, 10 repeats) of how often method 3 and the `agentic_modular` controller choose to search on their first call. The modular controller searched more often; see `first_call_test/first_call_test_notes.md`.

## Where things are saved

- `results/<split>/<method>/<effort>.jsonl`: one line per question with the predicted letter, search queries, PMIDs retrieved and cited, and token counts.
- `results/usage_log.jsonl`: every model call with its tokens and cost, and the source of the running total shown in the terminal.
- `pubmed_retrieved/<split>/<method>/<question id>.md`: a readable file per question with the search query, the full retrieved abstracts, and which PMIDs the model cited.

## Design notes

**All prompts are in `src/prompts.py`**, grouped by method (shared, method 1, method 2, method 3, `agentic_modular`). Edit wording there, not in the method scripts.

**Every model call has a system message giving the model's role.** The calls that answer questions share one expert-physician core (`ROLE_EXPERT`) and differ only in the last sentence: method 1 (direct), method 2's answer call (abstracts may be irrelevant), method 3 (can search, writes its own queries) and the `agentic_modular` controller (decides whether to search, queries written elsewhere). The query-writing calls (method 2's query, and the variant's first and revised queries) share one search-specialist role (`SYSTEM_QUERY_WRITER`). The role texts say nothing about when to search.

**The agentic first prompts nudge the model to search.** A first version that only said "you may search" led to no searches on the 5 dev questions for both method 3 and `agentic_modular` (results in git history). The current first prompt for both (`AGENTIC_FIRST`, `MODULAR_FIRST`, built from `NUDGE`) says the questions are hard, lists when to search, and asks for a one-sentence `reason` for the first decision, saved as `first_reason` in the results. Mention this when reporting method 3: it measures agentic retrieval when prompted to consider searching.

**Method 3 writes its first query in the deciding call.** In method 3 the first model call either answers or asks to search and writes the first PubMed query in the same reply, using the same keyword instructions as method 2's query generator (`QUERY_STYLE` in `src/retrieval.py`). This saves one model call per question that searches (1, 2 or 3 model calls for 0, 1 or 2 searches). The trade-off is that method 3's first query is not produced by method 2's separate generator call, so a difference between the two methods can partly come from how the query was written, not only from the agentic decision. Mention this when comparing them.

**`agentic_modular` is a variant of method 3 with separate roles.** A controller call only decides to answer, search or revise, and never writes a query. The first query comes from method 2's own `generate_query`, and a revised query from `revise_query` in `src/agentic_modular.py`, which sees the previous query and its abstracts. This matches the brief's "same query generator as method 2" and removes the caveat above, at the cost of more model calls (1, 3 or 5 for 0, 1 or 2 searches, with the images resent each time). Results go to `results/<split>/agentic_modular/` and `pubmed_retrieved/<split>/agentic_modular/`.
