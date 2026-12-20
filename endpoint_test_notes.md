# Endpoint test summary

We tested whether the Azure OpenAI deployment can run the MedXpertQA-MM experiment. It can do the core things the task needs. Fixing temperature isn't possible, so generation settings have to be pinned another way. How much reasoning effort affects cost on real questions is still untested.

- **Model:** the endpoint reports the dated snapshot `gpt-5.5-2026-04-24`, which we can record as the pinned model version. The API version `2024-02-01` worked.
- **Vision:** one image and several images in one message both work, and colors were read correctly.
- **Structured output:** JSON mode returns valid JSON, so it can carry the answer letter and cited PMIDs.
- **Usage tracking:** every response includes prompt, completion and reasoning token counts, so cost can be tracked against the $100 budget. We still need the per-token prices.
- **Temperature:** `temperature=0` is rejected. Only the default (1) is allowed, so outputs are sampled and one run per method will have some noise.
- **Seed:** `seed=42` is accepted, but we haven't checked whether it makes repeated runs match.
- **Reasoning effort:** `low`, `medium` and `high` are all accepted. On a trivial question the reasoning-token counts were nearly the same, so the effect on hard questions is untested.
- **Reasoning tokens:** it is a reasoning model, and reasoning tokens bill as output, so real per-question cost will be well above these tiny tests.
- **Not yet tested:** real MedXpertQA images, tool calling, rate limits, and whether the group is fine with using this endpoint instead of the one they supply.
