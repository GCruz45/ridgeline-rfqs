# Ridgeline Quote Desk DEV_PLAN — workflow rules

Companion to `.agent/CHECKPOINTS.md`, `.agent/BACKLOG.md`, `.agent/TASK.md`.

## Theme

Turn RFQs into validated, part-matched draft line items for human review, inside a
≤60-minute recorded take (brief: `.inbox/temp.md`).

## Version archives

| Version | Closed at | Archive |
|---|---|---|
| v1 | in progress | active in `.agent/` |

## Documentation structure

Single-module repo: root `CLAUDE.md` (always-on) plus this file for workflow and domain rules.

`TASK.md` has **Active** and **Discovered During Work**; Discovered is triaged at gate close.
Tick items when they ship; `/handoff` archives ticked items to `.agent/versions/v1/TASK-archive.md`.

## Recording timeline (brief, `.inbox/temp.md`)

| Part | Minutes | Output |
|---|---|---|
| 1 Plan | 3 | spoken plan: formats, matching, stubs, the key decision |
| 2 Build | ~28 | extraction (rfq_01–03 required), rfq_05/06 as-is, rfq_04 stub, matching, `outputs/*.json` |
| 3 Evaluate | ~10 | eval script → `evaluation/results.json`, threshold choice |
| 4 Production | ~10 | Mermaid diagram + bullets in README |
| 5 Demo | 5 | run on all six RFQs, show `outputs/` |
| Submit | ~3 | commit, push, `python check_submission.py` |

Over 90 minutes disqualifies. When a Part runs long, stub and move on.

## Gate workflow

One gate at a time; human approval between gates. Diagnose → Plan → Execute → Verify, with
positive AND negative contracts. Inside the recording, a gate stop is a quick spoken OK;
`/closeout` runs after the final push (D1).

## Escalation

Routine bug → fix inline. Bounded design question → ask the user first (the user's global
rule forbids calling the advisor tool unasked). Never during the recording unless asked.

## Cross-cutting domain rules

- **Schema is the contract.** Output fields follow the brief exactly: `rfq_id`, `customer_id`,
  `lines[]` with `line`, `as_written`, `quantity`, `unit`, `ridgeline_part_number`,
  `match_method` (`ridgeline_part_number` | `cross_reference` | `description` | `llm` | null),
  `confidence`, `needs_review`, `flags`; `note` on stubs. Unknown values are `null`.
- **Match order:** exact Ridgeline part number → `cross_reference.csv` → description fallback
  (→ optional LLM). Every match has a confidence.
- **Below threshold → `needs_review: true`.** The threshold lives in `evaluation/results.json`.
- **Stubs are visible:** one line, `as_written: "entire RFQ"`, flag `"stub"`, reason in `note`.
- **No prices, no stock, no auto-send.** Model output never carries a price.
- **Answer key** is read only by the evaluation script (CLAUDE.md path rules).
- **Data residency:** US only; README names provider + region.

## References

`.agent/CHECKPOINTS.md`, `.agent/BACKLOG.md`, `.agent/TASK.md`, `.agent/TESTING.md`,
`.agent/decisions/INDEX.md`, `.agent/versions/v1/`.
