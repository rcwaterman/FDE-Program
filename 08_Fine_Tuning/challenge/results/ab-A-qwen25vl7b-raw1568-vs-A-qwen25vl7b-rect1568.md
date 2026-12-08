# A/B: A-qwen25vl7b-raw1568 (A) vs A-qwen25vl7b-rect1568 (B) on 26 pages (eval split)

> PREPROCESSING DIFFERS ON PURPOSE: A max_side=1568,rectify=0, B max_side=1568,rectify=1. Same model; this measures preprocessing, not a model change.

| | A | B |
|---|---|---|
| pooled field accuracy | 0.385 [0.275, 0.493] | 0.749 [0.693, 0.797] |
| valid JSON pages | 21/26 | 26/26 |

Paired difference (B - A): {'cases': 26, 'accuracy_change': 0.3637, 'ci95': [0.2526, 0.4808], 'cases_better': 23, 'cases_worse': 2, 'cases_same': 1, 'sign_test_p': 0.0}
**Verdict: B BETTER** (tolerance 0.02)

## Per field (accuracy A -> B)

| field | A | B | change |
|---|---|---|---|
| emp_num | 0.50 | 0.98 | +0.48 |
| emp_first_name | 0.50 | 1.00 | +0.50 |
| emp_last_name | 0.56 | 1.00 | +0.44 |
| pay_rate | 0.25 | 0.57 | +0.32 |
| reg_hours | 0.06 | 0.35 | +0.29 |
| ot_hours | 0.21 | 0.49 | +0.28 |
| vac_hours | 0.48 | 0.86 | +0.38 |
| sick_hours | 0.54 | 0.93 | +0.39 |
| holiday_hours | 0.57 | 0.90 | +0.33 |
| pto_hours | 0.61 | 0.92 | +0.31 |
| other_hours | 0.55 | 0.84 | +0.29 |
| cash_tip_amt | 0.23 | 0.67 | +0.44 |
| credit_tip_amt | 0.65 | 0.94 | +0.29 |
| bonus_amt | 0.45 | 0.82 | +0.37 |
| comm_amt | 0.64 | 0.92 | +0.28 |
| other_amt | 0.59 | 0.86 | +0.27 |
| department | 0.23 | 0.57 | +0.34 |
| deduct_code | 0.01 | 0.10 | +0.09 |
| deduction_amt | 0.11 | 0.40 | +0.29 |
| project | 0.14 | 0.77 | +0.64 |
| job | 0.25 | 0.81 | +0.57 |

## Per slice of the synthetic variation axes (pooled accuracy A -> B, n pages)

| axis | value | pages | A | B |
|---|---|---|---|---|
| orientation | 0-89 | 6 | 0.65 | 0.81 |
| orientation | 180-269 | 8 | 0.25 | 0.75 |
| orientation | 270-359 | 5 | 0.61 | 0.69 |
| orientation | 90-179 | 7 | 0.17 | 0.73 |
| perspective | <12.5deg | 11 | 0.33 | 0.68 |
| perspective | >=12.5deg | 15 | 0.42 | 0.80 |
| readability | clean | 11 | 0.36 | 0.74 |
| readability | mixed | 7 | 0.40 | 0.72 |
| readability | poor | 8 | 0.40 | 0.79 |
| scale | <0.87 | 15 | 0.36 | 0.74 |
| scale | >=0.87 | 11 | 0.42 | 0.76 |

Pages improved: 23, worse: 2, unchanged: 1
Worse pages: Payroll_Timesheet_syn3_020.jpeg, Payroll_Timesheet_syn3_025.jpeg
