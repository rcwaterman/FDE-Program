"""Cost per 1k requests and p95 latency from the *.calls.jsonl logs run_eval.py writes.

  python eval/cost_latency.py results/baseline-sonnet-5-5 results/prompted-qwen2.5vl-7b results/ft-r8 \
      --local-usd-per-hour 0.60
Closed cost = tokens x list price (same numbers as src/payroll_timesheet_pipeline/observability/pricing.py:
claude-sonnet-5-5 $2.00 in / $10.00 out per MTok; no cache hits in this eval). Local marginal API cost is
$0; the amortised figure needs an explicit hardware assumption (--local-usd-per-hour), which is printed
with the result so nobody mistakes it for a measurement. Latency is wall-clock per page on THIS machine.
"""
import argparse
import json
import math
from pathlib import Path

PRICE = {"claude-sonnet-5-5": (2.00, 10.00), "claude-opus-5-5": (4.00, 20.00)}


def p95(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, math.ceil(0.95 * len(xs)) - 1)] if xs else float("nan")


ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="+", help="result path stems, without extension")
ap.add_argument("--local-usd-per-hour", type=float, default=None)
a = ap.parse_args()

print(f"{'run':38} {'n':>3} {'p50 s':>7} {'p95 s':>7} {'$/1k req':>10}  basis")
for stem in a.runs:
    calls = [json.loads(l) for l in Path(f"{stem}.calls.jsonl").read_text().splitlines() if l.strip()]
    if not calls:
        print(f"{stem:38} no calls logged")
        continue
    secs = [c["seconds"] for c in calls]
    m = calls[0]["model"]
    if m in PRICE:
        usd = sum(c["input_tokens"] * PRICE[m][0] + c["output_tokens"] * PRICE[m][1] for c in calls) / 1e6
        per1k, basis = usd / len(calls) * 1000, "list price x measured tokens"
    elif a.local_usd_per_hour is not None:
        per1k = sum(secs) / len(secs) / 3600 * a.local_usd_per_hour * 1000
        basis = f"ASSUMED ${a.local_usd_per_hour}/h hardware, serial, 100% utilisation"
    else:
        per1k, basis = 0.0, "marginal API cost $0 (amortised not set)"
    print(f"{Path(stem).name:38} {len(calls):>3} {sorted(secs)[len(secs)//2]:>7.1f} {p95(secs):>7.1f} {per1k:>10.2f}  {basis}")
