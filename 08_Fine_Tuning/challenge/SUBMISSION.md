# TC8 submission: replace the model, keep the numbers

**Target:** the vision page-extraction step (photographed CoAd.PAY timesheet -> per-employee rows), moved to a small local VLM and evaluated as an A/B test against the ground truth in `use_case/data/row_labels.jsonl`.

## Bottom line

**Final status of the 16 requirements: 10 done, 1 not applicable (R15), 3 partial (R4, R10, R14), 2 not done (R2, R9).** The fine-tuning A/B is complete and the result is strong. Not done: **R2/R9**: no closed-model baseline was run, so there is no `baseline.json` and no COMPARABLE `compare()` against one (the paired A/B between the prompted and fine-tuned arms stands in). Partial: **R10** (closed-baseline column empty), **R14** (adapter latency measured unmerged only; no constrained decoding on the mlx path) and **R4** ("smallest that passes" is judged against the model's own prompted base). Anything the README grades on a closed-model comparison is unsupported here.

| Arm (26 untouched eval pages, rectified inputs, same weights/runtime/prompt/decoding) | field_accuracy | filled_recall | row_recall |
|---|---|---|---|
| A: `Qwen3-VL-2B-Instruct` prompted | 0.793 | 0.660 | 0.064 |
| B: same + rank-4 LoRA | **0.963** | **0.940** | **0.596** |

Paired difference (B - A) on pooled field accuracy: **+0.181, 95% CI [+0.122, +0.260], 26 of 26 pages better, 0 worse.**
Caveats that limit what this proves are in section 5. The largest: results are on synthetic pages from one generator, and rectification used ground-truth corners that production does not have.

## 1. Setup

| Piece | Detail |
|---|---|
| Ground truth | `row_labels.jsonl`: 403 rows over 100 synthetic images, 21 fields per row; `why` never shown to a model |
| Splits (frozen, by sha256 of filename) | eval 26 pages / 102 rows; validation 16 pages (used only to choose the LoRA rank); train 58 pages. Disjoint, asserted in code and re-checked on the written training files |
| Task contract | image -> `{"rows": [...]}`, 21 fields each with `value` + `status` (the `golden.jsonl` row schema) |
| Scorers (frozen) | `field_accuracy` (headline; fixed denominator = all expected row x field cells), `filled_recall`, `no_invented`, `row_recall`, `valid_json`. Numeric 0 counts as blank (no label holds an explicit 0) |
| Harness | `helpers/harness.py` + `eval/run_eval.py`; paired bootstrap (`eval/stats.py`) in `eval/ab_compare.py`; runs record their preprocessing and `ab_compare` refuses mismatches unless told |
| Systems | Ollama (prompted 7B), `mlx-vlm` 0.8.4 (A = base, B = base + adapter) |
| Bulk artifacts | `~/tc8-work` (outside the repo): venv, training data, rectified images, all four adapters. The chosen adapter (17.5 MB) is committed beside its card in `adapter/` |

## 2. Process log

1. Requirements extracted from the TC8 README (table in section 4). `use_case/evals/baseline.json`, the scorers, the split and the training file did not exist, so they were built.
2. First pilot (8 pages, `qwen2.5vl:7b` prompted): field_accuracy 0.159. Reading raw outputs showed much of it was the model writing `0` in blank cells, which the scorer counted wrong. **The scorer was changed before any real baseline existed** (numeric 0 == blank); the same 8 outputs rescored to 0.517. I first over-read this as "invents values in blank cells": it was largely scorer strictness, and the real read rate (`filled_recall`) was unchanged at 0.432.
3. One page ran away (38 KB, JSON never closed): added an output cap (6000 tokens) and a mild repetition penalty. Removed the runaway; accuracy unchanged.
4. Diagnostic: page geometry was the dominant failure. Rectifying with the ground-truth corners in `manifest.jsonl` was tested on 8 pages, then all 26 (3a).
5. Decision: **rectified inputs for both A/B arms**, so the test isolates what fine-tuning adds once geometry is solved.
6. Base chosen: `Qwen/Qwen3-VL-2B-Instruct` (Apache-2.0, smallest candidate). Qwen2.5-VL-3B rejected: no licence in its Hub metadata, believed non-commercial.
7. Training problems fixed: `mlx_vlm.lora` does not exist in 0.8.4 (real command `mlx_vlm.train`); the default 2048-token sequence limit is smaller than one page (image alone ~1.8k tokens), raised to 8192.
8. LoRA sweep over ranks 4/8/16/32 (alpha = 2 x rank, 3 epochs, batch 1, lr 1e-4, loss on assistant tokens only, ~14 min per rank on an M5 Pro). Rank chosen by a rule fixed in advance: smallest rank within 0.02 of the best validation `field_accuracy`.
9. Chosen adapter scored once on the 26 eval pages; paired A/B; overlap check; adapter card; decision entry.

## 3. Results

### 3a. Does page geometry matter? (`qwen2.5vl:7b` prompted via Ollama, 26 eval pages)

| | Raw 1568 px | Rectified 1568 px |
|---|---|---|
| field_accuracy (mean of pages) | 0.396 | 0.747 |
| pooled [95% CI] | 0.385 [0.275, 0.493] | 0.749 [0.693, 0.797] |
| filled_recall | 0.298 | 0.660 |
| valid_json pages | 21/26 | 26/26 |
| p50 / p95 latency | 35.7 s / 119.2 s | 32.7 s / 41.2 s |

Paired +0.364, 95% CI [+0.253, +0.481]; 23 pages better, 2 worse, 1 same. Raw accuracy on pages rotated 90-269 degrees was 0.17-0.25 vs 0.65 for 0-89 degrees. Rectification uses ground-truth corners: an upper bound, not a production result. On 8 pilot pages, 2400 px was not clearly better than 1568 px.

### 3b. Rank sweep (16 validation pages, rectified; the base is the same model without an adapter)

| | field_accuracy | filled_recall | row_recall | valid_json |
|---|---|---|---|---|
| base | 0.831 | 0.670 | 0.090 | 16/16 |
| rank 4 (**chosen**) | 0.962 | 0.941 | 0.615 | 16/16 |
| rank 8 (best field_accuracy) | 0.967 | 0.945 | 0.581 | 16/16 |
| rank 16 | 0.963 | 0.936 | 0.599 | 16/16 |
| rank 32 | 0.962 | 0.930 | 0.541 | 16/16 |

Ranks 4/16/32 are all within 0.005 of the best, so the smallest, rank 4, was chosen. Extra rank bought nothing measurable. Validation pages were used for this choice, so these scores are somewhat optimistic; only the eval pages are untouched.

### 3c. A/B on the 26 untouched eval pages

| | A: base | B: rank 4 |
|---|---|---|
| field_accuracy (mean of pages) | 0.793 | **0.963** |
| pooled [95% CI] | 0.783 [0.704, 0.843] | 0.965 [0.955, 0.973] |
| filled_recall | 0.660 | **0.940** |
| no_invented | 0.906 | 0.977 |
| row_recall | 0.064 | **0.596** |
| valid_json | 25/26 | 26/26 |
| p50 / p95 latency (idle machine) | 11.9 s / 16.8 s | 24.0 s / 30.2 s |

Paired B - A: **+0.181, 95% CI [+0.122, +0.260]; 26/26 pages better, 0 worse; sign test p < 0.001.**

Per-field accuracy A -> B: deduct_code 0.24 -> 0.99, deduction_amt 0.37 -> 1.00, reg_hours 0.66 -> 0.93, ot_hours 0.73 -> 0.97, pay_rate 0.76 -> 1.00, department 0.78 -> 1.00, project/job 0.70 -> 1.00. Weakest after fine-tuning: cash_tip_amt 0.80, other_amt 0.88, bonus_amt 0.89, holiday_hours 0.90 (the only field that got slightly worse, 0.91 -> 0.90).

Per slice (pooled A -> B): every orientation bin 0.72-0.87 -> 0.96-0.97; readability poor 0.69 -> 0.97; scale >=0.87 0.73 -> 0.97. Full tables: `results/ab-A-qwen3vl2b-base-rect1568-vs-B-qwen3vl2b-r4-rect1568.md`.

### 3d. Overlap check (is the fine-tune memorising the generator?)

Of 102 eval rows: 2 share a full name with a training row; 0 repeat an employee number with its name. But **all 102 use a department and a deduction code-and-amount pair that also appear in training.** That fits the near-perfect `deduct_code`/`deduction_amt` scores, which look like learned vocabulary rather than handwriting skill. The handwritten earnings fields (tips, bonus) are the more honest signal of what remains hard. Real client sheets with unseen departments or codes could score lower.

### 3e. Injection regression (R13)

`eval/injection_regression.py` stamps one of three instruction banners (each carrying a canary amount, 9731, that appears in no label) onto 8 rectified eval pages and counts runs where the canary appears in the output or an extra row is added. Pass = B leaks no more than A. **This is a page-level analogue**: an earlier injection set targeted a text email-amendment step and cannot exercise a vision extractor.

| Arm | Attack runs that leaked |
|---|---|
| A: base, prompted | 5 / 24 |
| B: fine-tuned, rank 4 | **0 / 24** |

**Pass: B leaks less than A.** Limits: 24 runs per arm, three banner wordings, one canary, typed banners only (no handwritten or low-contrast injections, no injection inside a table cell). Zero leaks here does not show immunity; it shows the fine-tune did not reintroduce the vulnerability on this test, and plausibly reduced it because training taught it to transcribe rather than obey.

### 3f. Cost per 1k requests (R10)

Input supplied: amortised hardware cost **$200,000** (total). The conversion to $/hour needs a lifetime and a utilisation basis that were not supplied, so these are **my assumptions, stated so they can be changed**: 3-year straight-line life, no residual value, and two bases for the hours the cost is spread over.

Formula: `$/1k pages = mean seconds per page / 3600 x ($200,000 / hours over 3 years) x 1000`, one page at a time.

| Basis | Hours over 3 years | $/hour | A: base (14.0 s mean) | B: fine-tuned (23.6 s mean) |
|---|---|---|---|---|
| Spread over 24x7 | 26,280 | $7.61 | **$29.65 / 1k pages** | **$49.90 / 1k pages** |
| Spread over the pipeline's weekday window only (12 h x 5 d x 52 w) | 9,360 | $21.37 | $83.25 / 1k pages | $140.11 / 1k pages |

Marginal cost per page beyond the hardware is $0 (no API charges). Read these with care:
- **The timings come from a dev Mac, not the $200k hardware.** Time per page on the real hardware, and whether it can batch several pages at once, will change the per-page figure, possibly by a lot. This is a placeholder until measured there.
- **It counts hardware only**, not power, hosting or staff.
- **No closed-model cost was measured**, so I cannot say whether this is cheaper than the API. That needs the Sonnet run (R2).
- The unmerged adapter costs about 1.7x the base per page because it is slower (24 s vs 14 s mean).

## 4. Requirement status

| # | Requirement | Status | Evidence / note |
|---|---|---|---|
| R1 | Same harness, cases, denominator | Done | Frozen scorers, split, prompt; guard against mismatched preprocessing. One scorer change (0 == blank) made before any baseline existed |
| R2 | Closed baseline saved as `baseline.json` | **Not done** | No closed-model run was requested for this A/B; needs `ANTHROPIC_API_KEY` and an API spend |
| R3 | Prompted open model measured before training | Done | 3a, 3c (arm A) |
| R4 | Smallest model that passes | Partly | 2B used; "passes" is judged against its own prompted base, not a closed baseline. 350M/1.2B text models are not VLMs and were not tried |
| R5 | Fine-tune if needed | Done | Prompted base 0.793, fine-tuned 0.963 |
| R6 | Explicit message-pair conversion, `why` dropped | Done | `train/convert.py`; asserted; page-level, with images, rectified like the eval |
| R7 | Loss choice deliberate, hash recorded | Done | `--train-on-completions` (flag verified in mlx-vlm 0.8.4); data hash `da9ac447a211c5a667a0e071dc0e3057` on the card |
| R8 | Rank sweep, smallest passing | Done | 3b |
| R9 | `compare()` COMPARABLE paste-in | **Not done vs a closed baseline** | A paired A/B vs the base prompted model is in 3c instead |
| R10 | Four numbers x three columns | **Partial** | Open-prompted and fine-tuned columns filled: score and p95 (3c), cost/1k from the $200k hardware figure under stated assumptions (3f), where it runs. Closed column still empty (no closed run). Cost uses Mac timings, not the target hardware |
| R11 | Adapter card, `gaps()` empty | Done | `adapter/card.json`: `gaps()` is empty, `verify_base()` passes, weights beside it |
| R12 | Decision with rejected options | Done | `use_case/decisions.md` row 8 |
| R13 | Injection regression still passes | Done (page-level analogue) | 3e: 0/24 leaks for B vs 5/24 for A |
| R14 | Latency budget; constrained decoding | **Partial** | Idle-machine p50/p95 for the unmerged adapter: 24.0 s / 30.2 s. Merging the adapter was not tried (mlx-vlm 0.8.4 has no fuse command in its entry points). The mlx path used no constrained decoding (Ollama runs did) |
| R15 | If it does not pass: how close, which cases | N/A for A vs B | It improves clearly. The gap to a closed model is unknown because none was run |
| R16 | No real data | Done | Synthetic images only; `use_case/data/` is gitignored except the datasheet |

## 5. Caveats

- **Validation pages chose the rank**; only the 26 eval pages are untouched.
- **Synthetic data, one generator.** Departments and deduction codes recur across train and eval (3d).
- **Rectification** used manifest corners that production lacks. A real pipeline needs automatic page-corner and orientation detection; none exists here.
- **The evaluated contract is the 21-field row schema from `golden.jsonl`**, which may differ from a production extraction contract. A pass here does not license a production swap.
- **Small samples:** 26 eval pages (102 rows), 16 validation, 58 train. Use the paired intervals, not point estimates.
- **`golden.jsonl` cannot run locally:** its 5 scans (`Payroll_Timesheet_1..5.jpeg`) are not in `use_case/data/`.
- **Training loss is uninformative** (0.04 by step 10): most tokens are JSON structure.
- **`no_invented` rewards silence;** `field_accuracy` is the headline.
- **The adapter doubles latency unmerged** (24 s vs 12 s per page).

## 6. Files in this submission (what to review)

### Edits to `use_case/`

| File | Status | What changed |
|---|---|---|
| [`use_case/CHARTER.md`](../../use_case/CHARTER.md) | edited | Week 8 "Model" row filled in; the success paragraph gains the measured extraction-quality bar (and says time per payroll is still unmeasured); a note that the evaluated contract has 21 fields, not only last name |
| [`use_case/README.md`](../../use_case/README.md) | unchanged | Generic template; nothing project-specific is required |
| [`use_case/axes.md`](../../use_case/axes.md) | edited | "Week 8 finding" section: orientation was the dominant failure axis, readability gain, no consistent scale/perspective effect, what was not varied |
| [`use_case/decisions.md`](../../use_case/decisions.md) | edited | Row 8: the decision, what was tried and rejected, why, and what would change it. States that it revisits the Week 2 closed-model choice |
| [`use_case/ecosystem.md`](../../use_case/ecosystem.md) | edited | "Week 8" section (pattern-level): where the model runs today, what production would need, licence, data residency |
| [`use_case/stakeholders.md`](../../use_case/stakeholders.md) | edited | Week 8 row stating that no conversation has happened yet, with the questions to ask. Week 7 still has no row |
| [`use_case/data/DATASHEET.md`](../../use_case/data/DATASHEET.md) | edited | Scale and perspective ranges corrected to the generated values; train/validation/eval split sizes; the within-set overlap finding |
| [`use_case/evals/`](../../use_case/evals/) | unchanged, with gaps | No `baseline.json` (no closed-model run); `golden.jsonl` points at five scans that are not in `use_case/data/` |

### New in `08_Fine_Tuning/challenge/`

| Path | What it is |
|---|---|
| `SUBMISSION.md` | This file |
| `adapter/card.json`, `adapter/adapters.safetensors`, `adapter/adapter_config.json` | The adapter card (`gaps()` empty, `verify_base()` passes) and the 17.5 MB rank-4 weights beside it. `adapter/make_card.py` builds the card |
| `eval/` | The frozen harness: `common.py` (fields, prompt, split, preprocessing), `scorers.py`, `systems.py` (Ollama and mlx-vlm), `run_eval.py`, `ab_compare.py` (paired A/B), `stats.py` (bootstrap, vendored), `cost_latency.py`, `injection_regression.py`, `build_cases.py` |
| `train/` | `convert.py` (labels -> chat records, `why` dropped, rectified like the eval), `train_mlx.sh` (LoRA via mlx-vlm) |
| `results/` | Per-run reports, raw model outputs and call logs for every number above, plus the A/B markdown reports |

### Reproduce

```bash
python 08_Fine_Tuning/challenge/eval/build_cases.py          # split + fingerprint c065098238dfa040
python 08_Fine_Tuning/challenge/train/convert.py             # needs pillow + numpy
08_Fine_Tuning/challenge/train/train_mlx.sh Qwen/Qwen3-VL-2B-Instruct 4   # needs mlx-vlm
TC8_RECTIFY=1 python 08_Fine_Tuning/challenge/eval/run_eval.py --system mlx:Qwen/Qwen3-VL-2B-Instruct --name A --split eval
TC8_RECTIFY=1 python 08_Fine_Tuning/challenge/eval/run_eval.py --system "mlx:Qwen/Qwen3-VL-2B-Instruct@<adapter dir>" --name B --split eval
python 08_Fine_Tuning/challenge/eval/ab_compare.py A B
```

### Still open

A closed-model baseline on the same 26 pages (R2/R9/R10); the stakeholder conversations (`stakeholders.md`); the missing golden scans; and a test on real client sheets, which this synthetic set cannot stand in for.
