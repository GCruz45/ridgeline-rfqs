import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"

RFQ_IDS = [p.stem for p in sorted((DATA / "rfqs").iterdir()) if p.is_file()]


@pytest.fixture(scope="session")
def products():
    with open(DATA / "products.csv", newline="") as f:
        return {r["part_number"]: r for r in csv.DictReader(f)}


@pytest.fixture(scope="session")
def customers():
    with open(DATA / "customers.csv", newline="") as f:
        return {r["customer_id"] for r in csv.DictReader(f)}


@pytest.fixture(scope="session")
def cross_reference():
    with open(DATA / "cross_reference.csv", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(params=RFQ_IDS)
def output(request):
    path = OUTPUTS / f"{request.param}.json"
    assert path.exists(), f"missing output file {path.name}: run the pipeline first"
    return request.param, json.loads(path.read_text())
