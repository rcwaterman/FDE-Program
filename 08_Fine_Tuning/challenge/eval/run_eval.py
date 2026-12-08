"""Run the frozen harness against one system and (optionally) compare to the saved baseline.

  # closed baseline -> use_case/evals/baseline.json (run once, then never edit)
  uv run --with pillow --with anthropic python 08_Fine_Tuning/challenge/eval/run_eval.py \
      --system anthropic:claude-sonnet-5-5 --name baseline-sonnet-5-5 --save baseline

  # prompted / fine-tuned open model, compared with the baseline
  python 08_Fine_Tuning/challenge/eval/run_eval.py --system ollama:qwen2.5vl:7b --name prompted-qwen2.5vl-7b --compare
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from common import BASELINE, RESULTS, load_cases, preprocess_tag  # noqa: E402
from helpers import harness  # noqa: E402
from scorers import HEADLINE, SCORERS  # noqa: E402
import systems  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--split", default="eval", choices=["eval", "valid", "train", "all"])
    ap.add_argument("--limit", type=int, help="smoke test only: changes the fingerprint, so NOT comparable")
    ap.add_argument("--save", choices=["baseline"], help="write use_case/evals/baseline.json")
    ap.add_argument("--compare", action="store_true", help="compare against baseline.json")
    a = ap.parse_args(argv)

    cases = load_cases(a.split)
    if a.limit:
        cases = cases[: a.limit]
        print(f"WARNING: --limit {a.limit}: smoke test, fingerprint will not match the baseline")
    if a.save == "baseline" and (BASELINE.exists() or a.limit or a.split != "eval"):
        raise SystemExit("refusing: baseline exists, or --limit/--split given. Delete deliberately to re-baseline.")

    raw = systems.build(a.system, cases)
    outputs: dict[str, str] = {}  # harness.run truncates stored output to 2000 chars; keep it all

    def system(path: str) -> str:
        outputs[path] = text = raw(path)
        return text
    report = harness.run(cases, system, SCORERS, name=a.name,
                         meta={"system": a.system, "split": a.split, "headline": HEADLINE, "preprocess": preprocess_tag()},
                         progress=lambda i, n: print(f"\r{i}/{n}", end="", file=sys.stderr))
    print(file=sys.stderr)
    print(report)

    RESULTS.mkdir(exist_ok=True)
    harness.save(report, RESULTS / f"{a.name}.json")
    (RESULTS / f"{a.name}.outputs.jsonl").write_text(
        "".join(json.dumps({"input": k, "actual": v}) + "\n" for k, v in outputs.items()))
    (RESULTS / f"{a.name}.calls.jsonl").write_text(
        "\n".join(json.dumps(c) for c in systems.CALLS) + ("\n" if systems.CALLS else ""))
    if a.save == "baseline":
        harness.save(report, BASELINE)
        print(f"saved {BASELINE}")
    if a.compare:
        if not BASELINE.exists():
            raise SystemExit("no baseline.json yet: run the closed baseline first")
        print(harness.compare(harness.load(BASELINE), report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
