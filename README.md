# Ridgeline Quote Desk

## Repository

https://github.com/GCruz45/ridgeline-rfqs

## How to Run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # then set ANTHROPIC_API_KEY in .env

# Pipeline: reads data/rfqs/, writes outputs/<rfq>.json (one file per RFQ)
.venv/bin/python -m ridgeline.pipeline

# Evaluation: only this script reads the answer key; writes evaluation/results.json
.venv/bin/python -m evaluation.evaluate --answer-key /path/to/answer_key

# Tests (output contract, line rules, matcher, answer-key isolation)
.venv/bin/python -m pytest -q
```

## Approach

**Flow:** read the RFQ → one LLM call extracts line items → code matches each line to a Ridgeline part → rules add review flags → a draft JSON for the quote specialist.

- **Reading formats.** Email text and forwarded chains are read as text. Excel rows are joined into text. The PDF and the photo go to the model directly as a document and an image, so there are no per-format parsers to break when a layout changes (the RPA bot's failure).
- **Extraction.** One call per RFQ to `claude-haiku-5-5`, effort `low`, with a JSON schema (`output_config.format`). The model only transcribes: item text, quantity, unit, any part number written, a normalized description, its own confidence, and issues a human must resolve. It gets the full customer list to pick `customer_id`. Forwarded chains are read in date order as successive amendments; only the client's final version is output. The model never matches parts and never sees or outputs prices.
- **Matching (code, deterministic).** 1) A Ridgeline part number in the line (confidence 0.99). 2) A competitor number through `cross_reference.csv` (0.95; lower with a sheet note or when one number maps to two parts). 3) Fallback: fuzzy match of the description against `products.csv` (rapidfuzz, with a normalizer that keeps sizes like 1/2 vs 1-1/2 apart), capped below the exact methods. A discontinued match quotes its replacement and is flagged.
- **Review.** `needs_review = flags not empty OR confidence < 0.8`. Flags say why (`quantity_missing`, `unit_mismatch`, `no_match`, `discontinued_replaced`, `ambiguous_cross_reference`, `competitor_part_not_in_cross_reference`, `low_confidence`, …). Unknown values are `null`, never guessed. A person approves every quote; nothing is sent automatically.
- **The decision that matters most:** the LLM extracts and code matches. Part numbers come only from Ridgeline's own catalog and cross-reference sheet, so every match is traceable and the model cannot invent a part or a price.
- **Stubs.** None needed on the sample: the photo (rfq_04) is read by the model's vision. If any RFQ fails to read or extract, the pipeline writes a one-line stub flagged for review and continues the batch.
- **Model provider and region:** Anthropic Claude API, model `claude-haiku-5-5`, with `inference_geo="us"`, so inference runs in the US.

## Evaluation

`evaluation/evaluate.py` compares `outputs/` with the answer key (rfq_01, rfq_02, rfq_03; 19 lines). Results are in `evaluation/results.json`.

- **Line pairing:** each output line is paired with an answer-key line by fuzzy match on `as_written` (best pairs first, minimum similarity 60). Unpaired key lines count as misses.
- **Per field:** quantity, unit, part number and needs_review are counted as TP/FP/FN/TN. "Positive" means the field has a value. A wrong value counts as both FP and FN. Precision = TP/(TP+FP), recall = TP/(TP+FN).
- **extraction_accuracy** = answer-key lines paired with the right quantity and unit ÷ all answer-key lines.
- **match_precision / match_recall** = the part-number field's precision and recall.
- **needs_review:** a line should be reviewed when the answer key lists flags for it or our line has an error.

| Metric | Result |
|---|---|
| extraction_accuracy | 1.0 |
| match_precision / match_recall | 1.0 / 1.0 |
| needs_review precision / recall | 0.43 / 1.0 |

**Threshold: 0.8.** The script sweeps thresholds from 0.5 to 0.95 and counts *silent errors* (wrong lines not sent to review) and the review rate. Every threshold had 0 silent errors. From 0.7 to 0.8 the review rate stays at 37%. 0.8 is the highest threshold before review load rises, which gives the most safety margin at the same cost to specialists. A missed wrong part costs far more than a few seconds of review. The sample is small (19 lines) and model output varies between runs, so the threshold is retuned as more labeled data arrives.

**Growing the evaluation set:** pair Ridgeline's past RFQs with the quotes specialists actually sent; the quoted lines become expected part numbers, quantities and units. Every reviewer correction in production becomes a new labeled line. Sample by format and customer so new formats are covered, and keep a held-out set that is never used for tuning prompts.

## Production

```mermaid
flowchart LR
    A[Email inbox<br/>~400 RFQs/week] --> B[Intake + format reader<br/>text, Excel, PDF, image]
    B --> C[Claude Haiku extraction<br/>JSON schema, US region]
    C --> D[Matcher in code<br/>part no. -> cross-ref -> fuzzy]
    P[(Product catalog)] --> D
    X[(Cross-reference sheet)] --> D
    D --> E[Rules + flags<br/>needs_review]
    E --> Q[Draft queue]
    B -- unreadable --> S[Stub: whole RFQ<br/>needs review]
    C -- error / new format --> S
    S --> Q
    Q --> R[Quote specialist<br/>reviews + approves]
    R --> O[Existing quoting system<br/>prices + stock] --> Z[Quote to customer]
    R -- corrections --> X
    R -- corrections --> L[(Labeled eval set)]
    L --> T[Eval + threshold tuning]
    T --> E
    C & D & E & R -.-> M[Monitoring + alerts]
