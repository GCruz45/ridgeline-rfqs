# D7 — Matching in code, exact first

**Date** 2026-12-16 · **Scope** matching · **Status** locked · **Decided by** user

**Context.** Each line needs a Ridgeline part number and a confidence; the cross-reference sheet is incomplete on purpose.

**Decision.** Match deterministically in code: (1) a Ridgeline part number in the line, (2) a
competitor part number via `cross_reference.csv`, (3) if neither, a fuzzy match on the
description against `products.csv`. (user said, Part 1 of the recording)

**Why.** Exact matches are auditable and near-certain; fuzzy matching only covers the gap, with lower confidence.

**Discarded alternatives.**

| Option | Why not |
|---|---|
| LLM matching first | Harder to audit; risks invented part numbers |

**Revisit trigger.** Match recall on the answer keys is low because the fuzzy step misses lines an LLM fallback would catch.
