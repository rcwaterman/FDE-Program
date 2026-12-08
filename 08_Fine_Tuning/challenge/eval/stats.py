"""Uncertainty for the evaluation numbers, by case.

Values in one case are not independent (one bad page or one misread legend spoils many of them), so a count of
values overstates the evidence. Every interval and test here resamples or compares whole cases. Seeded, so the
same scores always give the same numbers.
"""

import random
from math import comb

SEED = 20261124
ROUNDS = 2000


def ratio_ci(cases: list[tuple[int, int]], rounds: int = ROUNDS, seed: int = SEED) -> tuple[float, float] | None:
    """95% case-level bootstrap interval of sum(hits) / sum(total). cases: one (hits, total) per case."""
    cases = [c for c in cases if c[1]]
    if not cases:
        return None
    rng = random.Random(seed)
    k = len(cases)
    stats = []
    for _ in range(rounds):
        pick = [cases[rng.randrange(k)] for _ in range(k)]
        stats.append(sum(h for h, _ in pick) / sum(t for _, t in pick))
    return _interval(stats)


def paired_diff(
    pairs: list[tuple[tuple[int, int], tuple[int, int]]], rounds: int = ROUNDS, seed: int = SEED
) -> dict | None:
    """Change in pooled accuracy from a previous run to this one, over the cases scored in both.

    pairs: one ((hits, total) before, (hits, total) now) per case. Returns the difference, its 95% paired
    bootstrap interval (the same cases are drawn for both runs), and a two-sided sign test over cases whose
    accuracy went up or down.
    """
    pairs = [p for p in pairs if p[0][1] and p[1][1]]
    if not pairs:
        return None

    def diff(ps):
        return sum(n[0] for _, n in ps) / sum(n[1] for _, n in ps) - sum(b[0] for b, _ in ps) / sum(b[1] for b, _ in ps)

    rng = random.Random(seed)
    k = len(pairs)
    stats = [diff([pairs[rng.randrange(k)] for _ in range(k)]) for _ in range(rounds)]
    up = sum(n[0] / n[1] > b[0] / b[1] for b, n in pairs)
    down = sum(n[0] / n[1] < b[0] / b[1] for b, n in pairs)
    lo, hi = _interval(stats)
    return {
        "cases": k,
        "accuracy_change": round(diff(pairs), 4),
        "ci95": [lo, hi],
        "cases_better": up,
        "cases_worse": down,
        "cases_same": k - up - down,
        "sign_test_p": round(sign_test(up, down), 4),
    }


def sign_test(up: int, down: int) -> float:
    """Two-sided exact sign test: the chance of a split at least this uneven if up and down were equally likely."""
    n = up + down
    if not n:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(up, down) + 1)) / 2**n
    return min(1.0, 2 * tail)


def _interval(stats: list[float]) -> tuple[float, float]:
    s = sorted(stats)
    return round(s[int(0.025 * (len(s) - 1))], 4), round(s[int(0.975 * (len(s) - 1))], 4)
