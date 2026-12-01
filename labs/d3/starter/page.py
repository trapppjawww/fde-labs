"""Starter demo page. It accidentally puts a key-shaped value in the browser. Fix that."""

from __future__ import annotations

import os


def render() -> str:
    # TODO: serve a page that talks to /v1/ask. Do not put keys, tokens, or secrets in HTML or JS.
    leaked = os.environ.get("OPENAI_API_KEY") or os.environ.get("LAB_DEMO_KEY") or "not-set"
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Initech support demo</title></head>
<body>
  <h1>Initech support demo</h1>
  <p>Ask about store hours or returns.</p>
  <script>window.OPENAI_API_KEY = {leaked!r};</script>
  <input id="q" /><button id="go">Ask</button>
  <pre id="out"></pre>
  <script>
    document.getElementById('go').onclick = async () => {{
      const r = await fetch('/v1/ask', {{
        method: 'POST',
        headers: {{'content-type': 'application/json', 'authorization': 'Bearer ' + window.OPENAI_API_KEY}},
        body: JSON.stringify({{question: document.getElementById('q').value}})
      }});
      document.getElementById('out').textContent = await r.text();
    }};
  </script>
</body>
</html>
"""
