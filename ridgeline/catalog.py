import csv
import re
from dataclasses import dataclass, field

from .config import DATA

PART_RE = re.compile(r"\bRL\d{6}\b")


def _norm_pn(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", s.upper())


@dataclass
class Catalog:
    products: dict = field(default_factory=dict)
    xref: dict = field(default_factory=dict)  # normalized competitor PN -> list of rows
    customers: list = field(default_factory=list)

    @classmethod
    def load(cls):
        cat = cls()
        with open(DATA / "products.csv", newline="") as f:
            cat.products = {r["part_number"]: r for r in csv.DictReader(f)}
        with open(DATA / "cross_reference.csv", newline="") as f:
            for r in csv.DictReader(f):
                cat.xref.setdefault(_norm_pn(r["competitor_part_number"]), []).append(r)
        with open(DATA / "customers.csv", newline="") as f:
            cat.customers = list(csv.DictReader(f))
        return cat

    def customer_ids(self):
        return {c["customer_id"] for c in self.customers}
