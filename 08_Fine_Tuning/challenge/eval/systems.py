"""The three systems under test, all behind the harness signature system(image_path) -> JSON text.

Every call appends latency + token usage to CALLS, which run_eval.py dumps beside the report
so cost/1k and p95 are computed from measurements, not guesses.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

from common import PAGE_SCHEMA, ROOT, TASK_PROMPT, image_b64

CALLS: list[dict] = []


def _rec(model: str, started: float, tin: int, tout: int):
    CALLS.append({"model": model, "seconds": time.perf_counter() - started,
                  "input_tokens": tin, "output_tokens": tout})


def anthropic_system(model: str = "claude-sonnet-5-5", max_tokens: int = 8000):
    """Closed baseline. Synthetic images only (PII gate does not apply). Needs ANTHROPIC_API_KEY."""
    import anthropic
    client = anthropic.Anthropic(max_retries=4)

    def system(path: str) -> str:
        media, data = image_b64(ROOT / path)
        t = time.perf_counter()
        r = client.messages.create(
            model=model, max_tokens=max_tokens,  # no temperature: claude-sonnet-5-5 manages sampling itself
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}},
                {"type": "text", "text": TASK_PROMPT}]}])
        _rec(model, t, r.usage.input_tokens, r.usage.output_tokens)
        return "".join(b.text for b in r.content if b.type == "text")
    return system


NUM_PREDICT = int(os.environ.get("TC8_NUM_PREDICT", 6000))      # hard cap: a 5-row page needs ~2.5k tokens
REPEAT_PENALTY = float(os.environ.get("TC8_REPEAT_PENALTY", 1.05))  # mild; JSON repeats digits legitimately


def ollama_system(model: str, host: str | None = None, constrained: bool = True):
    """Open model served by Ollama (prompted, or the fine-tuned GGUF registered under another name)."""
    host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    if not host.startswith("http"):
        host = "http://" + host

    def system(path: str) -> str:
        _, data = image_b64(ROOT / path)
        body = {"model": model, "stream": False, "options": {"temperature": 0, "num_ctx": 16384, "num_predict": NUM_PREDICT,
                              "repeat_penalty": REPEAT_PENALTY},
                "messages": [{"role": "user", "content": TASK_PROMPT, "images": [data]}]}
        if constrained:
            body["format"] = PAGE_SCHEMA
        req = urllib.request.Request(f"{host}/api/chat", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        t = time.perf_counter()
        with urllib.request.urlopen(req, timeout=900) as resp:
            out = json.load(resp)
        _rec(model, t, out.get("prompt_eval_count", 0), out.get("eval_count", 0))
        return out["message"]["content"]
    return system


def mlx_system(model: str, adapter: str | None = None, max_tokens: int = 4096):
    """Local mlx-vlm inference. A = base weights, B = same base + LoRA adapter, so the two arms
    differ ONLY in the adapter (same weights, runtime, resize, prompt, greedy decoding).
    UNVERIFIED until mlx-vlm is installed: its API has shifted between releases, so both the
    generate() return shape and the chat-template helper are handled defensively."""
    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template
    from mlx_vlm.utils import load_config

    kwargs = {"adapter_path": adapter} if adapter else {}
    mdl, processor = load(model, **kwargs)
    config = load_config(model)
    from common import WORK
    tmp = WORK / "mlx_tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    def system(path: str) -> str:
        import base64
        media, data = image_b64(ROOT / path)
        img = tmp / "page.jpg"
        img.write_bytes(base64.b64decode(data))
        prompt = apply_chat_template(processor, config, TASK_PROMPT, num_images=1)
        t = time.perf_counter()
        out = generate(mdl, processor, prompt, image=[str(img)], max_tokens=max_tokens,
                       temperature=0.0, verbose=False)
        text = getattr(out, "text", out)
        _rec(model + ("+" + Path(adapter).name if adapter else ""), t,
             getattr(out, "prompt_tokens", 0), getattr(out, "generation_tokens", 0))
        return text
    return system


def oracle_system(cases: list[dict]):
    """Test double: returns the expected answer. Proves the scorers can reach 1.0."""
    table = {c["input"]: c["output"] for c in cases}
    return lambda path: table[path]


def empty_system():
    return lambda path: ""


def build(spec: str, cases: list[dict]):
    kind, _, arg = spec.partition(":")
    if kind == "anthropic":
        return anthropic_system(arg or "claude-sonnet-5-5")
    if kind == "ollama":
        return ollama_system(arg)
    if kind == "mlx":  # mlx:<hf-model>[@<adapter-dir>]
        model, _, adapter = arg.partition("@")
        return mlx_system(model, adapter or None)
    if kind == "oracle":
        return oracle_system(cases)
    if kind == "empty":
        return empty_system()
    raise SystemExit(f"unknown system {spec!r}: use anthropic:<model>, ollama:<model>, mlx:<model>[@adapter], oracle, empty")
