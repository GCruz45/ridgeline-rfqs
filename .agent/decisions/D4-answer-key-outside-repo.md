# D4 — Answer key outside the repo

**Date** 2026-12-16 · **Scope** data · **Status** locked · **Decided by** user

**Context.** The brief lets only the evaluation script read the answer key; data/ has no answer_key/.

**Decision.** Keep it outside the repo at a fixed path the user gives.

**Why.** Keeps the key out of the public repo and out of the pipeline's reach (user said).

**Discarded alternatives.**

| Option | Why not |
|---|---|
| ANSWER_KEY_DIR env var | User preferred a fixed path. |

**Revisit trigger.** The path must change between machines.
