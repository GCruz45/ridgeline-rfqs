# Ridgeline Quote Desk decisions — index

One line per decision. Full records: `.agent/decisions/D<n>-<slug>.md`.

| ID | Decision | Scope | Decided by | Status |
|---|---|---|---|---|
| [D1](D1-one-gate-for-the-take.md) | The whole recorded take is one gate; closeout after the final push | workflow | user | locked |
| [D2](D2-gates-without-tags.md) | Gates without git tags | workflow | user | locked |
| [D3](D3-pytest-plus-eval.md) | Small pytest suite plus the evaluation script | testing | user | locked |
| [D4](D4-answer-key-outside-repo.md) | Answer key stays outside the repo at a fixed path | data | user | locked |
| [D5](D5-outside-files-ignored.md) | Filed outside files (`sources/`) are gitignored | repo | user | locked |
| [D6](D6-extraction-single-llm-call.md) | Format→text, then one Claude Haiku 5.5 call (low effort, US region, JSON schema) | extraction | user | locked |
| [D7](D7-match-order-code-first.md) | Matching in code: Ridgeline PN → cross-reference → fuzzy description | matching | user | locked |
| [D8](D8-review-rule.md) | needs_review = flags not empty OR confidence < threshold; low_confidence flag | review | user | locked |
| [D9](D9-prompt-customers-and-amendments.md) | Prompt gets full customer list; forwarded chains read as ordered amendments, final version wins | extraction prompt | user | locked |

Status: `locked`, `superseded by D<n>`, `stale — revisit`, `🟡 PENDING`. Supersede, never rewrite.
