#!/usr/bin/env bash
# LoRA fine-tune a small VLM on Apple silicon with mlx-vlm 0.8.4 (verified flags via `python -m mlx_vlm.train --help`).
# Usage: train/train_mlx.sh <hf-base-model> <rank> [epochs]
#   e.g. train/train_mlx.sh Qwen/Qwen3-VL-2B-Instruct 8
# Prereq: `python3 train/convert.py` (writes $TC8_WORK/data/{train,valid}.jsonl, rectified like the eval).
# Runs with the venv at $TC8_WORK/venv. Weights and adapters stay outside the repo.
set -euo pipefail
BASE="${1:?hf base model}"; RANK="${2:?lora rank}"; EPOCHS="${3:-3}"
WORK="${TC8_WORK:-$HOME/tc8-work}"
OUT="$WORK/adapters/$(basename "$BASE")-r${RANK}"
mkdir -p "$OUT"
# alpha = 2 x rank keeps the effective scale constant across the sweep.
# --train-on-completions: loss on the assistant answer only (prompt tokens masked).
"$WORK/venv/bin/python" -m mlx_vlm.train \
  --model "$BASE" --data "$WORK/data" --train-split train --validation-split valid \
  --train-type lora --lora-rank "$RANK" --lora-alpha "$((RANK * 2))" \
  --epochs "$EPOCHS" --batch-size 1 --learning-rate 1e-4 \
  --train-on-completions --grad-checkpoint --max-seq-length 8192 \
  --max-memory-gb 48 \
  --output-path "$OUT" --progress-file "$OUT/progress.jsonl"
echo "adapter -> $OUT"
