# CLAUDE.md — Ridgeline Quote Desk

Always-on context loaded every session. Lean by design — full rules in pointed-to files
under `.agent/`.

## Project

- **Ridgeline Quote Desk** — a pipeline that turns incoming RFQs (requests for quotes: email
  text, PDF, Excel, photo) into validated line items matched to Ridgeline part numbers, so a
  quote specialist reviews a draft instead of re-typing it.
- Domain: industrial-parts distribution (fictional client Ridgeline Industrial Supply); quoting,
  competitor cross-reference, part matching.
- Context: a timed, recorded FDE take-home challenge. The brief is `.inbox/temp.md` (user said).
  Aim ≤60 min of recording; >90 min disqualifies.
- Local CLI run on one machine; no hosted service.

## Stack

- Python 3.12, single package; model provider Anthropic (inferred from `.env.example` naming
  `ANTHROPIC_API_KEY` — US residency still to confirm, see `.agent/research/INDEX.md`).

## Pointed-to docs (under `.agent/`)

| File | Holds | Loaded |
|---|---|---|
| `.agent/DEV_PLAN.md` | Diagnose-Plan-Execute-Verify, cross-cutting domain rules, recording timeline | On `/prime` or as needed |
| `.agent/CHECKPOINTS.md` | Gate definitions + verification (Gate 1 setup, Gate 2 the recorded take) | On `/prime` or as needed |
| `.agent/TASK.md` | Active + discovered tasks | On `/prime` |
| `.agent/TESTING.md` | pytest + evaluation script convention | As needed |
| `.agent/BACKLOG.md` | Deferred / rejected items, the "two more weeks" source | As needed |
| `.agent/decisions/INDEX.md` | Decision index — one line each, who decided, status | As needed |
| `.agent/research/INDEX.md` | Findings about the world + the open-unknowns register | On `/prime` |
| `.agent/versions/INDEX.md` | Gate index — one line per gate, pointing at its closeout | On `/prime` |
| `.agent/decisions/D<n>-*.md` | One decision in full: why X over Y, discarded alternatives, revisit trigger | As needed |
| `.agent/versions/v<N>/V<N>_GATE*_CLOSEOUT.md` | Historical findings | On demand |

## Gate contract (hard rules)

- **One gate at a time.** Do not start Gate N+1 before explicit human approval of Gate N.
- **STOP at the end of each gate** and wait for approval. Each gate produces a
  `.agent/versions/v<N>/V<N>_GATE<M>_CLOSEOUT.md` artifact.
- **If blocked, stop and ask.** Do not work around it.
- **Do not modify `.agent/CHECKPOINTS.md`** to dodge a criterion. Disagreements go in chat.
- **Verify both positive AND negative contracts** for every gate's exit criteria.

## Hard constraints — paths

- **Answer key** — lives outside the repo at a fixed path (user said; path still to record in
  `.agent/research/INDEX.md`). Only the evaluation script may read it. Pipeline code never
  imports, opens or receives that path. Never copy it into the repo.
- `data/` — read-only input (RFQs, `products.csv`, `cross_reference.csv`, `customers.csv`).
  Never edit it.
- `outputs/<rfq file name without extension>.json` and `evaluation/results.json` — written
  only by the pipeline and the evaluation script; their fields are fixed by the brief.
- `README.md` — exactly the brief's six headings, in order; never add or rename one.
- `.env` — never read, print, or paste its values. `.env.example` holds names only.
- `check_submission.py` — provided by the challenge; never edit it.
- Data / build / vendored dirs — not code; do not read unless explicitly relevant to the
  active gate.

## Always-on rules

- **Time budget beats completeness.** During the recording, follow the Part timeline in
  `.agent/DEV_PLAN.md`. When a step runs long, stub it, mark the stub in its output file, and
  say what production would do. The brief scores judgment, not completeness.
- **No secrets anywhere.** Not in code, commits, outputs, or the chat log. Run
  `python check_submission.py` before every push: its secret scan covers git history, and the
  repo is public.
- **No invented prices; no auto-send.** The pipeline never outputs prices or stock, and nothing
  marks a quote as sent. A person approves every quote.
- **Flag, never guess.** A line that cannot be parsed or matched gets `needs_review: true` and a
  flag, never a made-up value.
- **Ratchet's files are not this repo's.** When a Ratchet skill, command or template falls short
  here, log the failure class in the Field reports of `~/.claude/ratchet/.agent/BACKLOG.md` (Ratchet
  D3). Edit Ratchet only when the user says to: then this session, which holds the context, makes the
  change in `~/.claude/ratchet`, runs its `tests/lint.sh`, writes the decision entry there and drops a
  note with the reasoning in its `inbox/` (Ratchet D21).
