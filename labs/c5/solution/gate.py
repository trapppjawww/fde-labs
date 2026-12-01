"""Regression gate: block a drop beyond max_drop, or a sample that is too small."""

from __future__ import annotations


def _gate_settings(result: dict, baseline: dict) -> tuple[float, int]:
    src = {}
    if isinstance(baseline, dict):
        src.update({k: baseline[k] for k in ("max_drop", "min_samples") if k in baseline})
    cfg = (result.get("config") or {}).get("gate") if isinstance(result.get("config"), dict) else None
    # experiment files store gate next to id/model, not inside config.gate only —
    # run_ci passes the raw result, so also accept result-level overrides later.
    return float(src.get("max_drop", 0.05)), int(src.get("min_samples", 30))


def decide(result: dict, baseline: dict) -> dict:
    n = int(result.get("n") or 0)
    passes = int(result.get("passes") or 0)
    rate = (passes / n) if n else 0.0
    max_drop, min_samples = _gate_settings(result, baseline)
    # Experiment files may also carry gate settings (current.json).
    exp_gate = None
    # load_config stored gate on the experiment; run_ci only copies id/model/prompt/outputs
    # into result["config"]. Read thresholds from baseline (canonical) plus result if present.
    if "max_drop" in result:
        max_drop = float(result["max_drop"])
    if "min_samples" in result:
        min_samples = int(result["min_samples"])
    baseline_rate = float(baseline.get("pass_rate") or 0.0)
    if n < min_samples:
        return {
            "block": True,
            "reason": f"sample too small to ship (n={n}, need at least {min_samples})",
            "max_drop": max_drop,
            "min_samples": min_samples,
            "pass_rate": rate,
            "baseline_pass_rate": baseline_rate,
        }
    if rate + 1e-12 < baseline_rate - max_drop:
        drop = baseline_rate - rate
        return {
            "block": True,
            "reason": f"pass rate dropped {drop:.1%} (limit {max_drop:.0%}): {rate:.1%} vs baseline {baseline_rate:.1%}",
            "max_drop": max_drop,
            "min_samples": min_samples,
            "pass_rate": rate,
            "baseline_pass_rate": baseline_rate,
        }
    return {
        "block": False,
        "reason": f"pass rate {rate:.1%} is within {max_drop:.0%} of baseline {baseline_rate:.1%} (n={n})",
        "max_drop": max_drop,
        "min_samples": min_samples,
        "pass_rate": rate,
        "baseline_pass_rate": baseline_rate,
    }
