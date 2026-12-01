"""Binary classification stats with the fail class as the positive class."""

from __future__ import annotations

from corpus import cohen_kappa


def confusion(gold_pass: list[bool], pred_pass: list[bool]) -> dict:
    """gold/pred True means the check passed (no failure). Fail-class is the inverse."""
    tp = tn = fp = fn = 0  # fail-class confusion
    for g, p in zip(gold_pass, pred_pass):
        g_fail, p_fail = (not g), (not p)
        if g_fail and p_fail:
            tp += 1
        elif (not g_fail) and (not p_fail):
            tn += 1
        elif (not g_fail) and p_fail:
            fp += 1
        else:
            fn += 1
    n = tp + tn + fp + fn
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    acc = (tp + tn) / n if n else 0.0
    gold = ["fail" if not g else "pass" for g in gold_pass]
    pred = ["fail" if not p else "pass" for p in pred_pass]
    return {
        "n": n,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": round(acc, 3),
        "precision_fail": round(prec, 3),
        "recall_fail": round(rec, 3),
        "kappa": round(cohen_kappa(gold, pred), 3),
    }
