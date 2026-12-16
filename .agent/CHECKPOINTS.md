# Ridgeline Quote Desk CHECKPOINTS — v1

## v1 theme

Working pipeline + evaluation + production write-up, delivered in one recorded take.

Gate tags: none (D2).

---

## Gate 1 — The recorded take (Parts 1–5 + submit)

**Objective.** All brief deliverables pass `check_submission.py` inside ~60 minutes.

**Depends on.** Setup done before recording (repo pushed, data pack, `.env.example`, README headings, logging prompt).

**Scope.**
- Part 1 plan; Part 2 extraction + matching; Part 3 evaluation; Part 4 README Production; Part 5 demo; submit.
- Early checks (blind-spot pass): read `check_submission.py`; confirm provider US region; parser libraries (PDF, Excel) install cleanly.

**Out of scope.** OCR/vision for rfq_04 (stub), pricing, discount rules, sending quotes.

**Verification.**
- [ ] Six files in `outputs/`, one per RFQ, matching the brief's schema.
- [ ] `evaluation/results.json` has threshold, extraction_accuracy, match_precision, match_recall.
- [ ] README has exactly the six headings with filled content, incl. a Mermaid diagram.
- [ ] `python check_submission.py` prints no FAIL.
- [ ] **Negative contract:** no pipeline module reads the answer key; no output contains a price;
      unparseable lines are flagged, not guessed; no secret in files or git history.
- [ ] Test suite green (`pytest -q`).

**Close-out artifact.** `.agent/versions/v1/V1_GATE1_CLOSEOUT.md` (written after the final push).

**Exit.** All criteria green.
