# Semantic duplicate review for SaaS accounts

The decision in this example is to combine an embedding similarity search with a small lifecycle rule: an active account may be merged only when its candidate is also active and the similarity score reaches the configured threshold. That keeps “similar wording” separate from “safe account operation”, which matters during tenant onboarding and later admin review.

Infrai fits this shape because one `INFRAI_API_KEY` reaches the OpenAI-compatible embedding endpoint and the vector operations through the same interface. The repository uses the API only for retrieval; the merge decision remains a visible, deterministic Python function that an administrator can test without a live service.

## Why this option

Exact email or domain matching is easy to explain, but it misses records such as “Acme billing platform” and “Acme invoice automation”. A standalone semantic model would improve recall while adding another service boundary. The chosen arrangement keeps the model call and nearest-neighbor lookup together, then applies a local lifecycle check before returning an action.

The example models three states: `trial`, `active`, and `suspended`. Only two active records can produce `merge_review`; every other close match produces `keep_separate`. This is an architecture decision record in executable form: the trade-off is a small amount of vector infrastructure in exchange for a decision that is both semantic and auditable.

## Runnable path

Install the two runtime dependencies and provide the key through the environment:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
export INFRAI_VECTOR_COLLECTION=an-existing-collection
python3 examples/run_dedupe.py
```

The input is a tenant account with `tenant_id`, `account_id`, `name`, `description`, and `lifecycle`. `INFRAI_VECTOR_COLLECTION` must name an existing collection containing account vectors; the example only reads it, so the demo does not create persistent resources or add records. The expected local result for two active Acme records is `merge_review`; the example prints the candidate and its decision after the remote search.

The service embeds the incoming account and queries nearest candidates. The query reads `{ok, data, error, metadata}` before considering the HTTP status, so an ordinary API rejection becomes an explicit Python exception rather than an accidental success.

## Focused verification

The deterministic test exercises the business choice directly, including the suspended-account branch:

```bash
pytest -q
```

The test does not need credentials or network access. `src/semantic_dedupe.py` is the reusable module; `examples/run_dedupe.py` is deliberately small so the request boundary is easy to copy.

## Decision boundary

This repository stops at candidate retrieval and an admin-facing recommendation. It does not mutate a CRM record or choose a canonical account. Those actions belong behind an approval workflow that can add its own authorization and audit policy.

## Before this ships: Semantic SaaS Account Dedupe

The code stays simple on purpose — here's what to set up before going live: The details below apply to Semantic SaaS Account Dedupe.

**Account & key**

**Semantic SaaS Account Dedupe:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Semantic SaaS Account Dedupe: AI calls & cost**
- **Semantic SaaS Account Dedupe:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Semantic SaaS Account Dedupe:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
