"""Print the case split, the fingerprint and the leakage facts. Safe to run any time."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import golden_status, load_cases, page_rows  # noqa: E402
from helpers import harness  # noqa: E402
from scorers import SCORERS  # noqa: E402

ev, tr = load_cases("eval"), load_cases("train")
ev_names = {c["input"] for c in ev}
assert not ev_names & {c["input"] for c in tr}, "train/eval overlap"
print(f"pages: {len(page_rows())}  eval: {len(ev)} pages / {sum(len(__import__('json').loads(c['output'])['rows']) for c in ev)} rows"
      f"  train: {len(tr)} pages")
print("eval fingerprint:", harness.fingerprint(ev, SCORERS))
print("golden.jsonl:", golden_status(), "(missing = scan file not present in use_case/data)")
