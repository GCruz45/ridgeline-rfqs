"""Negative contract (D4): pipeline code never references the answer key."""
from pathlib import Path


def test_pipeline_never_mentions_answer_key():
    root = Path(__file__).resolve().parent.parent / "ridgeline"
    for py in root.glob("*.py"):
        text = py.read_text().lower()
        assert "answer_key" not in text and "answer-key" not in text, f"{py.name} references the answer key"
