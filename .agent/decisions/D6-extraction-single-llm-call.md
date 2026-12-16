# D6 — Extraction: format to text, then one LLM call

**Date** 2026-12-16 · **Scope** extraction · **Status** locked · **Decided by** user

**Context.** RFQs arrive as email text, PDF, Excel and a photo; the earlier RPA bot broke when formats changed.

**Decision.** Read each format and convert it to text (email, PDF, Excel, image), then make a
single API call per RFQ to Claude Haiku 5.5 on low effort, limited to the US region, with a
JSON schema for the output. The model never outputs prices. (user said, Part 1 of the recording)

**Why.** One schema-bound call tolerates new layouts better than per-format rules; Haiku keeps cost and latency low.

**Discarded alternatives.**

| Option | Why not |
|---|---|
| Hand-written parsers per format | Brittle when formats change, the RPA failure mode |

**Revisit trigger.** Extraction accuracy on the answer keys is low, or a US-region setting is not available for the chosen model.
