# Testing

## Run

```
pytest -q
python <eval script> # writes evaluation/results.json (path set when written)
```

## What this repo tests for

What breaks: a schema drift fails `check_submission.py`; a wrong match costs a specialist a
bad quote. So pytest pins the schema and matcher order; the eval script measures extraction
accuracy and match precision/recall against the three answer keys (D3).

## What is under test

Deterministic parsing and matching: exact assertions. Any LLM step: assert shape and
invariants (valid schema, no price field), never exact text.

## Planned cases (user said, Part 2; TDD: tests written before the code)

| Field | Expected use | Edge / failure case |
|---|---|---|
| `quantity` | integer > 0 | 0, negative, or missing → `null` + flag `quantity_missing`/`quantity_invalid`, `needs_review: true` (brief: unknown = `null`, never guessed) |
| `unit` | equals the matched product's `unit` in `products.csv` (each part has exactly one unit: verified, 200 rows, 200 unique part numbers) | mismatch (e.g. BX asked, EA stocked) → flag `unit_mismatch` |
| `ridgeline_part_number` | matches `^RL\d{6}$` and exists in `products.csv` | bad format or unknown → `null` + flag; discontinued part (1 in catalog) → flag `discontinued`, note `replaced_by` |
| cross-reference | competitor PN → one Ridgeline PN | `NF-610338` maps twice in `cross_reference.csv` → flag `ambiguous_cross_reference` |
| `confidence` | number in 0..1 on every match | below threshold → `needs_review` + flag `low_confidence` (D8) |
| `flags` / `needs_review` | `flags` lists each reason for review | invariant: `flags` non-empty ⇔ `needs_review: true` |
| prices | none | no output line or key carries a price (negative contract) |

## Isolation

Tests read only `data/` fixtures; never the answer key, never the network.

## Convention

`tests/test_*.py`. Cases: expected, edge, failure. Test both directions (a flagged line must
flag; a clean line must not).

## Tests are mutable; assertions ratchet

Weakening or deleting an assertion needs the user's OK with a reason.

## Review before release

Propose `/code-review medium` on a finished unit; skip inside the recording if time is short,
and say so.

## Graded verification

Contingent on whether an LLM step is used. If one is, read
`~/.claude/ratchet/skills/bootstrap/reference/testing.md` and inspect raw outputs before
trusting the metrics.

> No suite exists yet; Gate 1 stands it up.
