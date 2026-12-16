"""Field rules (user said, Part 2). Add a case here each time a real failure appears."""
import re

PART_RE = re.compile(r"^RL\d{6}$")


def _lines(output):
    return output[1]["lines"]


def test_quantity_positive_or_flagged_null(output):
    for l in _lines(output):
        q = l["quantity"]
        if q is None:
            assert l["needs_review"] and l["flags"], f"line {l['line']}: null quantity must be flagged"
        else:
            assert isinstance(q, (int, float)) and not isinstance(q, bool)
            assert q > 0, f"line {l['line']}: quantity {q} must be > 0"


def test_part_number_format_and_exists(output, products):
    for l in _lines(output):
        pn = l["ridgeline_part_number"]
        if pn is not None:
            assert PART_RE.match(pn), f"line {l['line']}: bad part number {pn}"
            assert pn in products, f"line {l['line']}: {pn} not in products.csv"


def test_match_method_consistent_with_part(output):
    for l in _lines(output):
        if l["ridgeline_part_number"] is None:
            assert l["match_method"] is None
            assert l["needs_review"], f"line {l['line']}: unmatched line must need review"
        else:
            assert l["match_method"] in {"ridgeline_part_number", "cross_reference", "description", "llm"}


def test_unit_matches_product(output, products):
    for l in _lines(output):
        pn, unit = l["ridgeline_part_number"], l["unit"]
        assert unit is None or (isinstance(unit, str) and unit == unit.upper())
        if pn and unit and unit != products[pn]["unit"]:
            assert "unit_mismatch" in l["flags"], (
                f"line {l['line']}: unit {unit} vs catalog {products[pn]['unit']} not flagged")


def test_confidence_range(output):
    for l in _lines(output):
        c = l["confidence"]
        if l["ridgeline_part_number"] is not None:
            assert c is not None, f"line {l['line']}: every match needs a confidence"
        if c is not None:
            assert 0 <= c <= 1


def test_flags_explain_review(output):
    """flags hold the reasons for review: non-empty exactly when needs_review is true."""
    for l in _lines(output):
        assert isinstance(l["needs_review"], bool)
        assert isinstance(l["flags"], list) and all(isinstance(f, str) and f for f in l["flags"])
        assert bool(l["flags"]) == l["needs_review"], (
            f"line {l['line']}: needs_review={l['needs_review']} but flags={l['flags']}")


def test_discontinued_part_flagged(output, products):
    for l in _lines(output):
        pn = l["ridgeline_part_number"]
        if pn:
            assert products[pn]["status"] != "discontinued" or "discontinued" in l["flags"], (
                f"line {l['line']}: discontinued {pn} output without replacement or flag")


def test_ambiguous_cross_reference_flagged(output, cross_reference):
    counts = {}
    for r in cross_reference:
        counts[r["competitor_part_number"]] = counts.get(r["competitor_part_number"], 0) + 1
    ambiguous = {k for k, v in counts.items() if v > 1}
    for l in _lines(output):
        if l["match_method"] == "cross_reference" and any(a in l["as_written"] for a in ambiguous):
            assert "ambiguous_cross_reference" in l["flags"]


def test_low_confidence_needs_review(output):
    """D8: needs_review = flags not empty OR confidence < threshold (threshold from evaluation/results.json)."""
    import json
    from pathlib import Path

    import pytest

    results = Path(__file__).resolve().parent.parent / "evaluation" / "results.json"
    if not results.exists():
        pytest.skip("evaluation/results.json not written yet")
    threshold = json.loads(results.read_text())["threshold"]
    for l in _lines(output):
        if l["confidence"] is not None and l["confidence"] < threshold:
            assert l["needs_review"], f"line {l['line']}: confidence {l['confidence']} < {threshold}"
            assert "low_confidence" in l["flags"], f"line {l['line']}: low confidence must be flagged"


# Quantities and pack units as written in the RFQ text (read from data/rfqs, not the answer key).
# Each key is a substring of as_written; covers quantity before, after, "x N", "qty N" and table columns.
EXPECTED_FROM_TEXT = {
    "rfq_01_email": {"6204-2RS": (20, "EA"), "A42": (10, None), "RL159429": (3, None),
                     "hex bolts": (2, "BX"), "grease": (2, "CS")},
    "rfq_05_forwarded_chain": {"motor": (2, None), "gasket": (40, None), "grease": (3, "CS")},
    "rfq_06_messy": {"NF-778812": (4, None), "6205": (24, None), "forklift": (4, None)},
}


def test_quantity_and_pack_unit_positions(output):
    rfq_id, doc = output
    for key, (qty, unit) in EXPECTED_FROM_TEXT.get(rfq_id, {}).items():
        hits = [l for l in doc["lines"] if key.lower() in l["as_written"].lower()]
        assert len(hits) == 1, f"{rfq_id}: expected one line containing {key!r}, got {len(hits)}"
        assert hits[0]["quantity"] == qty, f"{rfq_id} {key}: quantity {hits[0]['quantity']} != {qty}"
        if unit:
            assert hits[0]["unit"] == unit, f"{rfq_id} {key}: unit {hits[0]['unit']} != {unit}"