```

**When extraction fails or a new format appears**
- The RFQ is never dropped. An unreadable file, an API error, or zero lines found becomes a stub flagged for review, and the batch continues.
- New layouts need no new parser: the model reads text, tables, PDFs and images under one schema. A new *file type* (e.g. `.docx`) is one reader function.
- New formats are logged by type and sender, so we see them early and add samples to the eval set.

**Monitoring and alerts**
- Per RFQ: extraction failures and stubs, lines per RFQ, share of lines sent to review, share with `no_match`, match-method mix, latency and token use.
- Alert when the stub or failure rate exceeds ~5% in a day, the review rate jumps more than ~15 points over its weekly baseline, the API errors or rate-limits, or reviewer corrections on lines *not* flagged for review (silent errors) appear at all.
- Weekly: rerun the eval set; alert on any drop in match precision.

**Cost and latency per RFQ (measured)**
- Measured with `python -m evaluation.measure 3`: 18 extraction calls (6 RFQs × 3 runs), results in `evaluation/cost_latency.json`. Every call reported `usage.inference_geo = "us"`.
- Tokens: mean 2,464 input and 1,168 output (output includes the model's reasoning).
- Cost: (input × $0.10 + output × $0.50) / 1M × 1.1 for US-only inference → mean **$0.0009**, p95 **$0.0014** per RFQ; about **$0.37 per week** at 400 RFQs. Matching is local code and costs nothing.
- Latency (extraction call, which is nearly all the run time): mean **4.9 s**, median 4.8 s, p95 **8.2 s**, max 8.9 s. The Excel RFQ (rfq_03) is the slowest, because it has the most output.
- 18 samples make the p95 rough; production logs per-call timing and `usage` to track it. Against ~75 minutes of manual work per RFQ today, latency is not the constraint.

**How reviewer corrections improve the system**
- Every correction is stored as a labeled line (RFQ text → correct part, quantity, unit).
- A corrected competitor number that is missing from the cross-reference sheet is proposed as a new sheet row for a person to approve. The next RFQ then matches it exactly.
- Corrections grow the eval set. The threshold and prompt are retuned against it, and only when the held-out set does not get worse.

**With two more weeks**
- Customer matching by sender email domain, instead of sending the full customer list.
- Search the catalog semantically (embeddings) or with an LLM ranking the top fuzzy candidates, behind the same flags and review rule.
- A simple review UI showing each flag, the source line, and the top-3 candidate parts.
- Run the eval several times per change to measure run-to-run variance, and grow labeled data from past RFQs and quotes.
- Email intake, a queue with retries, and the alerts above.
