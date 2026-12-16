# D9 — Extraction prompt: full customer list; chains as ordered amendments

**Date** 2026-12-16 · **Scope** extraction prompt · **Status** locked · **Decided by** user

**Context.** No email-domain matching exists yet to identify the customer; forwarded chains (rfq_05) change the request across messages.

**Decision.** (1) The Haiku prompt always includes the whole `customers.csv` list (10 rows) so the model picks `customer_id` from it, or `null` if none fits. (2) For forwarded chains, the prompt tells the model to read the messages in chronological order as successive amendments and to output only the client's final desired version of each line. (user said, Part 2)

**Why.** The customer list is tiny, so sending it costs little and avoids guessing; amendments applied in order give the specialist the request the client actually wants.

**Discarded alternatives.**

| Option | Why not |
|---|---|
| Email-domain matching | Not built yet; out of the recording's time budget |
| Extract every line from every message | Duplicates and superseded lines would reach the specialist |

**Revisit trigger.** The customer list grows past what fits cheaply in a prompt, or a chain's message order cannot be determined (quoted replies usually list newest first, so order by date headers, not position).
