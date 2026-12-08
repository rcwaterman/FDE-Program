"""A/B comparison of two saved runs on the same pages. Works for any pair: prompted vs fine-tuned,
model vs model, prompt vs prompt. Needs results/<name>.outputs.jsonl written by run_eval.py.

  python eval/ab_compare.py prompted-qwen25vl3b ft-qwen25vl3b-r8 [--tolerance 0.02]

Verdict rule (fixed before any real run):
  B BETTER      95% paired-bootstrap CI of (B - A) on pooled field accuracy excludes 0 (lower > 0)
  B NOT WORSE   CI lower bound > -tolerance
  A BETTER      CI upper < 0
  otherwise     INCONCLUSIVE at this n; never reported as a win.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
from common import DATA, FIELDS, RESULTS, load_cases  # noqa: E402
from scorers import _norm, _pairs, _parse  # noqa: E402
from stats import paired_diff, ratio_ci  # noqa: E402


def load_outputs(name: str) -> dict[str, str]:
    path = RESULTS / f"{name}.outputs.jsonl"
    return {r["input"]: r["actual"] for r in map(json.loads, path.read_text().splitlines()) if r}


def page_hits(actual: str, case: dict) -> dict:
    """Per-page counts: pooled (hits, total) plus per-field and per-status detail."""
    expected, matched = _pairs(actual, case)
    per_field = {f: [0, 0] for f in FIELDS}
    for e, g in zip(expected, matched):
        for f in FIELDS:
            per_field[f][1] += 1
            per_field[f][0] += g is not None and _norm(e.get(f)) == _norm(g.get(f))
    hits = sum(v[0] for v in per_field.values())
    total = sum(v[1] for v in per_field.values())
    return {"hits": hits, "total": total, "fields": per_field, "valid": _parse(actual) is not None}


def manifest() -> dict[str, dict]:
    out = {}
    for line in (DATA / "manifest.jsonl").read_text().splitlines():
        if line.strip():
            m = json.loads(line)
            out[m["file"]] = m["variation"]
    return out


def slices(var: dict) -> dict[str, str]:
    orient = var.get("orientation_deg", 0) % 360
    q = int(orient // 90)
    scale = var.get("scale_requested", 1)
    return {
        "readability": str(var.get("readability", {}).get("profile", "?")),
        "orientation": ["0-89", "90-179", "180-269", "270-359"][q],
        "scale": "<0.87" if scale < 0.87 else ">=0.87",
        "perspective": "<12.5deg" if var.get("perspective_deg", 0) < 12.5 else ">=12.5deg",
    }


def verdict(d: dict, tol: float) -> str:
    lo, hi = d["ci95"]
    if lo > 0:
        return "B BETTER"
    if hi < 0:
        return "A BETTER"
    return "B NOT WORSE (inconclusive on better)" if lo > -tol else "INCONCLUSIVE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--tolerance", type=float, default=0.02)
    ap.add_argument("--allow-preprocess-diff", action="store_true",
                    help="the preprocessing IS the thing being compared (labels the report)")
    ap.add_argument("--split", default="eval", choices=["eval", "valid", "train", "all"])
    args = ap.parse_args(argv)

    cases = {c["input"]: c for c in load_cases(args.split)}
    oa, ob = load_outputs(args.a), load_outputs(args.b)
    if set(oa) != set(ob) or not set(oa) <= set(cases):
        raise SystemExit(f"page sets differ or are not in the {args.split} split: "
                         f"only A {len(set(oa) - set(ob))}, only B {len(set(ob) - set(oa))}, "
                         f"outside split {len(set(oa) - set(cases))}. Refusing to compare.")
    from helpers import harness
    pre = [harness.load(RESULTS / f"{n}.json").meta.get("preprocess") for n in (args.a, args.b)]
    if pre[0] != pre[1] and not args.allow_preprocess_diff:
        raise SystemExit(f"preprocessing differs (A {pre[0]}, B {pre[1]}): not an A/B on the same inputs. Refusing.")
    pages = sorted(oa)
    A = {p: page_hits(oa[p], cases[p]) for p in pages}
    B = {p: page_hits(ob[p], cases[p]) for p in pages}
    pairs = [((A[p]["hits"], A[p]["total"]), (B[p]["hits"], B[p]["total"])) for p in pages]

    def pooled(R):
        return sum(r["hits"] for r in R.values()) / sum(r["total"] for r in R.values())

    ci_a = ratio_ci([(A[p]["hits"], A[p]["total"]) for p in pages])
    ci_b = ratio_ci([(B[p]["hits"], B[p]["total"]) for p in pages])
    d = paired_diff(pairs)
    lines = [f"# A/B: {args.a} (A) vs {args.b} (B) on {len(pages)} pages ({args.split} split)", ""]
    if pre[0] != pre[1]:
        lines += [f"> PREPROCESSING DIFFERS ON PURPOSE: A {pre[0]}, B {pre[1]}. Same model; this measures preprocessing, not a model change.", ""]
    lines += ["| | A | B |", "|---|---|---|",
              f"| pooled field accuracy | {pooled(A):.3f} [{ci_a[0]:.3f}, {ci_a[1]:.3f}] | {pooled(B):.3f} [{ci_b[0]:.3f}, {ci_b[1]:.3f}] |",
              f"| valid JSON pages | {sum(r['valid'] for r in A.values())}/{len(pages)} | {sum(r['valid'] for r in B.values())}/{len(pages)} |", ""]
    lines.append(f"Paired difference (B - A): {d}")
    lines.append(f"**Verdict: {verdict(d, args.tolerance)}** (tolerance {args.tolerance})")

    lines += ["", "## Per field (accuracy A -> B)", "", "| field | A | B | change |", "|---|---|---|---|"]
    for f in FIELDS:
        fa = sum(A[p]["fields"][f][0] for p in pages) / sum(A[p]["fields"][f][1] for p in pages)
        fb = sum(B[p]["fields"][f][0] for p in pages) / sum(B[p]["fields"][f][1] for p in pages)
        lines.append(f"| {f} | {fa:.2f} | {fb:.2f} | {fb - fa:+.2f} |")

    var = manifest()
    lines += ["", "## Per slice of the synthetic variation axes (pooled accuracy A -> B, n pages)", ""]
    groups: dict[tuple, list] = defaultdict(list)
    for p in pages:
        for axis, val in slices(var.get(Path(p).name, {})).items():
            groups[(axis, val)].append(p)
    lines += ["| axis | value | pages | A | B |", "|---|---|---|---|---|"]
    for (axis, val), ps in sorted(groups.items()):
        ha = sum(A[p]["hits"] for p in ps) / sum(A[p]["total"] for p in ps)
        hb = sum(B[p]["hits"] for p in ps) / sum(B[p]["total"] for p in ps)
        lines.append(f"| {axis} | {val} | {len(ps)} | {ha:.2f} | {hb:.2f} |")

    up = [p for p in pages if B[p]["hits"] > A[p]["hits"]]
    down = [p for p in pages if B[p]["hits"] < A[p]["hits"]]
    lines += ["", f"Pages improved: {len(up)}, worse: {len(down)}, unchanged: {len(pages) - len(up) - len(down)}"]
    if down:
        lines.append("Worse pages: " + ", ".join(Path(p).name for p in down))

    report = "\n".join(lines)
    print(report)
    (RESULTS / f"ab-{args.a}-vs-{args.b}.md").write_text(report + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