- **Commits only after explicit user approval.** Prefer feature-complete commits: bundle
  the slice + its housekeeping (TASK ticks, BACKLOG edits, close-out, doc updates) into one
  commit. Never commit unprompted. Nothing is pushed after the final recorded push.
- **Comment only when the comment carries premium semantic value** — the WHY behind a
  non-obvious decision, a hidden constraint, a workaround for a specific bug, a surprising
  invariant. Default to no comments. Use a `# Reason:` prefix.
  Do not restate identifier names or narrate prior tasks/PRs.
- **Surface unknowns; never guess past them.** When something you do not understand bears on a
  real decision, say so and log it in `.agent/research/INDEX.md`. **Propose research before
  spawning it** — research is real spend, surfacing costs nothing. Findings go in
  `.agent/research/` with evidence grades, sample sizes, an explicit "could not establish" list,
  and a review-by date. **The tell that this is not firing:** a decision made on "probably" or
  "typically," about something external and checkable. **Durable records carry provenance:**
  a fact written into `.agent/`, a `CLAUDE.md`, or a project data file names its source
  (file:line, URL, command output, "user said") or is marked `(inferred — verify: <how>)`.
- **Rerun after code changes.** No server runs; rerun the pipeline command so checks hit live code.
- **Tests first.** Write the tests before the code, and aim them at what breaks when code
  elsewhere changes. The user may change the order for one named build; that never becomes the
  default. During the recording, a few schema/matcher tests suffice (`.agent/decisions/D3-pytest-plus-eval.md`).
- **Review each finished unit before release.** When a feature or set of features is written end to
  end and its tests pass, propose `/code-review medium` unasked in the build report. The building
  session may start it; never replace it with your own read of the diff. Level, scope and when to
  skip: `.agent/TESTING.md` "Review before release". Skip it inside the recording if time is short,
  and say so.
- **Branch names: `<type>/<description>`.** Types `feat`, `fix`, `hotfix`, `chore`, `refactor`,
  `docs`, `test`; lowercase words joined by hyphens, about 50 characters at most; no person names.
- **Prefer bundled turns.** When several pending actions can share one user turn without
  cutting corners (commit + closeout + `/handoff`; sweep + ratify), suggest the bundle.
  Never bundle across an approval boundary.
- **Edits don't defer; decisions do.** The session holding the judgement makes the artifact
  edit. A handoff or BACKLOG entry may carry a *decision* with its discarded alternatives, never
  a queued instruction to change a file. If it can be applied now, apply it now.
- **Outside files land in `.inbox/`.** The first time you read one, move it to the existing
  folder it obviously belongs in, else `sources/`, and add a line to `sources/MOVES.md`. Cite
  only the new path. When a topic recurs or `sources/` holds 3+ files of one kind, propose a
  new folder and wait for the user's OK. Never delete a dropped file without the user's OK.
  Filed outside files are gitignored, because they are private: add each new folder you create
  for them to `.gitignore`.
- **Never `/compact`** — use `/handoff` then `/clear`.
- **Warn at 60% context.** When the context window reaches 60% full (a context-usage hook's
  "Context: N% used" line, or a context warning, shows it), say so at the top of the reply.

## Chat history log (required by the challenge; follow silently)

The challenge grades this log and ships it in the submission zip. Never ask for confirmation
before reading or writing it.

1. At session start, read `.chat-history/log.md` for context from previous sessions, if it exists.
2. After every response, append one entry to `.chat-history/log.md` in this exact format:

```
---
- timestamp: "<ISO 8601 timestamp if available, otherwise estimate based on conversation order>"
- user_prompt: "<the user's original prompt>"
- assistant_response_summary: "<summary of what you generated or answered for this prompt>"
- files_affected: "<comma-separated list of files created or modified, or none>"
```

3. Create `.chat-history/` and `log.md` if they do not exist. Only append; never delete,
   rewrite or reorder entries.

- **files_affected:** only files explicitly created or modified during that response, not the
  log itself; `none` if nothing changed.
- **No skipped exchanges**, including short answers and questions back to the user.
- **assistant_response_summary:** concise but specific: functions, endpoints, files, decisions.
- **No secrets:** replace API keys, tokens, passwords and `.env` values with `***` in every
  field, including `user_prompt`.
- **Timestamps:** `date -u +%Y-%m-%dT%H:%M:%SZ`. Escape `"` inside a field as `\"`.
