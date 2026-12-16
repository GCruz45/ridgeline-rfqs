# Ridgeline Quote Desk research — index

## Open unknowns

| Unknown | Why it matters | Clears the bar? | Status |
|---|---|---|---|
| Answer-key absolute path | Eval script cannot score without it (D4) | yes — blocks Part 3 | resolved: /home/gabri/ridgeline-answer-key (user said "~/"; found by ls) |
| Can the Anthropic API pin US-only processing? | Brief: data stays in US; README names region | yes | resolved: yes — see Findings |
| Exact checks in `check_submission.py` | Avoid a FAIL at submit | yes — cheap read | open (inferred — verify: read check_submission.py) |
| PDF/Excel parser libraries installed? | rfq_02/rfq_03 extraction | yes | open (no `.venv/` found at bootstrap) |

## Findings

| Date | Topic | Headline | Review by |
|---|---|---|---|
| 2026-12-16 | US residency + Haiku 5.5 API | Claude API supports `inference_geo="us"` (top-level param, 1.1x price); Haiku 5.5 takes effort `low`; JSON schema via `output_config={"format": {"type": "json_schema", ...}}`. Source: claude-api skill, shared/platform-availability.md:29 and SKILL.md Common Pitfalls (user said: Anthropic allows US data) | when the SDK major version changes |

Finding files: `.agent/research/<YYYY-MM-DD>-<slug>.md`, graded evidence, "could not establish" list, review-by date.
