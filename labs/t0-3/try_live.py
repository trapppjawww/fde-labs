#!/usr/bin/env python3
"""Optional: point YOUR client at a real endpoint and compare with labkit on the same prompt.

  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python try_live.py      # $0, local
  LAB_PROVIDER=anthropic LAB_MODEL=<model> python try_live.py        # your key from .env
"""

import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import complete, describe_settings, load_settings  # noqa: E402
from labkit.target import load  # noqa: E402

s = load_settings(LAB)
if s.provider == "recorded":
    sys.exit("Set LAB_PROVIDER to a live or local provider (this script makes real calls).")
print(describe_settings(s))
prompt = "Reply with the single word: ready"
mine = load(LAB, "client").ChatClient(s.base_url, style=s.style, api_key=s.api_key, model=s.model).complete(prompt, max_tokens=10)
ref = complete([{"role": "user", "content": prompt}], max_tokens=10, settings=s, lab_dir=LAB)
print(f"your client: {mine['text']!r} ({mine['input_tokens']}+{mine['output_tokens']} tokens, {mine['attempts']} attempt(s))")
print(f"labkit:      {ref.text!r} ({ref.input_tokens}+{ref.output_tokens} tokens)")
