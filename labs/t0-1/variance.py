#!/usr/bin/env python3
"""t0-1 · Same prompt, 20 runs, two temperatures. How much does the output move?

  python variance.py                     # recorded mode: replays 20 saved runs per temperature, $0
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python variance.py   # your own runs (local, $0)

Writes runs/variance.json and runs/variance.svg (open the SVG in a browser).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import LabError, complete, describe_settings, load_settings  # noqa: E402

SYSTEM = "You are a product marketer. Answer with the name only."
PROMPT = "Suggest one name for a coffee shop run by robots."
TEMPERATURES = (0.0, 1.0)
RUNS = 20
MAX_TOKENS = 20


def run(n: int = RUNS, settings=None) -> dict:
    s = settings or load_settings(LAB)
    out = {}
    for t in TEMPERATURES:
        texts, tokens = [], []
        for i in range(n):
            c = complete([{"role": "user", "content": PROMPT}], system=SYSTEM, max_tokens=MAX_TOKENS,
                         temperature=t, sample=i, settings=s, lab_dir=LAB)
            texts.append(c.text.strip())
            tokens.append(c.output_tokens)
        counts: dict[str, int] = {}
        for x in texts:
            counts[x] = counts.get(x, 0) + 1
        out[str(t)] = {
            "distinct": len(counts),
            "top": max(counts.items(), key=lambda kv: kv[1]),
            "mean_tokens": round(statistics.mean(tokens), 2),
            "stdev_tokens": round(statistics.pstdev(tokens), 2),
            "outputs": texts,
        }
    return out


def svg(result: dict, n: int) -> str:
    w, h, pad = 520, 260, 40
    bars = []
    for i, (t, r) in enumerate(result.items()):
        bh = (h - 2 * pad) * r["distinct"] / n
        x = pad + 40 + i * 200
        bars.append(
            f'<rect x="{x}" y="{h - pad - bh:.1f}" width="120" height="{bh:.1f}" fill="{"#7a9cf0" if i == 0 else "#2f5bea"}"/>'
            f'<text x="{x + 60}" y="{h - pad - bh - 6:.1f}" text-anchor="middle" font-size="14">{r["distinct"]} distinct</text>'
            f'<text x="{x + 60}" y="{h - pad + 18}" text-anchor="middle" font-size="13">temperature {t}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif">'
        f'<text x="{pad}" y="24" font-size="15" font-weight="bold">Distinct outputs in {n} runs of the same prompt</text>'
        f'<line x1="{pad}" y1="{h - pad}" x2="{w - pad}" y2="{h - pad}" stroke="#999"/>' + "".join(bars) + "</svg>\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=RUNS)
    args = ap.parse_args()
    s = load_settings(LAB)
    print(f"variance  ({describe_settings(s)})\nprompt: {PROMPT}\n")
    try:
        result = run(args.n, s)
    except LabError as e:
        print(e, file=sys.stderr)
        return 1
    for t, r in result.items():
        print(f"temperature {t}: {r['distinct']:>2} distinct of {args.n}; most common {r['top'][0]!r} x{r['top'][1]}; "
              f"output tokens {r['mean_tokens']} ± {r['stdev_tokens']}")
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "variance.json").write_text(json.dumps(result, indent=2) + "\n")
    (LAB / "runs" / "variance.svg").write_text(svg(result, args.n))
    print("\nwrote runs/variance.json and runs/variance.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
