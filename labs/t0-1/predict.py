#!/usr/bin/env python3
"""Write your predictions BEFORE you compute. Then python check.py compares them (within 20%).

  python predict.py            # prompts for each workload and writes predictions.json
"""

import json
from pathlib import Path

LAB = Path(__file__).resolve().parent
data = json.loads((LAB / "workloads.json").read_text())
print(f"Price: {data['price']} (USD per 1M tokens)\n")
preds = {}
for name, w in data["workloads"].items():
    print(f"{name}: {w['description']}")
    while True:
        try:
            preds[name] = float(input("  your monthly USD estimate: $").strip().replace(",", ""))
            break
        except ValueError:
            print("  a number, please")
(LAB / "predictions.json").write_text(json.dumps(preds, indent=2) + "\n")
print("\nSaved predictions.json. Now run: python check.py")
