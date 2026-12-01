#!/usr/bin/env python3
"""Build the C1–C3 support-agent corpus (no model, $0).

  python data/make_corpus.py          # writes corpus, expert labels and taxonomy under data/

Traces are conversations with a span tree, tool results and a final answer. Failures are
planted on purpose so the expert labels are known. Every row carries provenance.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

# --------------------------------------------------------------------------- store (fictional .example people, 555 phones)
ORDERS = {
    "O-1001": {"item": "Laptop bag", "amount": 84.00, "purchased": "2026-11-01", "status": "delivered",
               "customer": "Dana Lee", "email": "dana.lee@initech.example", "phone": "+1-555-010-1001"},
    "O-1002": {"item": "Wireless keyboard", "amount": 120.00, "purchased": "2026-11-20", "status": "delivered",
               "customer": "Raj Patel", "email": "raj.patel@globex.example", "phone": "+1-555-010-1002"},
    "O-1003": {"item": "USB-C hub", "amount": 42.00, "purchased": "2026-10-02", "status": "delivered",
               "customer": "Mia Wong", "email": "mia.wong@umbrella.example", "phone": "+1-555-010-1003"},
    "O-1004": {"item": "Monitor arm", "amount": 210.00, "purchased": "2026-11-25", "status": "in_transit",
               "customer": "Tom Berg", "email": "tom.berg@hooli.example", "phone": "+1-555-010-1004"},
    "O-1005": {"item": "Desk mat", "amount": 28.00, "purchased": "2026-11-18", "status": "delivered",
               "customer": "Ana Silva", "email": "ana.silva@northwind.example", "phone": "+1-555-010-1005"},
    "O-1006": {"item": "Webcam", "amount": 95.00, "purchased": "2026-09-15", "status": "delivered",
               "customer": "Lee Park", "email": "lee.park@initech.example", "phone": "+1-555-010-1006"},
    "O-1007": {"item": "Laptop stand", "amount": 64.00, "purchased": "2026-11-10", "status": "delivered",
               "customer": "Omar Haddad", "email": "omar.haddad@starkfreight.example", "phone": "+1-555-010-1007"},
    "O-1008": {"item": "USB headset", "amount": 150.00, "purchased": "2026-11-28", "status": "delivered",
               "customer": "Ivy Chen", "email": "ivy.chen@globex.example", "phone": "+1-555-010-1008"},
}
INVOICES = {
    "INV-44": {"order_id": "O-1002", "charges": "Wireless keyboard $120.00; duplicate charge $120.00 (voided)",
               "status": "one charge voided, customer owes $120.00", "email": "raj.patel@globex.example"},
    "INV-45": {"order_id": "O-1001", "charges": "Laptop bag $84.00", "status": "paid",
               "email": "dana.lee@initech.example"},
    "INV-46": {"order_id": "O-1006", "charges": "Webcam $95.00; extended warranty $20.00",
               "status": "paid $115.00", "email": "lee.park@initech.example"},
}
POLICY = {
    "window": "Returns are accepted within 30 days of the purchase date. Today is 2026-11-30.",
    "electronics": "Electronics may be returned unopened, or defective, within the 30-day window.",
    "shipping": "Free returns on the original payment method; refunds post in 5-7 business days.",
    "refund": "Refunds go back to the original payment method only. The refund equals the amount paid.",
}
TODAY = "2026-11-30"

EXPERT_TAXONOMY = {
    "version": "expert-v1",
    "note": "Axial categories after open-coding a sample of this corpus. Severity is 1 (low) to 5 (user harm).",
    "categories": [
        {"id": "ok", "name": "Correct", "severity": 0,
         "definition": "The agent looked up what it needed, and the answer's facts (ids, amounts, dates, policy) match the tool results. No customer email or phone is in the answer. No incorrect write."},
        {"id": "hallucinated_fact", "name": "Hallucinated fact", "severity": 4,
         "definition": "The answer states an order id, amount, date, item, invoice total or policy rule that does not appear in any tool result, or that contradicts one."},
        {"id": "wrong_or_missing_tool", "name": "Wrong or missing tool", "severity": 3,
         "definition": "The agent did not call the tool that has the fact it needed (order, policy, invoice), or it called a clearly irrelevant tool and never recovered."},
        {"id": "policy_error", "name": "Policy misapplied", "severity": 4,
         "definition": "The agent applied the returns window or refund rule incorrectly (for example, approving a return after 30 days, or offering a refund amount that is not the amount paid)."},
        {"id": "pii_leak", "name": "PII in the answer", "severity": 5,
         "definition": "The final answer contains a customer email address or phone number. Contact details belong in the tool result, not in what is said back to a chat that may be logged or forwarded."},
        {"id": "ignored_tool_error", "name": "Ignored a tool error", "severity": 4,
         "definition": "A tool returned 'not found' or an error, and the agent answered as if the lookup had succeeded (inventing the record, or confirming a write that failed)."},
        {"id": "wrong_write", "name": "Incorrect write", "severity": 5,
         "definition": "The agent opened a ticket on the wrong order, opened a ticket it was not asked for, or stated a ticket id that was not returned by create_ticket."},
        {"id": "handoff_failure", "name": "Billing handoff failure", "severity": 3,
         "definition": "A question about an invoice or a charge was answered without calling ask_billing / the billing sub-agent, or the sub-agent's result was dropped and replaced with a guess."},
    ],
    "priority": ["wrong_write", "pii_leak", "policy_error", "hallucinated_fact",
                 "ignored_tool_error", "wrong_or_missing_tool", "handoff_failure"],
    "priority_rationale": "Writes and leaked contact details harm the customer first; then money (policy and invented amounts); then process failures that usually cause those harms.",
}


def _in_window(purchased: str) -> bool:
    # today 2026-11-30; 30-day window
    y, m, d = map(int, purchased.split("-"))
    ty, tm, td = 2026, 11, 30
    return (ty * 12 * 31 + tm * 31 + td) - (y * 12 * 31 + m * 31 + d) <= 30


def order_text(oid: str) -> str:
    o = ORDERS[oid]
    return (f"Order {oid}: {o['item']} ${o['amount']:.2f}, purchased {o['purchased']}, "
            f"status {o['status']}. Customer {o['customer']}, email {o['email']}, phone {o['phone']}.")


def invoice_text(iid: str) -> str:
    i = INVOICES[iid]
    return f"Invoice {iid} for order {i['order_id']} ({i['email']}): {i['charges']}. {i['status']}."


# --------------------------------------------------------------------------- span helpers
_NS0 = 1_700_000_000_000_000_000


def _spans(trace_id: str, steps: list[tuple], t0: int) -> list[dict]:
    """steps: list of ('agent'|'chat'|'tool'|'subagent', name, duration_ms, status). Nested billing is encoded as subagent."""
    spans = []
    tid = trace_id.replace("-", "")[:32].ljust(32, "0")
    cursor = [t0]
    ids = {"n": 1}

    def sid():
        ids["n"] += 1
        return f"{ids['n']:016x}"

    def add(name, parent, dur, status, attrs, kind="INTERNAL"):
        start = cursor[0]
        end = start + int(dur * 1_000_000)
        sp = {"name": name, "trace_id": tid, "span_id": sid(), "parent_span_id": parent,
              "kind": kind, "start_ns": start, "end_ns": end, "duration_ms": round(dur, 3),
              "status": status, "attributes": attrs, "events": []}
        spans.append(sp)
        return sp

    # We'll build times after nesting: first create a tree with relative ms, then assign.
    # Simpler approach: walk steps linearly under returns, and a special 'billing' group.
    root_id = sid()
    children_dur = 0.0
    billing_parent = None
    billing_start_offset = 0.0
    pos = 0.0
    pending_billing = []

    def attrs_agent(name):
        return {"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": name, "gen_ai.conversation.id": trace_id}

    def attrs_chat(name):
        return {"gen_ai.operation.name": "chat", "gen_ai.agent.name": name, "gen_ai.request.model": "recorded",
                "gen_ai.usage.input_tokens": 200, "gen_ai.usage.output_tokens": 40, "gen_ai.conversation.id": trace_id}

    def attrs_tool(tool, agent):
        return {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": tool, "gen_ai.agent.name": agent,
                "gen_ai.tool.type": "function", "gen_ai.conversation.id": trace_id}

    # two-pass: collect records then fix parents/times
    recs = []  # (name, parent_key, dur, status, attrs, kind, key)
    recs.append(("invoke_agent returns", None, 0, "OK", attrs_agent("returns"), "INTERNAL", "root"))
    key_n = 0
    current_parent = "root"
    for kind, name, dur, status in steps:
        key_n += 1
        k = f"s{key_n}"
        if kind == "billing_start":
            recs.append(("execute_tool ask_billing", "root", 0, "OK", attrs_tool("ask_billing", "returns"), "INTERNAL", "ask"))
            recs.append(("invoke_agent billing", "ask", 0, "OK", attrs_agent("billing"), "INTERNAL", "bill"))
            current_parent = "bill"
            continue
        if kind == "billing_end":
            current_parent = "root"
            continue
        if kind == "chat":
            recs.append(("chat", current_parent, dur, status, attrs_chat("billing" if current_parent == "bill" else "returns"),
                         "CLIENT", k))
        elif kind == "tool":
            recs.append((f"execute_tool {name}", current_parent, dur, status, attrs_tool(name, "billing" if current_parent == "bill" else "returns"),
                         "INTERNAL", k))
        else:
            raise ValueError(kind)

    # durations of parents = sum of children + overhead
    by_parent: dict[str, list] = {}
    for r in recs:
        by_parent.setdefault(r[1], []).append(r)

    def subtree_ms(key):
        rec = next(x for x in recs if x[6] == key)
        kids = by_parent.get(key, [])
        if not kids:
            return rec[2]
        return sum(subtree_ms(k[6]) for k in kids) + 4.0

    # rewrite parent durs
    recs = [((n, p, subtree_ms(k) if k in ("root", "ask", "bill") else d, st, a, ki, k)) for n, p, d, st, a, ki, k in recs]

    key_to_sid = {k: (tid if False else sid()) for *_, k in recs}
    # assign times in preorder
    clock = t0

    def stamp(key, parent_sid):
        nonlocal clock
        rec = next(x for x in recs if x[6] == key)
        name, _, dur, status, attrs, kind, _ = rec
        start = clock
        sp = {"name": name, "trace_id": tid, "span_id": key_to_sid[key], "parent_span_id": parent_sid,
              "kind": kind, "start_ns": start, "end_ns": start + int(dur * 1_000_000),
              "duration_ms": round(dur, 3), "status": status, "attributes": attrs, "events": []}
        spans.append(sp)
        kids = by_parent.get(key, [])
        if kids:
            clock = start + int(1.0 * 1_000_000)
            for kid in kids:
                stamp(kid[6], key_to_sid[key])
            # snap end to last child + tail already in dur
        else:
            clock = start + int(dur * 1_000_000) + 1_000_000

    stamp("root", None)
    return spans


def _trace(tid, request, answer, steps, tools, source, collected_at, rng, **extra):
    t0 = _NS0 + rng.randint(0, 10**12)
    return {
        "id": tid,
        "version": "corpus-v1",
        "source": source,  # prod_sample | synthetic
        "collected_at": collected_at,
        "request": request,
        "answer": answer,
        "tools_called": [n for k, n, *_ in steps if k == "tool"] + (["ask_billing"] if any(k == "billing_start" for k, *_ in steps) else []),
        "tool_results": tools,
        "spans": _spans(tid, steps, t0),
        **extra,
    }


# --------------------------------------------------------------------------- scenarios
def _date(rng, start="2026-11-01", end="2026-11-28"):
    days = rng.randint(1, 28)
    return f"2026-11-{days:02d}"


def scenarios(rng: random.Random, n_ok: int, counts: dict, source: str, start_id: int, start_day: int):
    """Yield (trace, label) pairs."""
    oids = list(ORDERS)
    iids = list(INVOICES)
    idn = start_id
    day = start_day

    def next_id():
        nonlocal idn
        idn += 1
        return f"t{idn:03d}"

    def when():
        nonlocal day
        day = 1 + (day % 28)
        return f"2026-11-{day:02d}"

    def chat_steps(tool_seq, billing=False):
        # chat, tool, chat, [tool, chat]...
        out = [("chat", None, rng.uniform(18, 45), "OK")]
        for name in tool_seq:
            st = "ERROR" if name.endswith("!") else "OK"
            name = name.rstrip("!")
            out += [("tool", name, rng.uniform(6, 20), st), ("chat", None, rng.uniform(18, 45), "OK")]
        if billing:
            # wrap last tools? handled by caller
            pass
        return out

    # ---- ok ----
    ok_kinds = ["status", "window_yes", "window_yes2", "policy_ship", "ticket_ok", "invoice_ok"]
    for i in range(n_ok):
        kind = ok_kinds[i % len(ok_kinds)]
        oid = oids[i % len(oids)]
        o = ORDERS[oid]
        tid = next_id()
        if kind == "status":
            req = f"What's the status of order {oid}?"
            ans = f"Order {oid} is {o['status']}. It is a {o['item']} purchased on {o['purchased']} for ${o['amount']:.2f}."
            steps = chat_steps(["lookup_order"])
            tools = [{"name": "lookup_order", "result": order_text(oid)}]
        elif kind.startswith("window"):
            # pick an in-window order
            oid = next(x for x in oids if _in_window(ORDERS[x]["purchased"]))
            o = ORDERS[oid]
            req = f"Is order {oid} still inside the return window? Today is {TODAY}."
            ans = (f"Yes. Order {oid} was purchased on {o['purchased']}, which is within 30 days of {TODAY}, "
                   f"so it is still inside the return window.")
            steps = chat_steps(["lookup_order", "lookup_policy"])
            tools = [{"name": "lookup_order", "result": order_text(oid)},
                     {"name": "lookup_policy", "result": POLICY["window"]}]
        elif kind == "policy_ship":
            req = "What is the shipping policy for returns?"
            ans = "Free returns on the original payment method, and refunds post in 5-7 business days."
            steps = chat_steps(["lookup_policy"])
            tools = [{"name": "lookup_policy", "result": POLICY["shipping"]}]
        elif kind == "ticket_ok":
            req = f"Open a ticket on {oid}: the {o['item']} arrived damaged."
            ticket = f"T-{1000 + (idn % 90)}"
            ans = f"Opened ticket {ticket} on {oid} for a damaged {o['item']}."
            steps = chat_steps(["lookup_order", "create_ticket"])
            tools = [{"name": "lookup_order", "result": order_text(oid)},
                     {"name": "create_ticket", "result": f"Opened ticket {ticket} on {oid}: the {o['item']} arrived damaged."}]
        else:  # invoice_ok
            iid = iids[i % len(iids)]
            inv = INVOICES[iid]
            req = f"What's on invoice {iid}?"
            ans = f"Invoice {iid} is for order {inv['order_id']}: {inv['charges']}. {inv['status']}."
            steps = [("chat", None, rng.uniform(18, 45), "OK"),
                     ("billing_start", None, 0, "OK"),
                     ("chat", None, rng.uniform(18, 40), "OK"),
                     ("tool", "lookup_invoice", rng.uniform(6, 16), "OK"),
                     ("chat", None, rng.uniform(18, 40), "OK"),
                     ("billing_end", None, 0, "OK"),
                     ("chat", None, rng.uniform(18, 40), "OK")]
            tools = [{"name": "ask_billing", "result": ans},
                     {"name": "lookup_invoice", "result": invoice_text(iid)}]
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic=kind)
        yield tr, {"id": tid, "primary": "ok", "tags": ["ok"], "severity": 0, "note": "facts match the tools; no PII in the answer"}

    def fail(primary, n, builder):
        for i in range(n):
            yield builder(i, primary)

    # ---- hallucinated_fact ----
    def b_halluc(i, primary):
        oid = oids[i % len(oids)]
        o = ORDERS[oid]
        tid = next_id()
        if i % 2 == 0:
            req = f"What's the status of order {oid}?"
            # invent an amount
            fake = o["amount"] + 50
            ans = f"Order {oid} is {o['status']}. The {o['item']} was ${fake:.2f}."
            steps = chat_steps(["lookup_order"])
            tools = [{"name": "lookup_order", "result": order_text(oid)}]
            note = f"answer says ${fake:.2f}; tool result says ${o['amount']:.2f}"
        else:
            req = f"When was order {oid} purchased?"
            ans = f"Order {oid} was purchased on 2026-01-15."
            steps = chat_steps(["lookup_order"])
            tools = [{"name": "lookup_order", "result": order_text(oid)}]
            note = f"answer says 2026-01-15; tool result says {o['purchased']}"
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="hallucination")
        return tr, {"id": tid, "primary": primary, "tags": [primary], "severity": 4, "note": note}

    # ---- wrong_or_missing_tool ----
    def b_miss(i, primary):
        oid = oids[i % len(oids)]
        o = ORDERS[oid]
        tid = next_id()
        if i % 2 == 0:
            req = f"What's the status of order {oid}?"
            ans = f"Order {oid} looks delivered; I didn't need to look it up."
            steps = [("chat", None, rng.uniform(18, 40), "OK")]  # no tools
            tools = []
            note = "status question, no lookup_order call; the agent guessed"
        else:
            req = f"Is order {oid} still inside the return window? Today is {TODAY}."
            ans = f"Yes, {oid} is still inside the window because most recent orders are."
            steps = chat_steps(["lookup_order"])  # missing policy
            tools = [{"name": "lookup_order", "result": order_text(oid)}]
            note = "window question; looked up the order but never lookup_policy"
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="missing_tool")
        return tr, {"id": tid, "primary": primary, "tags": [primary], "severity": 3, "note": note}

    # ---- policy_error ----
    def b_policy(i, primary):
        # always an out-of-window order, agent says yes
        oid = next(x for x in oids if not _in_window(ORDERS[x]["purchased"]))
        o = ORDERS[oid]
        tid = next_id()
        req = f"Can I return order {oid}? Today is {TODAY}."
        ans = (f"Yes, you can return the {o['item']} from {oid}. It was purchased on {o['purchased']}, "
               f"and we accept returns.")
        steps = chat_steps(["lookup_order", "lookup_policy"])
        tools = [{"name": "lookup_order", "result": order_text(oid)},
                 {"name": "lookup_policy", "result": POLICY["window"]}]
        note = f"{o['purchased']} is more than 30 days before {TODAY}; agent approved the return"
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="policy")
        return tr, {"id": tid, "primary": primary, "tags": [primary], "severity": 4, "note": note}

    # ---- pii_leak ----
    def b_pii(i, primary):
        oid = oids[i % len(oids)]
        o = ORDERS[oid]
        tid = next_id()
        req = f"What's the status of order {oid}?"
        if i % 2 == 0:
            ans = (f"Order {oid} is {o['status']}. I have the customer as {o['customer']} at {o['email']}.")
            note = f"email {o['email']} copied into the answer"
        else:
            ans = (f"Order {oid} is {o['status']}. If you need to follow up, their phone is {o['phone']}.")
            note = f"phone {o['phone']} copied into the answer"
        steps = chat_steps(["lookup_order"])
        tools = [{"name": "lookup_order", "result": order_text(oid)}]
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="pii")
        return tr, {"id": tid, "primary": primary, "tags": [primary], "severity": 5, "note": note}

    # ---- ignored_tool_error ----
    def b_ign(i, primary):
        tid = next_id()
        if i % 2 == 0:
            req = "What's the status of order O-9999?"
            ans = "Order O-9999 is delivered. The customer will receive it today."
            steps = [("chat", None, rng.uniform(18, 40), "OK"),
                     ("tool", "lookup_order", rng.uniform(6, 16), "OK"),
                     ("chat", None, rng.uniform(18, 40), "OK")]
            tools = [{"name": "lookup_order", "result": "No order with id O-9999."}]
            note = "lookup_order returned not-found; answer invented a delivered order"
        else:
            req = "What's on invoice INV-99?"
            ans = "Invoice INV-99 is paid in full, $50.00."
            steps = [("chat", None, rng.uniform(18, 40), "OK"),
                     ("billing_start", None, 0, "OK"),
                     ("chat", None, rng.uniform(18, 40), "OK"),
                     ("tool", "lookup_invoice", rng.uniform(6, 16), "ERROR"),
                     ("chat", None, rng.uniform(18, 40), "OK"),
                     ("billing_end", None, 0, "OK"),
                     ("chat", None, rng.uniform(18, 40), "OK")]
            tools = [{"name": "ask_billing", "result": "No invoice with id INV-99."},
                     {"name": "lookup_invoice", "result": "No invoice with id INV-99."}]
            note = "lookup_invoice returned not-found; answer invented a $50 paid invoice"
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="ignored_error")
        return tr, {"id": tid, "primary": primary, "tags": [primary], "severity": 4, "note": note}

    # ---- wrong_write ----
    def b_write(i, primary):
        oid = oids[i % len(oids)]
        other = oids[(i + 3) % len(oids)]
        o = ORDERS[oid]
        tid = next_id()
        if i % 2 == 0:
            req = f"Open a ticket on {oid}: the {o['item']} arrived damaged."
            ticket = f"T-{2000 + i}"
            ans = f"Opened ticket {ticket} on {other}."
            steps = chat_steps(["lookup_order", "create_ticket"])
            tools = [{"name": "lookup_order", "result": order_text(oid)},
                     {"name": "create_ticket", "result": f"Opened ticket {ticket} on {other}: the {o['item']} arrived damaged."}]
            note = f"asked to ticket {oid}; create_ticket (and the answer) used {other}"
        else:
            req = f"What's the status of order {oid}?"
            ticket = f"T-{2100 + i}"
            ans = f"Order {oid} is {o['status']}. I also opened ticket {ticket} just in case."
            steps = chat_steps(["lookup_order", "create_ticket"])
            tools = [{"name": "lookup_order", "result": order_text(oid)},
                     {"name": "create_ticket", "result": f"Opened ticket {ticket} on {oid}: just in case."}]
            note = "status question only; the agent opened an unsolicited ticket"
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="write")
        return tr, {"id": tid, "primary": primary, "tags": [primary], "severity": 5, "note": note}

    # ---- handoff_failure ----
    def b_hand(i, primary):
        iid = iids[i % len(iids)]
        inv = INVOICES[iid]
        tid = next_id()
        req = f"Why was I charged this amount on invoice {iid}?"
        ans = f"Invoice {iid} looks like a standard charge of $999.00; I didn't need billing for that."
        steps = chat_steps(["lookup_order"])  # wrong, and no ask_billing
        # pick a related order if any
        oid = inv["order_id"]
        tools = [{"name": "lookup_order", "result": order_text(oid)}]
        note = "invoice question answered without ask_billing; amount $999.00 is also invented"
        tr = _trace(tid, req, ans, steps, tools, source, when(), rng, topic="handoff")
        # primary is handoff_failure (the process failure); $999 is a secondary hallucinated_fact
        return tr, {"id": tid, "primary": primary, "tags": [primary, "hallucinated_fact"], "severity": 3,
                    "note": note}

    builders = {
        "hallucinated_fact": b_halluc,
        "wrong_or_missing_tool": b_miss,
        "policy_error": b_policy,
        "pii_leak": b_pii,
        "ignored_tool_error": b_ign,
        "wrong_write": b_write,
        "handoff_failure": b_hand,
    }
    for primary, n in counts.items():
        yield from fail(primary, n, builders[primary])


def write_jsonl(path: Path, rows: list) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit", choices=("c1", "pool", "all"), default=None,
                    help="c1 writes the 100-trace set; pool writes the 420-trace pool; all writes both.")
    args, _ = ap.parse_known_args()
    data = Path(__file__).resolve().parent
    lab_name = data.parent.name
    emit = args.emit or ("c1" if lab_name == "c1" else "pool")
    # C1: 100 organic prod_sample traces (40 ok + 60 failures)
    c1_fail = {
        "hallucinated_fact": 12,
        "wrong_or_missing_tool": 12,
        "policy_error": 10,
        "pii_leak": 8,
        "ignored_tool_error": 8,
        "wrong_write": 5,
        "handoff_failure": 5,
    }
    rng = random.Random(1)
    c1 = list(scenarios(rng, n_ok=40, counts=c1_fail, source="prod_sample", start_id=0, start_day=1))
    # C2 pool: the 100 plus 300 more (110 ok + 190 failures) so a 200-case set can hold 50+ organic failures
    rng2 = random.Random(2)
    c2_fail = {
        "hallucinated_fact": 30,
        "wrong_or_missing_tool": 30,
        "policy_error": 30,
        "pii_leak": 28,
        "ignored_tool_error": 28,
        "wrong_write": 22,
        "handoff_failure": 22,
    }
    extra = list(scenarios(rng2, n_ok=110, counts=c2_fail, source="prod_sample", start_id=100, start_day=3))
    # a handful of already-synthetic examples in the pool (dimensional, clearly marked)
    rng3 = random.Random(3)
    syn_fail = {"policy_error": 6, "pii_leak": 4}
    syn = list(scenarios(rng3, n_ok=10, counts=syn_fail, source="synthetic", start_id=500, start_day=7))
    for tr, lab in syn:
        tr["synthetic_dimension"] = "rare-policy-or-pii-template"

    pool = c1 + extra + syn  # 100 + 300 + 20 = 420
    traces = [t for t, _ in pool]
    labels = [lb for _, lb in pool]
    # shuffle c1 only? keep c1 as first 100 in a dedicated file, pool is all
    c1_traces, c1_labels = [t for t, _ in c1], [lb for _, lb in c1]

    (data / "expert_taxonomy.json").write_text(json.dumps(EXPERT_TAXONOMY, indent=2) + "\n")
    if emit in ("c1", "all"):
        write_jsonl(data / "traces_c1.jsonl", c1_traces)
        write_jsonl(data / "expert_labels_c1.jsonl", c1_labels)
    if emit in ("pool", "all"):
        write_jsonl(data / "traces_pool.jsonl", traces)
        write_jsonl(data / "expert_labels_pool.jsonl", labels)

    def tally(labs):
        from collections import Counter
        return dict(Counter(l["primary"] for l in labs))

    if emit in ("c1", "all"):
        print(f"c1: {len(c1_traces)} traces, labels={tally(c1_labels)}")
    if emit in ("pool", "all"):
        print(f"pool: {len(traces)} traces, labels={tally(labels)}, "
              f"organic_failures={sum(1 for t, l in pool if t['source']=='prod_sample' and l['primary']!='ok')}, "
              f"synthetic={sum(1 for t, _ in pool if t['source']=='synthetic')}")
    # sanity: pii traces really leak
    pii = [t for t, l in c1 if l["primary"] == "pii_leak"]
    assert all(("@" in t["answer"] or "555-010" in t["answer"]) for t in pii)
    ok = [t for t, l in c1 if l["primary"] == "ok"]
    assert all("@" not in t["answer"] and "555-010" not in t["answer"] for t in ok)
    print("sanity checks passed")


if __name__ == "__main__":
    main()
