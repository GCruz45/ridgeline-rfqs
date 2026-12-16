"""Run all RFQs: read -> extract (LLM) -> match (code) -> validate -> outputs/<rfq>.json."""
import json
import sys

from .catalog import Catalog
from .config import OUTPUTS, RFQ_DIR, THRESHOLD, UNIT_CODES
from .match import match_line
from .readers import IMAGE_TYPES, read_rfq


def build_line(n: int, item: dict, catalog) -> dict:
    flags = list(dict.fromkeys(i for i in item.get("issues", []) if i))
    notes = []

    qty = item.get("quantity")
    if qty is not None and (isinstance(qty, bool) or not isinstance(qty, (int, float)) or qty <= 0):
        qty = None
        flags.append("quantity_invalid")
    if qty is None and "quantity_missing" not in flags and "quantity_invalid" not in flags:
        flags.append("quantity_missing")
    if isinstance(qty, float) and qty.is_integer():
        qty = int(qty)

    unit = (item.get("unit") or "").strip().upper() or None
    if unit is not None and unit not in UNIT_CODES:
        flags.append("unit_unrecognized")
        notes.append(f"unit as read: {unit}")
        unit = None

    m = match_line(item.get("description", ""), item["as_written"], item.get("part_number_mentioned"), catalog)
    flags += m["flags"]
    notes += m["notes"]
    part = m["part"]

    if part:
        product = catalog.products[part]
        if unit is None and qty is not None:
            # Reason: a bare count ("RL159429 x 3") means the catalog's selling unit
            unit = product["unit"]
        elif unit is not None and unit != product["unit"]:
            flags.append("unit_mismatch")
            notes.append(f"requested {unit}, catalog sells {product['unit']}")
        if product["status"] == "discontinued":
            successor = product["replaced_by"]
            if successor in catalog.products:
                # Reason: quote the live successor, but a human confirms the substitution
                flags.append("discontinued_replaced")
                notes.append(f"{part} is discontinued; quoting replacement {successor}")
                part = successor
            else:
                flags.append("discontinued")
                notes.append(f"{part} is discontinued with no replacement")

    extraction_conf = float(item.get("extraction_confidence", 0.5))
    confidence = round(min(m["confidence"], max(0.0, min(1.0, extraction_conf))), 3) if part else None
    if part and confidence < THRESHOLD:
        flags.append("low_confidence")

    flags = list(dict.fromkeys(flags))
    line = {
        "line": n,
        "as_written": item["as_written"].strip() or "(blank)",
        "quantity": qty,
        "unit": unit,
        "ridgeline_part_number": part,
        "match_method": m["method"],
        "confidence": confidence,
        "needs_review": bool(flags),
        "flags": flags,
    }
    if notes:
        line["note"] = "; ".join(notes)
    return line


def stub(rfq_id: str, reason: str, flag: str) -> dict:
    return {"rfq_id": rfq_id, "customer_id": None, "lines": [{
        "line": 1, "as_written": "entire RFQ", "quantity": None, "unit": None,
        "ridgeline_part_number": None, "match_method": None, "confidence": None,
        "needs_review": True, "flags": [flag], "note": reason,
    }]}


def process_rfq(path, client, catalog) -> dict:
    rfq_id = path.stem
    try:
        rfq = read_rfq(path)
        data = extract(client, rfq, rfq_id, catalog.customers)
    except Exception as exc:  # Reason: one bad RFQ must not stop the batch; it goes to a human instead
        is_photo = path.suffix.lower() in IMAGE_TYPES
        reason = f"{'photo source' if is_photo else 'extraction failed'}: {type(exc).__name__}: {exc}"
        return stub(rfq_id, reason, "stub" if is_photo else "extraction_failed")

    customer_id = data.get("customer_id")
    if customer_id not in catalog.customer_ids():
        customer_id = None
    lines = [build_line(i, item, catalog) for i, item in enumerate(data.get("lines", []), start=1)]
    if not lines:
        return stub(rfq_id, "model found no line items", "stub" if path.suffix.lower() in IMAGE_TYPES else "no_lines_found")
    out = {"rfq_id": rfq_id, "customer_id": customer_id, "customer_name": data.get("customer_name"), "lines": lines}
    if data.get("non_item_rows"):
        out["non_item_rows"] = data["non_item_rows"]
    return out


def main(argv=None):
    import anthropic
    from dotenv import load_dotenv

    load_dotenv()
    client = anthropic.Anthropic()
    catalog = Catalog.load()
    OUTPUTS.mkdir(exist_ok=True)
    paths = sorted(p for p in RFQ_DIR.iterdir() if p.is_file())
    if argv:
        paths = [p for p in paths if p.stem in argv]
    for path in paths:
        out = process_rfq(path, client, catalog)
        (OUTPUTS / f"{path.stem}.json").write_text(json.dumps(out, indent=2) + "\n")
        review = sum(l["needs_review"] for l in out["lines"])
        print(f"{path.stem}: {len(out['lines'])} lines, {review} need review, customer {out['customer_id']}")


from .extract import extract  # noqa: E402

if __name__ == "__main__":
    main(sys.argv[1:])
