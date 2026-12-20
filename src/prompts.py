"""Every prompt text in one place, grouped by method. Code files import from here; edit wording here only."""

# Search limit for method 3 and the modular variant; it is also written into their prompt text.
MAX_SEARCHES = 2

# Added to the first message of method 3 and the modular variant: a hard-question hint and when to search.
# Revise this wording to change how readily the controllers search.
NUDGE = (
    "These are expert-level questions that strong models often get wrong, so check yourself before "
    "committing. Search if the answer depends on a specific guideline, drug, dose, threshold or rare finding "
    "you are not fully sure of, or if two answer choices both seem plausible. Answer without searching only "
    "if you are confident. "
)

# ---- Shared by methods 2 and 3 and the modular variant ----

# Query-writing guidance, also used in method 3's first prompt.
QUERY_STYLE = (
    "Use 3 to 6 specific medical keywords (for example the suspected diagnosis, finding, procedure or "
    "drug), not a full sentence."
)
# Query generator: method 2's query, and the modular variant's first query.
QUERY_INSTRUCTION = (
    "You are helping answer a multiple-choice medical question by searching PubMed. The images referred "
    "to in the question are attached. Write one PubMed search query likely to find literature that helps answer "
    "it. " + QUERY_STYLE + ' Reply with JSON only, in the form {"query": "<search query>"}.\n\n'
)
ANSWER_FORMAT = '{"action": "answer", "answer": "<letter>", "cited_pmids": ["<pmid>", ...]}'

# ---- Method 1: direct answer ----

DIRECT_INSTRUCTION = (
    "Answer the following multiple-choice medical question. The images referred to in the "
    'question are attached. Reply with JSON only, in the form {"answer": "<letter>"}.\n\n'
)

# ---- Method 2: one-step retrieval (query comes from QUERY_INSTRUCTION) ----

ONE_STEP_INSTRUCTION = (
    "Answer the following multiple-choice medical question. The images referred to in the question are "
    "attached. PubMed abstracts retrieved for this question follow it. They may or may not be relevant, so "
    'use them only if they help. Reply with JSON only, in the form {"answer": "<letter>", "cited_pmids": '
    '["<pmid>", ...]}. List in cited_pmids the PMIDs of the abstracts you relied on, or [] if you used none.\n\n'
)

# ---- Method 3: agentic retrieval (one model decides and writes the queries) ----

AGENTIC_FIRST = (
    "Answer the following multiple-choice medical question. The images referred to in the question are "
    f"attached. You may search PubMed (at most {MAX_SEARCHES} searches in total) before answering. "
    + NUDGE
    + 'Reply with JSON only: either {"action": "answer", "reason": "<one sentence on why no search is '
    'needed>", "answer": "<letter>", "cited_pmids": []} to answer now, or {"action": "search", "reason": '
    '"<one sentence on why a search would help>", "query": "<PubMed search query>"} to search PubMed first. '
    + QUERY_STYLE
    + "\n\n"
)
AGENTIC_AFTER_SEARCH = (
    "PubMed abstracts from your search follow. They may or may not be relevant, so use them only if they "
    "help. You may now answer, or revise your query ({left} search left). Reply with JSON only: "
    + ANSWER_FORMAT
    + ", listing in cited_pmids the PMIDs of the abstracts you relied on (or []), or "
    '{"action": "search", "query": "<revised PubMed query, 3 to 6 keywords>"}.'
)
# Also used by the modular variant.
AGENTIC_AFTER_LAST_SEARCH = (
    "PubMed abstracts from your last search follow. No searches are left, so answer now. Reply with JSON "
    "only: " + ANSWER_FORMAT + ", listing in cited_pmids the PMIDs of the abstracts you relied on (or [])."
)

# ---- Modular variant: a controller decides, and separate calls write the queries ----

MODULAR_FIRST = (
    "Answer the following multiple-choice medical question. The images referred to in the question are "
    f"attached. You may search PubMed (at most {MAX_SEARCHES} searches in total) before answering. "
    + NUDGE
    + "If you search, the query is written in a separate step, so do not write it. Reply with JSON only: "
    'either {"action": "answer", "reason": "<one sentence on why no search is needed>", "answer": '
    '"<letter>", "cited_pmids": []} to answer now, or {"action": "search", "reason": "<one sentence on why '
    'a search would help>"} to search PubMed first.\n\n'
)
MODULAR_AFTER_SEARCH = (
    "PubMed abstracts from your search follow. They may or may not be relevant, so use them only if they "
    "help. You may now answer, or ask for a revised search ({left} search left; the revised query is written "
    "in a separate step, so do not write it). Reply with JSON only: "
    + ANSWER_FORMAT
    + ", listing in cited_pmids the PMIDs of the abstracts you relied on (or []), or "
    '{"action": "revise"}.'
)
# The revised query's writer (the first query uses QUERY_INSTRUCTION).
MODULAR_REVISE = (
    "You are helping answer a multiple-choice medical question by searching PubMed. The images referred to "
    "in the question are attached. A previous search did not give enough help. Write one revised PubMed "
    "search query likely to find better literature. " + QUERY_STYLE + ' Reply with JSON only, in the form '
    '{"query": "<search query>"}.\n\n'
)
