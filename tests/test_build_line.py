"""Line rules applied after extraction (deterministic, no API)."""
import pytest

from ridgeline.catalog import Catalog
from ridgeline.pipeline import build_line


@pytest.fixture(scope="module")
def cat():
    return Catalog.load()


def item(as_written, qty, unit=None, pn=None, desc=None, issues=()):
    return {"as_written": as_written, "quantity": qty, "unit": unit, "part_number_mentioned": pn,
            "description": desc or as_written, "extraction_confidence": 0.95, "issues": list(issues)}


def test_cross_reference_to_discontinued_goes_to_review(cat):
    l = build_line(1, item("APX-HF-JIC08-90 elbow", 25, "EA", "APX-HF-JIC08-90"), cat)
    # Answer key: a discontinued match is replaced by its successor and still reviewed
    assert l["ridgeline_part_number"] == "RL120374" and l["match_method"] == "cross_reference"
    assert l["needs_review"] and "discontinued_replaced" in l["flags"] and "RL150432" in l["note"]


def test_competitor_number_not_in_sheet_goes_to_review(cat):
    l = build_line(1, item("NF-778812 x 4", 4, None, "NF-778812"), cat)
    assert l["needs_review"] and "competitor_part_not_in_cross_reference" in l["flags"]


@pytest.mark.parametrize("unit", ["BX", "CS", "PK"])
def test_pack_requested_but_catalog_sells_pieces(cat, unit):
    # RL171482 (6204-2RS bearing) is sold EA
    l = build_line(1, item("RL171482", 2, unit), cat)
    assert "unit_mismatch" in l["flags"] and l["needs_review"]


def test_pieces_requested_but_catalog_sells_boxes(cat):
    # RL159429 (#40 chain) is sold BX
    l = build_line(1, item("RL159429 x 30 ea", 30, "EA"), cat)
    assert "unit_mismatch" in l["flags"]


def test_bare_count_takes_catalog_unit(cat):
    l = build_line(1, item("RL159429 x 3", 3, None), cat)
    assert l["unit"] == "BX" and "unit_mismatch" not in l["flags"]


@pytest.mark.parametrize("qty", [0, -2, "a few", True])
def test_bad_quantity_becomes_null_and_flagged(cat, qty):
    l = build_line(1, item("RL171482", qty, "EA"), cat)
    assert l["quantity"] is None and l["needs_review"]
