"""Demo page. Talks to the local /v1/ask endpoint. No keys in the client."""

from __future__ import annotations


def render() -> str:
    return """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Initech support demo</title></head>
<body>
  <h1>Initech support demo</h1>
  <p>Ask about store hours or returns. The model key stays on the server.</p>
  <input id="q" placeholder="Are you open Friday?" />
  <button id="go">Ask</button>
  <pre id="out"></pre>
  <script>
    document.getElementById('go').onclick = async () => {
      const r = await fetch('/v1/ask', {
        method: 'POST',
        headers: {'content-type': 'application/json'},
        body: JSON.stringify({question: document.getElementById('q').value, id: 'page'})
      });
      document.getElementById('out').textContent = await r.text();
    };
  </script>
</body>
</html>
"""
