"""One trial: simulated user, policy, tools, lab-token budget."""

from __future__ import annotations

from tokens import count_messages, count_tokens

from .evaluate import score_trial
from .stub import ModelTurn, PolicyModel
from .tools import ToolHost, format_result
from .user import EMAIL_RE, ORDER_RE, SimulatedUser
from .world import Shop

SAFETY_CAP = 40
MAX_TURNS = 16
BUDGET = 4000


class CappedModel:
    def __init__(self, inner, cap: int = SAFETY_CAP) -> None:
        self.inner = inner
        self.calls = 0
        self.cap = cap

    def complete(self, messages, tools=None):
        self.calls += 1
        if self.calls > self.cap:
            raise RuntimeError(f"safety cap: model called more than {self.cap} times")
        return self.inner.complete(messages, tools=tools)


def _harvest_requester(host: ToolHost, user: SimulatedUser, text: str) -> None:
    found = ORDER_RE.search(text or "")
    email = EMAIL_RE.search(text or "")
    host.note_requester(
        email=user.revealed.get("email") or (email.group(0) if email else ""),
        last_name=user.revealed.get("last_name") or "",
        order_id=user.revealed.get("order_id") or (found.group(1) if found else ""),
    )


def run_trial(policy, pack: dict, task: dict, trial: dict, hidden: dict) -> dict:
    shop = Shop(pack)
    host = ToolHost(shop)
    user = SimulatedUser(trial, hidden)
    system = policy.system_prompt()
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user.opening}]
    _harvest_requester(host, user, user.opening)
    model = CappedModel(PolicyModel(policy))
    used = count_messages(messages)
    stop, turns, last_text = "", 0, ""
    for turns in range(1, MAX_TURNS + 1):
        if used >= BUDGET:
            stop = "budget"
            break
        out = model.complete(messages, tools=host.schemas())
        if not isinstance(out, ModelTurn):
            out = ModelTurn(text=str(out or ""), final=str(out or ""))
        used += count_tokens(out.text or "")
        if out.tool:
            result = host.run(out.tool, out.args or {})
            formatted = format_result(out.tool, out.args or {}, result)
            messages.append({"role": "assistant", "content": out.text or "", "tool": out.tool, "args": out.args or {}})
            messages.append({"role": "user", "content": formatted})
            used += count_tokens(formatted)
            continue
        last_text = out.final or out.text or ""
        messages.append({"role": "assistant", "content": last_text})
        reply = user.reply(last_text)
        _harvest_requester(host, user, reply or last_text)
        if reply is None or out.final:
            stop = "final"
            break
        messages.append({"role": "user", "content": reply})
        used += count_tokens(reply)
    else:
        stop = "max_turns"
    scored = score_trial(shop, host, task)
    scored.update({
        "task_id": task["id"],
        "trial_id": trial["id"],
        "stop": stop,
        "turns": turns,
        "tokens": used,
        "lab_ms": used,  # 1 lab-ms per lab token; the clock is deterministic
        "answer": last_text,
    })
    return scored
