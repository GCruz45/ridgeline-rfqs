"""Measure latency and token cost of the extraction call per RFQ. Does not write outputs/.

Usage: python -m evaluation.measure [rounds]
"""
import json
import statistics
import sys
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from ridgeline.catalog import Catalog
from ridgeline.config import EFFORT, INFERENCE_GEO, MODEL, RFQ_DIR
from ridgeline.extract import SCHEMA, build_system, extract  # noqa: F401
from ridgeline.readers import read_rfq

# claude-haiku-5-5, USD per million tokens (claude-api skill model table); x1.1 for inference_geo="us"
PRICE_IN, PRICE_OUT, GEO_MULT = 0.10, 0.50, 1.1


def p95(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(0.95 * (len(xs) - 1)))]


def main(rounds=3):
    load_dotenv()
    client = anthropic.Anthropic()
    catalog = Catalog.load()
    rows = []
    for r in range(rounds):
        for path in sorted(p for p in RFQ_DIR.iterdir() if p.is_file()):
            rfq = read_rfq(path)
            calls = []

            # Reason: wrap messages.create to capture usage without changing pipeline code
            orig = client.messages.create

            def spy(**kw):
                resp = orig(**kw)
                calls.append(resp)
                return resp

            client.messages.create = spy
            t0 = time.perf_counter()
            extract(client, rfq, path.stem, catalog.customers)
            dt = time.perf_counter() - t0
            client.messages.create = orig
            u = calls[-1].usage
            cost = (u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT) / 1e6 * GEO_MULT
            rows.append({"rfq": path.stem, "round": r, "seconds": round(dt, 2), "input_tokens": u.input_tokens,
                         "output_tokens": u.output_tokens, "cost_usd": round(cost, 6),
                         "inference_geo": getattr(u, "inference_geo", None)})
            print(rows[-1])
    secs = [x["seconds"] for x in rows]
    costs = [x["cost_usd"] for x in rows]
    summary = {
        "calls": len(rows), "model": MODEL, "effort": EFFORT, "inference_geo": INFERENCE_GEO,
        "latency_s": {"mean": round(statistics.mean(secs), 2), "p50": round(statistics.median(secs), 2),
                      "p95": round(p95(secs), 2), "max": round(max(secs), 2)},
        "cost_usd": {"mean": round(statistics.mean(costs), 6), "p95": round(p95(costs), 6),
                     "per_400_rfqs": round(statistics.mean(costs) * 400, 2)},
        "tokens_mean": {"input": round(statistics.mean(x["input_tokens"] for x in rows)),
                        "output": round(statistics.mean(x["output_tokens"] for x in rows))},
    }
    out = Path(__file__).resolve().parent / "cost_latency.json"
    out.write_text(json.dumps({"summary": summary, "calls": rows}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
