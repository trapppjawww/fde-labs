"""Compare a built pack to the sealed expected decisions and gap citations."""

from __future__ import annotations


def problems(summary: dict, expected: dict) -> list[str]:
    out: list[str] = []
    exp_dec = expected.get("decisions") or {}
    got_dec = summary.get("decisions") or {}
    if set(got_dec) != set(exp_dec):
        missing = sorted(set(exp_dec) - set(got_dec))
        extra = sorted(set(got_dec) - set(exp_dec))
        if missing:
            out.append("missing answers: " + ", ".join(missing))
        if extra:
            out.append("unexpected answers: " + ", ".join(extra))
    for qid, want in exp_dec.items():
        got = got_dec.get(qid)
        if got != want:
            out.append(f"{qid}: decision {got!r} != {want!r}")
    exp_gaps = set(expected.get("gaps_cited") or [])
    got_gaps = set(summary.get("gaps_cited") or [])
    missing_gaps = sorted(exp_gaps - got_gaps)
    if missing_gaps:
        out.append("undisclosed gaps: " + ", ".join(missing_gaps))
    return out
