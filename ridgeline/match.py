"""Deterministic matching (D7): Ridgeline part number -> cross-reference -> fuzzy description."""
import re

from .catalog import PART_RE, _norm_pn

FUZZY_MIN = 60  # rapidfuzz score below this is no match at all


def normalize(text: str) -> str:
    """Lowercase; keep fractions as one token; spell out inch and pound marks so sizes compare."""
    t = text.lower()
    t = re.sub(r"(\d+)[\s-]+(\d+)\s*/\s*(\d+)", r"\1w\2f\3", t)  # 1-1/2 -> 1w1f2, never equals 1/2
    t = re.sub(r"(\d+)\s*/\s*(\d+)", r"\1f\2", t)      # 1/2 -> 1f2, so it never equals "2"
    t = re.sub(r'(\d)\s*(?:"|”|in\b|inch\b)', r"\1 in", t)
    t = re.sub(r"(\d)\s*#", r"\1 lb", t)
    t = re.sub(r"\bbrgs?\b", "bearing", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def match_line(desc: str, as_written: str, pn_mentioned, catalog) -> dict:
    """Return {"part": str|None, "method": str|None, "confidence": float, "flags": [...], "notes": [...]}."""
    flags, notes = [], []
    text = f"{pn_mentioned or ''} {as_written}"

    # 1. Ridgeline part number written in the line
    for pn in PART_RE.findall(text.upper()):
        if pn in catalog.products:
            return {"part": pn, "method": "ridgeline_part_number", "confidence": 0.99, "flags": flags, "notes": notes}
        flags.append("unknown_ridgeline_part_number")

    # 2. Competitor part number via the cross-reference sheet
    candidates = [pn_mentioned] if pn_mentioned else []
    candidates += re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]{3,}", as_written)
    for cand in candidates:
        rows = catalog.xref.get(_norm_pn(cand))
        if not rows:
            continue
        targets = list(dict.fromkeys(r["ridgeline_part_number"] for r in rows))
        conf = 0.95
        if len(targets) > 1:
            flags.append("ambiguous_cross_reference")
            notes.append(f"{cand} maps to {', '.join(targets)}")
            conf = 0.5
        for r in rows:
            if r["notes"]:
                flags.append("cross_reference_note")
                notes.append(f"cross-reference note: {r['notes']}")
                conf = min(conf, 0.75)
        return {"part": targets[0], "method": "cross_reference", "confidence": conf,
                "flags": flags, "notes": notes}
    if pn_mentioned and not PART_RE.search(pn_mentioned.upper()):
        flags.append("competitor_part_not_in_cross_reference")

    # 3. Fuzzy description match against the catalog
    from rapidfuzz import fuzz, process

    choices = {pn: p["description"] for pn, p in catalog.products.items()}
    best = process.extractOne(desc or as_written, choices, scorer=fuzz.token_set_ratio, processor=normalize)
    if best and best[1] >= FUZZY_MIN:
        _, score, pn = best
        # Reason: a description match is the least reliable method, so cap its confidence below exact methods
        return {"part": pn, "method": "description", "confidence": round(score / 100 * 0.9, 3),
                "flags": flags, "notes": notes}
    flags.append("no_match")
    return {"part": None, "method": None, "confidence": 0.0, "flags": flags, "notes": notes}
