# Literature retrieval for multimodal medical questions (MedXpertQA-MM)

Compares three methods on 100 MedXpertQA-MM test questions: direct answer, one-step PubMed retrieval, and agentic PubMed retrieval.

![The three methods side by side: direct answer, one-step PubMed retrieval, agentic PubMed retrieval](docs/methods.png)

## Reproduce the whole experiment

Install the packages and set the Azure OpenAI variables (both explained below), then run one command from the repo root:

```bash
bash run_experiment.sh
```

It builds the data, then runs all four methods (direct, one-step, agentic, agentic_modular) on the 100 test questions at `medium` reasoning effort. Predictions are saved to `results/test/<method>/medium.jsonl` (see "Where things are saved"). The sections below explain each step and how to run one method at a time.

## How to run the experiment

### Python packages

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Data

- **Source:** MedXpertQA-MM at a pinned dataset revision, with a dev split and a test split.
- **Test set:** 100 questions sampled with a fixed seed (42). The sampled IDs, seed and dataset revision are recorded in `test_sample.json` (tracked by git).
- **Labels:** the methods read `data/test.jsonl`, which has no labels. The labels are in `data/test_labels.jsonl`, which no run script reads, so they stay unopened until the predictions are saved.
- **Reproducing `data/`:** it is not tracked by git; the command below rebuilds it from the pinned revision and the fixed seed.

**IMPORTANT:** before sampling, the test records are sorted by ID **as strings**, not numerically. A numeric sort would select a different 100 questions.

```bash
python src/load_data.py      # downloads the data and images, and samples the 100 test questions
```

### Azure OpenAI environment

Set the Azure OpenAI environment variables in the terminal you will run the scripts from (the API key is never stored in the repo):

```bash
export AZURE_OPENAI_ENDPOINT="https://<your-resource>.openai.azure.com/"
export AZURE_OPENAI_API_KEY="<your key>"
export AZURE_OPENAI_DEPLOYMENT="<your deployment name>"
export AZURE_OPENAI_API_VERSION="2024-02-01"
```

- Endpoint and key are on the Azure resource's "Keys and Endpoint" page. The deployment name is the one given to the model deployment. `2024-02-01` is the API version that worked in our endpoint test.
- `export` lasts only for the current terminal. To avoid retyping, keep the four lines in a file outside the repo (for example `~/.medxpertqa_env`) and `source` it.

Before running the full experiment, check the endpoint with `python endpoint_test/test_endpoint.py`. It checks text, one and several images, JSON output, temperature and reasoning effort. Results from our run are in `endpoint_test/endpoint_test_notes.md`.

### Main code and how to run

```bash
# python src/<script>.py [effort] [split] [run] [resume]
#   effort: low | medium (default) | high      split: dev (default) | test
#   run: a number such as 1, for a repeat run saved under its own name (e.g. direct-1)      resume: continue an interrupted run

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
```

On the test split the scripts print no labels or accuracy, and predictions go to `results/test/<method>/<effort>.jsonl`.

- **Repeat runs:** add a run number after the split (for example `python src/agentic.py medium test 1`). The run is saved as its own method, `agentic-1`: predictions in `results/test/agentic-1/medium.jsonl`, abstracts in `pubmed_retrieved/test/agentic-1/`, and `agentic-1` in the `method` field and the usage log. Earlier runs are never overwritten. Without a number the scripts behave as before.
- **Resume after a crash:** add `resume` as an extra argument (for example `python src/agentic.py medium test 1 resume`). The script skips the questions already in the output file and appends the rest. Without `resume`, the output file is overwritten.
- **Content filter:** if Azure's content filter rejects a question's image (`content_policy_violation`), the question is written with `"predicted": null, "skipped": "content_policy_violation"` and the run moves on. Any other error still stops the run.

## Where things are saved

- `results/<split>/<method>/<effort>.jsonl`: one line per question with the predicted letter, search queries, PMIDs retrieved and cited, and token counts.
- `results/usage_log.jsonl`: every model call with its tokens and cost, and the source of the running total shown in the terminal.
- `pubmed_retrieved/<split>/<method>/<question id>.md`: a readable file per question with the search query, the full retrieved abstracts, and which PMIDs the model cited.

## Notes on the runs

- **Sampling:** the endpoint accepts only its default temperature (`temperature=0` is rejected), so generation settings can't be pinned. Every run is a sample, and re-running a method gives somewhat different answers. This is why each method was run three times (run 0 plus repeat runs 1 and 2).
- **How cost is computed:** each model call is priced at list rates (USD 5 per million input tokens and 30 per million output tokens, with reasoning tokens counted as output) and appended to `results/usage_log.jsonl`. A run's cost is the sum of the calls logged under its method name (for example `one_step-1`), so it includes every billed call, even one whose result was later discarded because a run was resumed after a crash. Questions rejected by the content filter cost nothing, because the rejection happens on the first call, before any tokens are billed.

## First-call check

`first_call_test/` holds a one-question check (dev MM-2000, 10 repeats) of how often method 3 and the `agentic_modular` controller choose to search on their first call. The modular controller searched more often; see `first_call_test/first_call_test_notes.md`.

```bash
# python first_call_test/first_call_test.py [N] [effort]
python first_call_test/first_call_test.py 10 medium
```

## Design notes

**Every model call has a system message giving the model's role** (in `src/prompts.py`). The calls that answer questions share one expert-physician core (`ROLE_EXPERT`) and differ only in the last sentence: method 1 (direct), method 2's answer call (abstracts may be irrelevant), method 3 (can search, writes its own queries) and the `agentic_modular` controller (decides whether to search, queries written elsewhere). The query-writing calls (method 2's query, and the variant's first and revised queries) share one search-specialist role (`SYSTEM_QUERY_WRITER`). The role texts say nothing about when to search.

**The query writers do not see the answer choices.** Method 2's query call and the modular variant's first and revised queries get the question text with the `Answer Choices:` block removed (`build_content(..., with_options=False)`), as in MedRAG, whose retriever gets only the question stem. This keeps answer-option words out of the PubMed query. Method 3 is the exception: one model writes the query and answers, so it sees the choices.

**`agentic_modular` is a variant of method 3 with separate roles.** A controller call only decides to answer, search or revise, and never writes a query. The first query comes from method 2's own `generate_query`, and a revised query from `revise_query` in `src/agentic_modular.py`, which sees the previous query and its abstracts. This matches the brief's "same query generator as method 2"; the cost is more model calls (1, 3 or 5 for 0, 1 or 2 searches, with the images resent each time). Results go to `results/<split>/agentic_modular/` and `pubmed_retrieved/<split>/agentic_modular/`.
