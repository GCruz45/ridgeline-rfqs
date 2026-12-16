"""Turn each RFQ format into something the model can read: text, or an image block."""
import base64
from pathlib import Path

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def read_rfq(path: Path) -> dict:
    """Return {"kind": "text", "text": ...} or {"kind": "image"|"document", "media_type": ..., "data": ...}."""
    ext = path.suffix.lower()
    if ext in (".txt", ".eml"):
        return {"kind": "text", "text": path.read_text(errors="replace")}
    if ext == ".pdf":
        # Reason: Claude reads PDFs natively, so no PDF parsing library is needed
        return {"kind": "document", "media_type": "application/pdf",
                "data": base64.standard_b64encode(path.read_bytes()).decode()}
    if ext in (".xlsx", ".xlsm"):
        import openpyxl

        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        out = []
        for ws in wb.worksheets:
            out.append(f"## Sheet: {ws.title}")
            for row in ws.iter_rows(values_only=True):
                cells = ["" if c is None else str(c) for c in row]
                if any(cells):
                    out.append(" | ".join(cells))
        return {"kind": "text", "text": "\n".join(out)}
    if ext in IMAGE_TYPES:
        data = base64.standard_b64encode(path.read_bytes()).decode()
        return {"kind": "image", "media_type": IMAGE_TYPES[ext], "data": data}
    raise ValueError(f"unsupported RFQ format: {ext}")
