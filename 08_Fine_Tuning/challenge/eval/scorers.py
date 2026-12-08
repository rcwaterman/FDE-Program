"""Scorers for the page-extraction harness. FROZEN: changing one means re-running the baseline.

Signature required by helpers.harness: scorer(actual_text, case) -> float in [0, 1].
The denominator is fixed by the *expected* rows: a missing row, a missing field,
or unparseable output scores 0 for those fields. Nothing is ever skipped.
"""
from __future__ import annotations

import json
import re

from common import FIELDS


def _parse(text: str) -> list[dict] | None:
    try:
        m = re.search(r"\{.*\}", text, re.S)
        rows = json.loads(m.group(0))["rows"] if m else None
        return rows if isinstance(rows, list) and all(isinstance(r, dict) for r in rows) else None
    except Exception:
        return None


def _norm(v):
    if isinstance(v, dict):
        v = v.get("value")
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        n = round(float(str(v).replace(",", "").replace("$", "").strip()), 4)
        # A written 0 and an empty cell are the same thing for pay. No label holds an explicit
        # zero (checked: 0 of 8,463 fields), so this cannot hide a real value. The literal string
        # "null" is NOT blank: that is a model error and still scores wrong.
        return None if n == 0 else n
    except ValueError:
        return re.sub(r"\s+", " ", str(v)).strip().lower()


def _status(v):
    return v.get("status") if isinstance(v, dict) else None


def _align(expected: list[dict], got: list[dict]) -> list[dict | None]:
    """Match predicted rows to expected rows by emp_num; leftovers fill by position."""
    by_emp = {}
    for g in got:
        by_emp.setdefault(_norm(g.get("emp_num")), g)
    used, matched = set(), []
    for e in expected:
        g = by_emp.get(_norm(e.get("emp_num")))
        if g is not None and id(g) not in used and _norm(e.get("emp_num")) is not None:
            used.add(id(g))
        else:
            g = None
        matched.append(g)
    spare = [g for g in got if id(g) not in used]
    return [g if g is not None else (spare.pop(0) if spare else None) for g in matched]


def _pairs(actual: str, case: dict):
    expected = json.loads(case["output"])["rows"]
    got = _parse(actual) or []
    return expected, _align(expected, got)


def valid_json(actual: str, case: dict) -> float:
    return 1.0 if _parse(actual) is not None else 0.0


def field_accuracy(actual: str, case: dict) -> float:
    """Share of all expected (row, field) values reproduced exactly (null must match null)."""
    expected, matched = _pairs(actual, case)
    ok = sum(1 for e, g in zip(expected, matched) if g is not None
             for f in FIELDS if _norm(e.get(f)) == _norm(g.get(f)))
    return ok / (len(expected) * len(FIELDS))


def filled_recall(actual: str, case: dict) -> float:
    """Of the expected non-null values (the ones that matter for pay), how many were reproduced."""
    expected, matched = _pairs(actual, case)
    tot = ok = 0
    for e, g in zip(expected, matched):
        for f in FIELDS:
            if _norm(e.get(f)) is not None:
                tot += 1
                ok += g is not None and _norm(e.get(f)) == _norm(g.get(f))
    return ok / tot if tot else 1.0


def no_invented(actual: str, case: dict) -> float:
    """1 minus the share of expected-null fields the model filled with a value (hallucination guard)."""
    expected, matched = _pairs(actual, case)
    tot = bad = 0
    for e, g in zip(expected, matched):
        for f in FIELDS:
            if _norm(e.get(f)) is None:
                tot += 1
                bad += g is not None and _norm(g.get(f)) is not None
    return 1 - bad / tot if tot else 1.0


def row_recall(actual: str, case: dict) -> float:
    """Share of expected rows whose every field is correct."""
    expected, matched = _pairs(actual, case)
    ok = sum(1 for e, g in zip(expected, matched)
             if g is not None and all(_norm(e.get(f)) == _norm(g.get(f)) for f in FIELDS))
    return ok / len(expected)


SCORERS = {"valid_json": valid_json, "field_accuracy": field_accuracy, "filled_recall": filled_recall,
           "no_invented": no_invented, "row_recall": row_recall}
HEADLINE = "field_accuracy"
