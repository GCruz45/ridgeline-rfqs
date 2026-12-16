"""Matcher unit tests (deterministic, no API). Cases come from real misses in the first run."""
import pytest

from ridgeline.catalog import Catalog
from ridgeline.match import match_line


@pytest.fixture(scope="module")
def cat():
    return Catalog.load()


@pytest.mark.parametrize("desc,expected", [
    ("6204-2RS bearings", "RL171482"),          # run 1: no_match (case/punctuation)
    ('2" flange gaskets 150#', "RL118373"),     # must not pick the 1/2 in gasket
    ("6205 2RS brgs", "RL104165"),              # run 1: matched a 6201 bearing
    ("3/4 brass ball valve FP", "RL134741"),
    ("1/2 in brass ball valve full port", "RL172063"),  # eval: matched 1-1/2 in
])
def test_description_match(cat, desc, expected):
    m = match_line(desc, desc, None, cat)
    assert m["part"] == expected and m["method"] == "description"


def test_ridgeline_part_number_wins(cat):
    m = match_line("roller chain", "RL159429 x 3", None, cat)
    assert (m["part"], m["method"]) == ("RL159429", "ridgeline_part_number")


def test_cross_reference_with_note(cat):
    m = match_line("gear oil", "MRD984642 x 2", "MRD984642", cat)
    assert m["part"] == "RL195448" and m["method"] == "cross_reference"
    assert "cross_reference_note" in m["flags"]


def test_ambiguous_cross_reference(cat):
    m = match_line("fitting", "NF-610338 x 5", "NF-610338", cat)
    assert "ambiguous_cross_reference" in m["flags"] and m["confidence"] < 0.8


def test_no_match_for_unknown_item(cat):
    m = match_line("forklift tires 18x7-8", "forklift tires 18x7-8 x4", None, cat)
    assert m["part"] is None and "no_match" in m["flags"]
