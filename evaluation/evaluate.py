"""Score outputs/ against the answer key. The only code allowed to read the answer key (D4).

Usage: python -m evaluation.evaluate --answer-key /path/to/answer_key

Lines are aligned by fuzzy match on as_written. For quantity, unit, part number and
needs_review we count TP/FP/FN/TN, where "positive" means the field has a value
(for needs_review: the line is sent to review).
"""
import argparse
import json
import re
import sys
from pathlib import Path

from rapidfuzz import fuzz

from ridgeline.config import OUTPUTS, THRESHOLD
from ridgeline.match import normalize

ROOT = Path(__file__).resolve().parent.parent
ALIGN_MIN = 60  # as_written similarity needed to pair an output line with a key line
FIELDS = {"quantity": "quantity", "unit": "unit", "part_number": "expected_part_number"}


def align(key_lines, out_lines):
    """Greedy best-first pairing on as_written similarity. Returns pairs, unpaired key, unpaired out."""
    scores = sorted(
        ((fuzz.token_set_ratio(k["as_written"], o["as_written"], processor=normalize), i, j)
         for i, k in enumerate(key_lines) for j, o in enumerate(out_lines)), reverse=True)
    used_k, used_o, pairs = set(), set(), []
    for s, i, j in scores:
        if s < ALIGN_MIN:
            break
        if i not in used_k and j not in used_o:
            used_k.add(i), used_o.add(j)
            pairs.append((key_lines[i], out_lines[j]))
    return pairs, [k for i, k in enumerate(key_lines) if i not in used_k], \
        [o for j, o in enumerate(out_lines) if j not in used_o]


def same(field, expected, predicted):
    if field == "unit" and expected and predicted:
        return expected.upper() == predicted.upper()
    if field == "quantity" and expected is not None and predicted is not None:
        return float(expected) == float(predicted)
    return expected == predicted


def tally(c, expected, predicted, equal):
    if predicted is None and expected is None:
        c["tn"] += 1
    elif predicted is None:
        c["fn"] += 1
    elif expected is None:
        c["fp"] += 1
    elif equal:
        c["tp"] += 1
    else:  # Reason: a wrong value is both a false claim and a missed right one
        c["fp"] += 1
        c["fn"] += 1


def rates(c):
    p = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else 0.0
    r = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else 0.0
    return {**c, "precision": round(p, 3), "recall": round(r, 3)}


def line_has_error(k, o):
    return not all(same(f, k.get(kf), o.get(f if f != "part_number" else "ridgeline_part_number"))
                   for f, kf in FIELDS.items())


def review_at(o, t):
    other_flags = [f for f in o["flags"] if f != "low_confidence"]
    return bool(other_flags) or (o["confidence"] is not None and o["ridgeline_part_number"] is not None
                                 and o["confidence"] < t)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-key", required=True, type=Path)
    args = ap.parse_args(argv)

    counts = {f: {"tp": 0, "fp": 0, "fn": 0, "tn": 0} for f in [*FIELDS, "needs_review"]}
    key_total = extracted_ok = extra_lines = 0
    paired_all = []
    per_rfq = {}
    for key_path in sorted(args.answer_key.glob("*.json")):
        key = json.loads(key_path.read_text())
        rfq_id = key.get("rfq_id", key_path.stem)
        out_path = OUTPUTS / f"{rfq_id}.json"
        out = json.loads(out_path.read_text()) if out_path.exists() else {"lines": []}
        pairs, missed, extra = align(key["lines"], out["lines"])
        key_total += len(key["lines"])
        extra_lines += len(extra)
        ok = 0
        for k, o in pairs:
            for f, kf in FIELDS.items():
                pf = "ridgeline_part_number" if f == "part_number" else f
                tally(counts[f], k.get(kf), o.get(pf), same(f, k.get(kf), o.get(pf)))
            if same("quantity", k.get("quantity"), o.get("quantity")) and same("unit", k.get("unit"), o.get("unit")):
                ok += 1
            # Positive = sent to review. It "should" be: key needs_review if given, else key lists flags or our line is wrong.
            should = k["needs_review"] if "needs_review" in k else (bool(k.get("flags")) or line_has_error(k, o))
            tally(counts["needs_review"], True if should else None, True if o["needs_review"] else None, True)
            paired_all.append((k, o))
        for k in missed:
            for f, kf in FIELDS.items():
                if k.get(kf) is not None:
                    counts[f]["fn"] += 1
        extracted_ok += ok
        per_rfq[rfq_id] = {"key_lines": len(key["lines"]), "paired": len(pairs), "missed": len(missed),
                           "extra": len(extra), "qty_and_unit_correct": ok}

    # Threshold sweep: silent errors = wrong lines NOT sent to review; review load = share of lines sent.
    sweep = {}
    for t in [0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]:
        silent = sum(1 for k, o in paired_all if line_has_error(k, o) and not review_at(o, t))
        load = sum(1 for _, o in paired_all if review_at(o, t))
        sweep[str(t)] = {"silent_errors": silent, "review_rate": round(load / max(1, len(paired_all)), 3)}

    results = {
        "threshold": THRESHOLD,
        "extraction_accuracy": round(extracted_ok / max(1, key_total), 3),
        "match_precision": rates(counts["part_number"])["precision"],
        "match_recall": rates(counts["part_number"])["recall"],
        "additional_metrics": {
            "fields": {f: rates(c) for f, c in counts.items()},
            "key_lines": key_total,
            "extra_output_lines": extra_lines,
            "per_rfq": per_rfq,
            "threshold_sweep": sweep,
        },
    }
    (ROOT / "evaluation").mkdir(exist_ok=True)
    (ROOT / "evaluation" / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({k: v for k, v in results.items() if k != "additional_metrics"}, indent=2))
    for f, c in results["additional_metrics"]["fields"].items():
        print(f"{f:13} TP={c['tp']:2} FP={c['fp']:2} FN={c['fn']:2} TN={c['tn']:2}  P={c['precision']}  R={c['recall']}")
    print("threshold sweep (silent errors / review rate):",
          {t: (v["silent_errors"], v["review_rate"]) for t, v in sweep.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
