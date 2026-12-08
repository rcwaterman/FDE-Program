# A/B: A-qwen3vl2b-base-rect1568 (A) vs B-qwen3vl2b-r4-rect1568 (B) on 26 pages (eval split)

| | A | B |
|---|---|---|
| pooled field accuracy | 0.783 [0.704, 0.843] | 0.965 [0.955, 0.973] |
| valid JSON pages | 25/26 | 26/26 |

Paired difference (B - A): {'cases': 26, 'accuracy_change': 0.1811, 'ci95': [0.1224, 0.2604], 'cases_better': 26, 'cases_worse': 0, 'cases_same': 0, 'sign_test_p': 0.0}
**Verdict: B BETTER** (tolerance 0.02)

## Per field (accuracy A -> B)

| field | A | B | change |
|---|---|---|---|
| emp_num | 0.92 | 1.00 | +0.08 |
| emp_first_name | 0.92 | 1.00 | +0.08 |
| emp_last_name | 0.92 | 1.00 | +0.08 |
| pay_rate | 0.76 | 1.00 | +0.24 |
| reg_hours | 0.66 | 0.93 | +0.27 |
| ot_hours | 0.73 | 0.97 | +0.25 |
| vac_hours | 0.86 | 0.96 | +0.10 |
| sick_hours | 0.94 | 1.00 | +0.06 |
| holiday_hours | 0.91 | 0.90 | -0.01 |
| pto_hours | 0.94 | 0.98 | +0.04 |
| other_hours | 0.90 | 0.94 | +0.04 |
| cash_tip_amt | 0.66 | 0.80 | +0.15 |
| credit_tip_amt | 0.94 | 1.00 | +0.06 |
| bonus_amt | 0.88 | 0.89 | +0.01 |
| comm_amt | 0.96 | 1.00 | +0.04 |
| other_amt | 0.75 | 0.88 | +0.13 |
| department | 0.78 | 1.00 | +0.22 |
| deduct_code | 0.24 | 0.99 | +0.75 |
| deduction_amt | 0.37 | 1.00 | +0.63 |
| project | 0.70 | 1.00 | +0.30 |
| job | 0.70 | 1.00 | +0.30 |

## Per slice of the synthetic variation axes (pooled accuracy A -> B, n pages)

| axis | value | pages | A | B |
|---|---|---|---|---|
| orientation | 0-89 | 6 | 0.77 | 0.97 |
| orientation | 180-269 | 8 | 0.72 | 0.96 |
| orientation | 270-359 | 5 | 0.87 | 0.97 |
| orientation | 90-179 | 7 | 0.81 | 0.96 |
| perspective | <12.5deg | 11 | 0.74 | 0.96 |
| perspective | >=12.5deg | 15 | 0.81 | 0.97 |
| readability | clean | 11 | 0.83 | 0.96 |
| readability | mixed | 7 | 0.83 | 0.96 |
| readability | poor | 8 | 0.69 | 0.97 |
| scale | <0.87 | 15 | 0.82 | 0.96 |
| scale | >=0.87 | 11 | 0.73 | 0.97 |

Pages improved: 26, worse: 0, unchanged: 0
