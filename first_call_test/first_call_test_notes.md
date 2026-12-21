# First-call test: does method 3 search as often as its modular variant?

On dev question MM-2000, method 3 answered directly and `agentic_modular` searched twice. To see whether that was noise, we repeated only the first (deciding) call of each method 10 times on MM-2000 at medium effort. No PubMed, no query writer, no follow-up calls. Each call used the method's own system message and first prompt (`SYSTEM_AGENTIC` + `AGENTIC_FIRST`, `SYSTEM_MODULAR` + `MODULAR_FIRST`).

Run with `python first_call_test/first_call_test.py [N] [effort]`. Per-call results are in `first_call_test_results.jsonl`; the 20 calls (about $1.2) are in `results/usage_log.jsonl` as `first_call_test_agentic` and `first_call_test_modular`.

| First call on MM-2000 (10 each) | Searched | Answered directly |
|---|---|---|
| Method 3 (agentic) | 4 | 6 (D five times, B once; label is D) |
| Modular controller | 9 | 1 (D) |

- **Method 3 is not a "never searches" method.** It searched in 4 of 10 runs, so one run showing no search can be a coin flip.
- **The gap between methods is probably real.** 9/10 vs 4/10 gives Fisher's exact p of about 0.06, which is suggestive, not conclusive, at n=10 per method.
- **The stated reasons differ.** When method 3 answers, it says the presentation is classic and ultrasound is first-line. The modular controller mostly says ultrasound and cholescintigraphy are both plausible, so evidence would help. That matches the nudge's "two answer choices both seem plausible" trigger.
- **Cause not isolated.** Two untested hypotheses: the modular controller only has to say "search" and does not commit to a query, which may lower the bar; and its system message says "a search specialist writes the queries for you", which may signal that searching is expected. The test changes both at once.
- **Caveats.** One question, which is borderline (two plausible answers), and only the first call was tested. Whether the gap holds across questions is not known.
