"""Write adapters/<name>/card.json with helpers.adapter.AdapterCard and fail if gaps() is not empty.

  python adapters/make_card.py --name payroll-extract-qwen25vl3b-r8 --base Qwen/Qwen2.5-VL-3B-Instruct \
      --base-config /path/to/base/config.json --licence apache-2.0 --rank 8 \
      --baseline 0.xx --candidate 0.xx
Use the base string that adapter_config.json actually records, not the one you typed.
"""
import argparse
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent   # 08_Fine_Tuning/challenge
sys.path.insert(0, str(root.parents[1]))
sys.path.insert(0, str(root / "eval"))
from common import WORK  # noqa: E402
from helpers.adapter import AdapterCard  # noqa: E402

ap = argparse.ArgumentParser()
for k in ("name", "base", "base-config", "licence", "rank", "baseline", "candidate"):
    ap.add_argument(f"--{k}", required=True)
ap.add_argument("--target-modules", default="q_proj,v_proj,k_proj,o_proj")
ap.add_argument("--revision", default="")
a = ap.parse_args()

card = AdapterCard(name=a.name, base_model=a.base, base_licence=a.licence, base_revision=a.revision, rank=int(a.rank),
                   alpha=int(a.rank) * 2, target_modules=a.target_modules.split(","),
                   notes="Loss on assistant tokens only (prompt masked). Page-level records, "
                         "train split only (58 synthetic pages); eval split held out by sha256 of filename.")
card.record_base(a.base_config)
card.record_data(WORK / "data" / "train.jsonl", rows=58, notes="58 train pages (16 valid pages held out for rank choice, 26 eval pages never used), converted from use_case/data/row_labels.jsonl; why dropped; images rectified with manifest corners then resized to 1568 px")
card.record_eval(baseline=float(a.baseline), candidate=float(a.candidate), harness="08_Fine_Tuning/challenge/eval (field_accuracy)")
gaps = card.gaps()
if gaps:
    raise SystemExit("card has gaps:\n- " + "\n- ".join(gaps))
print("saved", card.save(Path(__file__).resolve().parent / "card.json"))
