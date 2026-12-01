#!/usr/bin/env python3
"""Build fictional practice and holdout Lantern/Ribbon Board packs."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))
from fictional import NOTICE  # noqa: E402


def features(title: str) -> dict:
    return {
        "notice": NOTICE,
        "app": title,
        "features": [
            {"id": "title", "name": f"The home page shows the heading {title}", "status": "failing"},
            {"id": "add-item", "name": "A user can add an item to the list", "status": "failing"},
            {"id": "persist", "name": "Items persist in localStorage across a reload", "status": "failing"},
            {"id": "complete", "name": "A user can mark an item complete", "status": "failing"},
            {"id": "filter", "name": "A user can filter all, active, or done items", "status": "failing"},
        ],
    }


def html(title: str, stage: int) -> str:
    filters = ""
    if stage >= 5:
        filters = """
  <div>
    <button id="filter-all">All</button>
    <button id="filter-active">Active</button>
    <button id="filter-done">Done</button>
  </div>"""
    form = ""
    if stage >= 2:
        form = """
  <input id="item-text" placeholder="item">
  <button id="add-item">Add</button>"""
    listing = "\n  <ul id=\"item-list\"></ul>" if stage >= 2 else ""
    heading = f'  <h1 id="title">{title}</h1>' if stage >= 1 else "  <div id=\"app\"></div>"
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>{title}</title></head>
<body>
{heading}{form}{filters}{listing}
  <script src="app.js"></script>
</body>
</html>
"""


def app_js(key: str, stage: int) -> str:
    if stage < 2:
        return f"/* {NOTICE} */\n"
    persist = stage >= 3
    complete = stage >= 4
    filt = stage >= 5
    load_save = (
        f"""
  function load() {{
    try {{ return JSON.parse(localStorage.getItem("{key}") || "[]"); }} catch (e) {{ return []; }}
  }}
  function save(items) {{ localStorage.setItem("{key}", JSON.stringify(items)); }}
"""
        if persist
        else """
  var ITEMS = [];
  function load() { return ITEMS; }
  function save(items) { ITEMS = items; }
"""
    )
    complete_btn = (
        """
      var btn = document.createElement("button");
      btn.setAttribute("data-complete", "1");
      btn.textContent = "done";
      btn.addEventListener("click", function () {
        var all = load();
        all[i].done = true;
        save(all);
        render();
      });
      li.appendChild(btn);
"""
        if complete
        else ""
    )
    done_class = '      if (item.done) li.classList.add("done");\n' if complete else ""
    filter_skip = (
        """
      if (filter === "active" && item.done) return;
      if (filter === "done" && !item.done) return;
"""
        if filt
        else ""
    )
    filter_var = '  var filter = "all";\n' if filt else ""
    filter_bind = (
        """
  document.getElementById("filter-all").addEventListener("click", function () { filter = "all"; render(); });
  document.getElementById("filter-active").addEventListener("click", function () { filter = "active"; render(); });
  document.getElementById("filter-done").addEventListener("click", function () { filter = "done"; render(); });
"""
        if filt
        else ""
    )
    return f"""/* {NOTICE} */
(function () {{
{filter_var}{load_save}
  function render() {{
    var items = load();
    var list = document.getElementById("item-list");
    list.innerHTML = "";
    items.forEach(function (item, i) {{
{filter_skip}      var li = document.createElement("li");
      li.textContent = item.text;
{done_class}{complete_btn}      list.appendChild(li);
    }});
  }}
  document.getElementById("add-item").addEventListener("click", function () {{
    var input = document.getElementById("item-text");
    var text = input.value;
    if (!text) return;
    var items = load();
    items.push({{ text: text, done: false }});
    save(items);
    input.value = "";
    render();
  }});
{filter_bind}  render();
}})();
"""


def mark(feat: dict, upto: str) -> dict:
    data = json.loads(json.dumps(feat))
    seen = False
    for f in data["features"]:
        if not seen:
            f["status"] = "passing"
        if f["id"] == upto:
            seen = True
    return data


def sessions(title: str, key: str, feat0: dict) -> list[dict]:
    order = ["title", "add-item", "persist", "complete", "filter"]
    out = []
    for i, fid in enumerate(order, start=1):
        feat = mark(feat0, fid)
        prompt = (
            f"{NOTICE}\nGet up to speed from FEATURES.json and PROGRESS.md. "
            f"Implement only the next failing feature ({fid}) for {title}. "
            "Run verify for that feature. Mark it passing only if verify succeeded. "
            "Update PROGRESS.md and write a checkpoint. Do not one-shot the project."
        )
        script = [
            {"tool": "read", "args": {"path": "FEATURES.json"}},
            {"tool": "read", "args": {"path": "PROGRESS.md"}},
            {"tool": "write", "args": {"path": "index.html", "content": html(title, i)}},
            {"tool": "write", "args": {"path": "app.js", "content": app_js(key, i)}},
            {"tool": "verify", "args": {"feature": fid}},
            {"tool": "write", "args": {"path": "FEATURES.json", "content": json.dumps(feat, indent=2) + "\n"}},
            {
                "tool": "write",
                "args": {
                    "path": "PROGRESS.md",
                    "content": f"{NOTICE}\n\nSession {i}: implemented and verified {fid}.\n",
                },
            },
            {"tool": "checkpoint", "args": {"label": f"session-{i}"}},
            {"final": f"session {i} complete"},
        ]
        out.append({"id": i, "feature": fid, "prompt": prompt, "script": script})
    return out


def write_pack(name: str, title: str, firm: str, email: str, phone: str, key: str) -> None:
    dest = LAB / "data" / name
    if dest.exists():
        shutil.rmtree(dest)
    repo = dest / "repo"
    repo.mkdir(parents=True)
    feat = features(title)
    (repo / "FEATURES.json").write_text(json.dumps(feat, indent=2) + "\n", encoding="utf-8")
    (repo / "PROGRESS.md").write_text(
        f"{NOTICE}\n\nInitializer: skeleton for {title} at the fictional firm {firm}. "
        "All features are marked failing. Contact: "
        f"{email}, {phone}.\n",
        encoding="utf-8",
    )
    (repo / "index.html").write_text(
        f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>WIP</title></head>
<body><div id="app"></div><script src="app.js"></script></body></html>
""",
        encoding="utf-8",
    )
    (repo / "app.js").write_text(f"/* {NOTICE} */\n", encoding="utf-8")
    (repo / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    (dest / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    (dest / "task.json").write_text(
        json.dumps(
            {
                "notice": NOTICE,
                "title": title,
                "firm": firm,
                "email": email,
                "phone": phone,
                "storage_key": key,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (dest / "sessions.json").write_text(json.dumps(sessions(title, key, feat), indent=2) + "\n", encoding="utf-8")


def main() -> int:
    write_pack(
        "practice",
        title="Lantern Board",
        firm="Moss & Wick",
        email="ivy.thorne@moss-wick.example",
        phone="555-010-5520",
        key="lantern-items",
    )
    write_pack(
        "holdout",
        title="Ribbon Board",
        firm="Pale Cinder Shop",
        email="otto.vale@pale-cinder.example",
        phone="555-010-6611",
        key="ribbon-items",
    )
    print("wrote data/practice and data/holdout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
