"""One schema-bound Claude Haiku call per RFQ (D6). The model extracts; it never matches or prices."""
import json

from .config import EFFORT, INFERENCE_GEO, MODEL, UNIT_CODES

NULLABLE_STR = {"anyOf": [{"type": "string"}, {"type": "null"}]}
NULLABLE_NUM = {"anyOf": [{"type": "number"}, {"type": "null"}]}

SCHEMA = {
    "type": "object",
    "properties": {
        "customer_id": NULLABLE_STR,
        "customer_name": NULLABLE_STR,
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "as_written": {"type": "string"},
                    "quantity": NULLABLE_NUM,
                    "unit": NULLABLE_STR,
                    "part_number_mentioned": NULLABLE_STR,
                    "description": {"type": "string"},
                    "extraction_confidence": {"type": "number"},
                    "issues": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["as_written", "quantity", "unit", "part_number_mentioned",
                             "description", "extraction_confidence", "issues"],
                "additionalProperties": False,
            },
        },
        "non_item_rows": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["customer_id", "customer_name", "lines", "non_item_rows"],
    "additionalProperties": False,
}

SYSTEM = """You extract line items from a request for quote (RFQ) sent to Ridgeline Industrial Supply.
You only transcribe and structure what the customer asked for. You never match parts, never invent part numbers, and never output prices or stock.

Customer: choose customer_id from the customer list below by company name, signature or email domain. If none clearly fits, use null.

Lines:
- One entry per requested item, in the order the items appear in the RFQ.
- as_written: the item text exactly as the customer wrote it (the final version, see amendments). Always keep any part number the customer wrote for the item, first. For table rows (PDF, spreadsheet), join the part-number and description cells, e.g. "NF-220418 3/4 brass ball valve FP"; leave out line numbers, quantity, unit and price columns.
- quantity: the number requested. If the customer gives no usable number ("a few", "some", "same as last time"), use null and add an issue. Never guess.
- unit: map to one of {units} when stated (ea/each/pcs->EA, box/boxes->BX, pack/pk->PK, case/cases->CS, roll->RL, pair->PR, ft/feet->FT). If no unit is stated, use null.
- part_number_mentioned: any part number written in the line (Ridgeline numbers look like RL123456; competitor numbers vary), copied exactly; else null. Do not treat sizes or specs (e.g. 6204-2RS, A42, 1/2-13) as part numbers.
- description: a short normalized product description useful for catalog search (type, size, spec). If the line refers to another line ("same as above but 1/2\""), write the full description with the referenced attributes filled in.
- extraction_confidence: 0 to 1, your confidence this line's fields are read correctly.
- issues: short snake_case reasons a human must resolve before quoting this line (e.g. quantity_missing, vague_reference, ambiguous_unit, illegible). Empty if none.
  Not issues: a plain count with no unit ("10 A42 v-belts", "RL159429 x 3" - that means the normal selling unit); an amendment you applied cleanly from a later message; a part number you copied exactly.
  ambiguous_unit only when the text gives two conflicting units (e.g. "300 (we usually get boxes)").

non_item_rows: header, total, note or shipping rows that are not items.

Forwarded or replied email chains: read the messages in chronological order by their Date headers (quoted chains usually show the newest message first). Treat each later message as an amendment to the earlier request: apply changes to quantity or spec, drop removed items, add new ones. Output only the final version the customer wants, once per item.

Customer list (customer_id,name,region,pricing_tier):
{customers}
"""


def build_system(customers: list) -> str:
    rows = "\n".join(f"{c['customer_id']},{c['name']},{c['region']},{c['pricing_tier']}" for c in customers)
    return SYSTEM.replace("{units}", ", ".join(UNIT_CODES)).replace("{customers}", rows)


def extract(client, rfq: dict, rfq_id: str, customers: list) -> dict:
    if rfq["kind"] == "image":
        content = [
            {"type": "image", "source": {"type": "base64", "media_type": rfq["media_type"], "data": rfq["data"]}},
            {"type": "text", "text": f"RFQ {rfq_id}: a photo of a handwritten list. Extract the line items."},
        ]
    elif rfq["kind"] == "document":
        content = [
            {"type": "document", "source": {"type": "base64", "media_type": rfq["media_type"], "data": rfq["data"]}},
            {"type": "text", "text": f"RFQ {rfq_id}: the attached PDF. Extract the line items."},
        ]
    else:
        content = f"RFQ {rfq_id}:\n\n<rfq>\n{rfq['text']}\n</rfq>"
    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        inference_geo=INFERENCE_GEO,
        output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        system=build_system(customers),
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason in ("refusal", "max_tokens"):
        raise RuntimeError(f"extraction stopped: {response.stop_reason}")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)
