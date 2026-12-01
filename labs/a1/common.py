"""Shared plumbing for the six patterns (provided; not part of the 100-line budget).

llm()        one model call through labkit (any provider, or recorded), with stats
parallel()   run calls concurrently; latency counts the slowest branch
measure()    run one pattern on one question and return (answer, Stats)
get_order(), get_policy(), calculate(), parse_answer(): the task's tools and parser
"""

from __future__ import annotations

import ast
import json
import operator
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import complete, load_settings  # noqa: E402
from labkit.pricing import estimate_cost, load_prices  # noqa: E402
from policy_engine import days_since, load_orders  # noqa: E402

PRICE_AS = "gpt-6-luna"  # cost column = what these tokens would cost on this model
DEFAULT_FIXTURE_SET = "qwen2.5-3b"
POLICY = (LAB / "data" / "policy.md").read_text(encoding="utf-8")
ORDERS = load_orders()
ANSWER_FORMAT = 'End your reply with one line of JSON and nothing after it: {"eligible": true or false, "refund_usd": <number>}'


def load_cases(name: str = "cases") -> list[dict]:
    return [json.loads(x) for x in (LAB / "data" / f"{name}.jsonl").read_text().splitlines() if x.strip()]


# ------------------------------------------------------------------ tools

def find_order_id(text: str) -> str | None:
    m = re.search(r"O-\d{4}", text)
    return m.group(0) if m else None


def get_order(order_id: str) -> str:
    """The order record as JSON, with days since delivery computed by code (dates are a tool's job)."""
    o = ORDERS.get(str(order_id).strip())
    if o is None:
        return json.dumps({"error": f"no order {order_id}"})
    return json.dumps({"order_id": order_id, "days_since_delivery": days_since(o["delivered"]), **o})


def policy_sections() -> dict[str, str]:
    parts = re.split(r"^## (\w+)\n", POLICY, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def get_policy(section: str) -> str:
    s = policy_sections()
    return s.get(str(section).strip(), f"unknown section; choose one of: {', '.join(s)}")


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def calculate(expression: str) -> float:
    """Arithmetic only (+ - * / and parentheses). Never eval() model output."""
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ValueError("only numbers and + - * / ( ) are allowed")
    return round(float(ev(ast.parse(str(expression), mode="eval"))), 4)


def parse_json_tail(text: str, must_have: str | None = None):
    """The last complete JSON object or list in the text (optionally a dict containing a key), else None.

    "Last" = the one that ends latest; when a list contains objects, the outer list wins.
    """
    text = text or ""
    best = None  # (end, -start, obj)
    for m in re.finditer(r"[\[{]", text):
        try:
            obj, end = json.JSONDecoder().raw_decode(text, m.start())
        except ValueError:
            continue
        if must_have is not None and not (isinstance(obj, dict) and must_have in obj):
            continue
        cand = (end, -m.start(), obj)
        if best is None or cand[:2] > best[:2]:
            best = cand
    return best[2] if best else None


def parse_answer(text: str) -> dict | None:
    obj = parse_json_tail(text, "eligible")
    if not isinstance(obj, dict) or not isinstance(obj.get("eligible"), bool):
        return None
    try:
        return {"eligible": obj["eligible"], "refund_usd": round(float(obj.get("refund_usd") or 0), 2)}
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ model calls + stats

@dataclass
class Stats:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0  # critical path: sequential calls add up, parallel branches count the slowest
    cost_usd: float = 0.0  # at PRICE_AS rates
    real_cost_usd: float = 0.0  # what your provider charged (0 for local/recorded)

    def add(self, other: "Stats", parallel: bool = False) -> None:
        self.calls += other.calls
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.cost_usd += other.cost_usd
        self.real_cost_usd += other.real_cost_usd
        self.latency_ms = max(self.latency_ms, other.latency_ms) if parallel else self.latency_ms + other.latency_ms


_local = threading.local()
_settings = None
_backend = None  # tests swap in a fake: fn(messages, system, max_tokens, temperature, sample) -> Completion-like


def set_backend(fn) -> None:
    global _backend
    _backend = fn


def _stats() -> Stats:
    if not hasattr(_local, "stats"):
        _local.stats = Stats()
    return _local.stats


def settings():
    global _settings
    if _settings is None:
        _settings = load_settings(LAB)
        if _settings.provider == "recorded" and not _settings.fixture_set:
            _settings.fixture_set = DEFAULT_FIXTURE_SET
    return _settings


def llm(user: str | None = None, *, system: str | None = None, history: list[dict] | None = None,
        max_tokens: int = 300, temperature: float = 0.0, sample: int | None = None) -> str:
    """One model call. Pass `user` for a single turn, or `history` (a list of messages) for multi-turn."""
    messages = history if history is not None else [{"role": "user", "content": user}]
    if _backend is not None:
        c = _backend(messages, system, max_tokens, temperature, sample)
    else:
        c = complete(messages, system=system, max_tokens=max_tokens, temperature=temperature,
                     sample=sample, settings=settings(), lab_dir=LAB)
    st = _stats()
    st.calls += 1
    st.input_tokens += c.input_tokens
    st.output_tokens += c.output_tokens
    rec = getattr(c, "recorded_latency_ms", None)
    st.latency_ms += c.latency_ms if getattr(c, "mode", "live") == "live" else (rec or 0)
    shadow = estimate_cost(load_prices(LAB), PRICE_AS, c.input_tokens, c.output_tokens)
    st.cost_usd += shadow or 0.0
    st.real_cost_usd += c.cost_usd or 0.0
    return c.text


def parallel(fns: list) -> list:
    """Run zero-argument callables concurrently. Results keep their order."""
    parent = _stats()

    def run(fn):
        _local.stats = Stats()
        out = fn()
        return out, _local.stats

    with ThreadPoolExecutor(max_workers=max(1, len(fns))) as ex:
        results = list(ex.map(run, fns))
    branch = Stats()
    for _, st in results:
        branch.add(st, parallel=True)
    parent.add(branch)
    return [r for r, _ in results]


def measure(solve, question: str):
    """Run one pattern on one question with fresh stats. Errors count as a failed answer."""
    _local.stats = Stats()
    try:
        answer = solve(question)
    except Exception as e:  # noqa: BLE001 - a crash is a wrong answer, but we keep the stats
        answer = {"error": f"{type(e).__name__}: {e}"}
    return answer, _local.stats
