"""Grade a taxonomy + annotation set against the expert coding."""

from __future__ import annotations

import json
from pathlib import Path

from corpus import accuracy, by_id, cohen_kappa, read_jsonl

LAB = Path(__file__).resolve().parent
MIN_KAPPA = 0.55
MIN_ACC = 0.75
MIN_CATS = 5  # non-ok categories
MIN_DEF = 40
MIN_ANNOTATED = 100


def load_taxonomy(path: Path) -> dict:
    if not path.is_file():
        return {"categories": []}
    return json.loads(path.read_text(encoding="utf-8"))


def mapping(tax: dict, expert: dict, explicit: dict | None) -> dict[str, str]:
    """Map learner category id -> expert category id."""
    expert_ids = {c["id"] for c in expert["categories"]}
    expert_by_name = {c["name"].strip().lower(): c["id"] for c in expert["categories"]}
    out = {}
    for c in tax.get("categories") or []:
        cid = c["id"]
        if explicit and cid in explicit:
            out[cid] = explicit[cid]
        elif cid in expert_ids:
            out[cid] = cid
        elif (c.get("name") or "").strip().lower() in expert_by_name:
            out[cid] = expert_by_name[c["name"].strip().lower()]
    return out


def taxonomy_problems(tax: dict) -> list[str]:
    cats = tax.get("categories") or []
    out = []
    non_ok = [c for c in cats if c.get("id") not in ("ok", "correct", "pass")]
    if len(non_ok) < MIN_CATS:
        out.append(f"{len(non_ok)} failure categories; need at least {MIN_CATS} (plus 'ok')")
    for c in cats:
        if len((c.get("definition") or "").strip()) < MIN_DEF:
            out.append(f"category {c.get('id')!r} needs a definition of at least {MIN_DEF} characters")
    if not tax.get("priority"):
        out.append("taxonomy.priority should list failure ids in harm-then-frequency order")
    return out


def annotation_problems(ann: dict, traces: list[dict]) -> list[str]:
    items = (ann or {}).get("items") or {}
    missing = [t["id"] for t in traces if t["id"] not in items or not (items[t["id"]] or {}).get("primary")]
    if missing:
        return [f"{len(missing)} traces have no primary label (e.g. {missing[0]}); need all {len(traces)}"]
    return []


def agreement(ann: dict, labels: list[dict], mapped: dict[str, str]) -> dict:
    gold, pred = [], []
    items = (ann or {}).get("items") or {}
    lab = by_id(labels)
    unmapped = []
    for tid, row in items.items():
        if tid not in lab:
            continue
        p = row.get("primary")
        if p not in mapped:
            unmapped.append(p)
            continue
        gold.append(lab[tid]["primary"])
        pred.append(mapped[p])
    return {
        "n": len(gold),
        "accuracy": round(accuracy(gold, pred), 3) if gold else 0.0,
        "kappa": round(cohen_kappa(gold, pred), 3) if gold else 0.0,
        "unmapped": sorted(set(unmapped)),
    }


def evaluate(target_dir: Path, lab: Path = LAB) -> dict:
    tax = load_taxonomy(target_dir / "taxonomy.json")
    ann_path = target_dir / "annotations.json"
    ann = json.loads(ann_path.read_text()) if ann_path.is_file() else {"items": {}}
    traces = read_jsonl(lab / "data" / "traces_c1.jsonl")
    labels = read_jsonl(lab / "data" / "expert_labels_c1.jsonl")
    expert = json.loads((lab / "data" / "expert_taxonomy.json").read_text())
    explicit = None
    if (target_dir / "mapping.json").is_file():
        explicit = json.loads((target_dir / "mapping.json").read_text())
    mapped = mapping(tax, expert, explicit)
    probs = taxonomy_problems(tax) + annotation_problems(ann, traces)
    agr = agreement(ann, labels, mapped)
    if agr["unmapped"]:
        probs.append(f"unmapped category ids {agr['unmapped']}: add them to mapping.json or use expert ids")
    ok = (not probs) and agr["n"] >= MIN_ANNOTATED and (agr["kappa"] >= MIN_KAPPA or agr["accuracy"] >= MIN_ACC)
    return {"ok": ok, "problems": probs, "agreement": agr, "thresholds": {"kappa": MIN_KAPPA, "accuracy": MIN_ACC}}
