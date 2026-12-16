# D8 — Review rule: flags or low confidence

**Date** 2026-12-16 · **Scope** review · **Status** locked · **Decided by** user

**Context.** The brief asks for a confidence threshold that sends lines to human review; the user wanted flags to carry the reasons.

**Decision.** `needs_review = flags not empty OR confidence < threshold`. A line below the threshold also gets the flag `low_confidence`, so `flags` always explains a review. The threshold lives in `evaluation/results.json` and may change as ambiguous edge cases appear. (user said, Part 2)

**Why.** Meets the brief's threshold requirement while keeping every review reason visible to the specialist.

**Discarded alternatives.**

| Option | Why not |
|---|---|
| Confidence set by the LLM, never driving review | Brief requires a threshold that routes lines to review |

**Revisit trigger.** Evaluation shows the threshold sends nearly all or nearly no lines to review.
