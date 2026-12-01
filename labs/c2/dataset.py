"""Golden-set format and the C2 review rubric."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from corpus import by_id, read_jsonl

LAB = Path(__file__).resolve().parent

# Rubric thresholds (also documented in the README)
MIN_CASES = 200
MIN_ORGANIC_FAILURES = 50
MIN_FAILURE_TYPES = 4
MIN_OK = 40
MIN_TEST_FAILURES = 20


def load_dataset(target_dir: Path) -> tuple[dict, list[dict]]:
    meta_path = target_dir / "dataset.json"
    cases_path = target_dir / "cases.jsonl"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    cases = read_jsonl(cases_path) if cases_path.is_file() else []
    return meta, cases


def problems(meta: dict, cases: list[dict], pool_traces: list[dict], pool_labels: list[dict]) -> list[str]:
    """Return rubric violations (empty means the set passes)."""
    out: list[str] = []
    traces = by_id(pool_traces)
    labels = by_id(pool_labels)

    if not (meta.get("name") and meta.get("version") and meta.get("description")):
        out.append("dataset.json needs name, version, and a short description")

    n = len(cases)
    if n < MIN_CASES:
        out.append(f"{n} cases; need at least {MIN_CASES}")

    ids = [c.get("id") for c in cases]
    if len(ids) != len(set(ids)):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        out.append(f"duplicate ids: {dup[:5]}")

    unknown = [i for i in ids if i not in traces]
    if unknown:
        out.append(f"{len(unknown)} ids are not in the pool (e.g. {unknown[0]})")

    versions = {c.get("version") for c in cases}
    if versions != {"corpus-v1"} and len(versions) != 1:
        out.append(f"cases should share one corpus version, got {sorted(v for v in versions if v)}")
    if any(not (c.get("provenance") or "").strip() for c in cases):
        out.append("every case needs a provenance note")
    if any(c.get("source") not in ("prod_sample", "synthetic") for c in cases):
        out.append("every case needs source=prod_sample or source=synthetic")
    for c in cases:
        if c.get("id") in traces and c.get("source") and c["source"] != traces[c["id"]]["source"]:
            out.append(f"{c['id']} source {c['source']!r} does not match the pool")
            break

    # labels: prefer the case's primary if present, else the pool expert label
    def primary(c: dict) -> str | None:
        if c.get("primary"):
            return c["primary"]
        if c.get("id") in labels:
            return labels[c["id"]]["primary"]
        return None

    primaries = [primary(c) for c in cases]
    # conflicting duplicate content with different labels is caught via id uniqueness;
    # also flag a case whose written primary disagrees with the pool (learner should not relabel here)
    conflicts = [c["id"] for c in cases if c.get("primary") and c["id"] in labels and c["primary"] != labels[c["id"]]["primary"]]
    if conflicts:
        out.append(f"{len(conflicts)} cases have a primary that disagrees with the pool labels (e.g. {conflicts[0]})")

    organic_fail = [
        c for c in cases
        if (c.get("source") == "prod_sample" or (c.get("id") in traces and traces[c["id"]]["source"] == "prod_sample"))
        and primary(c) not in (None, "ok")
    ]
    if len(organic_fail) < MIN_ORGANIC_FAILURES:
        out.append(f"{len(organic_fail)} organic failures; need at least {MIN_ORGANIC_FAILURES}")

    fail_types = {primary(c) for c in cases if primary(c) not in (None, "ok")}
    if len(fail_types) < MIN_FAILURE_TYPES:
        out.append(f"{len(fail_types)} failure types; need at least {MIN_FAILURE_TYPES}")

    n_ok = sum(1 for p in primaries if p == "ok")
    if n_ok < MIN_OK:
        out.append(f"{n_ok} ok cases; need at least {MIN_OK} so the set is not only failures")

    splits = {c.get("split") for c in cases}
    if not {"dev", "test"} <= splits:
        out.append("cases need a dev/test split (split is 'dev' or 'test' on every row)")
    else:
        if any(c.get("split") not in ("dev", "test") for c in cases):
            out.append("every case.split must be 'dev' or 'test'")
        dev_ids = {c["id"] for c in cases if c.get("split") == "dev"}
        test_ids = {c["id"] for c in cases if c.get("split") == "test"}
        overlap = dev_ids & test_ids
        if overlap:
            out.append(f"dev and test share ids: {sorted(overlap)[:5]}")
        test_fail = [c for c in cases if c.get("split") == "test" and primary(c) not in (None, "ok")]
        if len(test_fail) < MIN_TEST_FAILURES:
            out.append(f"{len(test_fail)} failures in test; need at least {MIN_TEST_FAILURES}")

    for c in cases:
        src = c.get("source") or (traces[c["id"]]["source"] if c.get("id") in traces else None)
        if src == "synthetic" and not (c.get("synthetic_dimension") or "").strip():
            out.append(f"synthetic case {c.get('id')} is missing synthetic_dimension")
            break

    return out


def evaluate(target_dir: Path, lab: Path = LAB) -> dict:
    meta, cases = load_dataset(target_dir)
    traces = read_jsonl(lab / "data" / "traces_pool.jsonl")
    labels = read_jsonl(lab / "data" / "expert_labels_pool.jsonl")
    probs = problems(meta, cases, traces, labels)
    return {
        "ok": not probs,
        "problems": probs,
        "n": len(cases),
        "counts": _summary(cases, by_id(labels)),
    }


def _summary(cases: list[dict], labels: dict) -> dict:
    def primary(c):
        return c.get("primary") or (labels[c["id"]]["primary"] if c.get("id") in labels else None)

    splits: dict[str, int] = Counter(c.get("split") or "?" for c in cases)
    primaries = Counter(primary(c) for c in cases)
    organic_fail = sum(
        1 for c in cases
        if c.get("source") == "prod_sample" and primary(c) not in (None, "ok")
    )
    return {"splits": dict(splits), "primaries": {k: primaries[k] for k in sorted(primaries, key=lambda x: str(x))},
            "organic_failures": organic_fail, "synthetic": sum(1 for c in cases if c.get("source") == "synthetic")}
