"""Convert row_labels.jsonl (Week 2 shape: input/output/why per ROW) into mlx-vlm training data,
TRAIN SPLIT ONLY, rectified exactly like the eval inputs.

Differences from the README's text-only example, and why:
  * one record per PAGE, not per row: inference reads a page and returns every row, so training
    must show the same task.
  * the user turn is paired with an `images` list because this is a vision task.
  * `why` is dropped: it is the generator's note to us; the model must never say it.
  * images go through common.image_b64 with TC8_RECTIFY=1, i.e. the SAME preprocessing the eval
    uses for both A/B arms (rectify with manifest corners, then resize). Train/eval preprocessing
    must match or the A/B measures a distribution shift.
  * the assistant target lists fields in FIELDS order (the order the prompt asks for).
Outputs go to $TC8_WORK/data/{train,valid}.jsonl (a folder, which is what mlx_vlm.train --data wants).
Validation = ~10 pages held out of the 74 training pages, used only to pick the LoRA rank. The 26
eval pages never appear in either file.
"""
from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path

os.environ["TC8_RECTIFY"] = "1"  # must be set before common is imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import FIELDS, TASK_PROMPT, WORK, image_b64, is_eval_image, is_val_image, page_rows, preprocess_tag  # noqa: E402
from helpers.adapter import fingerprint_file  # noqa: E402

OUT = WORK / "data"
IMG = WORK / "images-rect"


def ordered(row: dict) -> dict:
    return {f: {"value": row[f]["value"], "status": row[f]["status"]} for f in FIELDS}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    files = {"train": (OUT / "train.jsonl").open("w"), "valid": (OUT / "valid.jsonl").open("w")}
    counts = {"train": 0, "valid": 0}
    for name, rows in page_rows().items():
        if is_eval_image(name):
            continue  # eval pages never enter training or validation
        _, data = image_b64(Path(__file__).resolve().parents[3] / "use_case" / "data" / name)
        (IMG / name).write_bytes(base64.b64decode(data))
        rec = {"messages": [{"role": "user", "content": TASK_PROMPT},
                            {"role": "assistant", "content": json.dumps({"rows": [ordered(r) for r in rows]})}],
               "images": [str(IMG / name)]}
        assert "why" not in json.dumps(rec)
        split = "valid" if is_val_image(name) else "train"
        files[split].write(json.dumps(rec) + "\n")
        counts[split] += 1
    for f in files.values():
        f.close()
    print(f"preprocessing: {preprocess_tag()}; train {counts['train']} pages, valid {counts['valid']} pages")
    print(f"train.jsonl sha256 {fingerprint_file(OUT / 'train.jsonl')}")
    first = json.loads((OUT / "train.jsonl").read_text().splitlines()[0])
    print("sample assistant turn:", first["messages"][1]["content"][:260], "...")
    print("sample image:", first["images"])


if __name__ == "__main__":
    main()
