# D3 — Small pytest suite plus evaluation script

**Date** 2026-12-16 · **Scope** testing · **Status** locked · **Decided by** user

**Context.** The brief requires only an evaluation script.

**Decision.** A few pytest checks on schema and matcher, plus the eval script.

**Why.** Guards the schema between runs at low time cost (user said).

**Discarded alternatives.**

| Option | Why not |
|---|---|
| Evaluation script only | Nothing guards the schema between runs. |

**Revisit trigger.** pytest writing exceeds ~3 min of the take.
