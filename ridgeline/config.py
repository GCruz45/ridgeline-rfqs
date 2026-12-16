from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RFQ_DIR = DATA / "rfqs"
OUTPUTS = ROOT / "outputs"

MODEL = "claude-haiku-5-5"
INFERENCE_GEO = "us"  # Reason: brief requires data to stay in the US (D6)
EFFORT = "low"

# Lines below this go to review with the low_confidence flag (D8). Tuned from evaluation results.
THRESHOLD = 0.8

UNIT_CODES = ("EA", "BX", "PK", "CS", "RL", "PR", "FT")
