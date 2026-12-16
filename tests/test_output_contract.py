"""Contract tests on outputs/*.json: the shape the brief and check_submission.py require."""
import re

from conftest import RFQ_IDS

PART_RE = re.compile(r"^RL\d{6}$")
LINE_KEYS = {"line", "as_written", "quantity", "unit", "ridgeline_part_number",
             "match_method", "confidence", "needs_review", "flags", "note"}
TOP_KEYS = {"rfq_id", "customer_id", "lines", "customer_name", "non_item_rows"}
MATCH_METHODS = {"ridgeline_part_number", "cross_reference", "description", "llm", None}
STUB_ALLOWED = "rfq_04_handwritten"


def test_six_rfqs_in_data():
    assert len(RFQ_IDS) == 6


def test_top_level(output, customers):
    rfq_id, doc = output
    assert set(doc) <= TOP_KEYS, f"unknown top-level keys: {set(doc) - TOP_KEYS}"
    assert doc["rfq_id"] == rfq_id
    assert doc["customer_id"] is None or doc["customer_id"] in customers
    assert isinstance(doc["lines"], list) and doc["lines"], "every RFQ needs at least one line"


def test_lines_numbered_in_order(output):
    _, doc = output
    assert [l["line"] for l in doc["lines"]] == list(range(1, len(doc["lines"]) + 1))


def test_line_keys_exact(output):
    _, doc = output
    for l in doc["lines"]:
        missing = LINE_KEYS - {"note"} - set(l)
        extra = set(l) - LINE_KEYS
        assert not missing, f"line {l.get('line')}: missing {missing}"
        assert not extra, f"line {l.get('line')}: unknown keys {extra}"
        assert isinstance(l["as_written"], str) and l["as_written"].strip()


def test_no_prices_anywhere(output):
    """Negative contract: the pipeline never outputs a price or stock figure."""
    _, doc = output

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                assert not re.search(r"price|cost|stock", k, re.I), f"forbidden key {k}"
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(doc)


def test_stub_only_on_photo(output):
    rfq_id, doc = output
    for l in doc["lines"]:
        if "stub" in l["flags"]:
            assert rfq_id == STUB_ALLOWED, f"{rfq_id} may not be a stub"
            assert l["needs_review"] is True
            assert l.get("note"), "a stub must explain itself in note"
