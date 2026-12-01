// Local toy browser for the B4 lab. No network, no hosted automation.
// Minimal DOM: getElementById, querySelector/All (id, tag, class, [data-complete]),
// textContent, value, innerHTML, click, addEventListener, createElement, appendChild,
// classList, localStorage. FICTIONAL DATA only.

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [appRoot, expectedTitle, storageKey] = process.argv.slice(2);

function makeStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(String(k)) ? map.get(String(k)) : null),
    setItem: (k, v) => map.set(String(k), String(v)),
    removeItem: (k) => map.delete(String(k)),
    clear: () => map.clear(),
    _map: map,
  };
}

function parseHTML(html) {
  // Very small parse: we exec in a document that starts from a single body wrapper.
  return html;
}

function makeDocument(html, localStorage) {
  let idSeq = 1;
  function el(tag, attrs = {}) {
    const node = {
      tagName: String(tag).toUpperCase(),
      id: attrs.id || "",
      className: attrs.className || "",
      attrs: { ...attrs },
      children: [],
      parent: null,
      listeners: {},
      _text: attrs.text || "",
      _value: attrs.value || "",
      get textContent() {
        return (this._text || "") + this.children.map((c) => c.textContent).join("");
      },
      set textContent(v) {
        this.children = [];
        this._text = String(v);
      },
      get value() {
        return this._value;
      },
      set value(v) {
        this._value = String(v);
      },
      get innerHTML() {
        return this.textContent;
      },
      set innerHTML(v) {
        // Enough for tests that clear or set simple text.
        this.children = [];
        this._text = String(v).replace(/<[^>]+>/g, "");
      },
      get classList() {
        const self = this;
        return {
          add: (...xs) => {
            const set = new Set((self.className || "").split(/\s+/).filter(Boolean));
            xs.forEach((x) => set.add(x));
            self.className = [...set].join(" ");
          },
          remove: (...xs) => {
            const set = new Set((self.className || "").split(/\s+/).filter(Boolean));
            xs.forEach((x) => set.delete(x));
            self.className = [...set].join(" ");
          },
          contains: (x) => (self.className || "").split(/\s+/).includes(x),
          toggle: (x) => {
            if (this.contains(x)) this.remove(x);
            else this.add(x);
          },
        };
      },
      getAttribute(name) {
        if (name === "id") return this.id;
        if (name === "class") return this.className;
        return this.attrs[name] ?? null;
      },
      setAttribute(name, value) {
        if (name === "id") this.id = String(value);
        else if (name === "class") this.className = String(value);
        else this.attrs[name] = String(value);
      },
      appendChild(child) {
        child.parent = this;
        this.children.push(child);
        return child;
      },
      removeChild(child) {
        this.children = this.children.filter((c) => c !== child);
        return child;
      },
      addEventListener(type, fn) {
        (this.listeners[type] ||= []).push(fn);
      },
      click() {
        const ev = { type: "click", target: this, preventDefault() {} };
        (this.listeners.click || []).forEach((fn) => fn(ev));
        if (typeof this.onclick === "function") this.onclick(ev);
      },
      querySelector(sel) {
        return queryAll(this, sel)[0] || null;
      },
      querySelectorAll(sel) {
        return queryAll(this, sel);
      },
    };
    return node;
  }

  function walk(node, acc = []) {
    acc.push(node);
    for (const c of node.children) walk(c, acc);
    return acc;
  }

  function match(node, sel) {
    sel = sel.trim();
    if (sel.startsWith("#")) return node.id === sel.slice(1);
    if (sel.startsWith(".")) return (node.className || "").split(/\s+/).includes(sel.slice(1));
    const dataOnly = sel.match(/^\[([a-z-]+)\]$/i);
    if (dataOnly) return node.attrs[dataOnly[1]] != null;
    const data = sel.match(/^([a-z0-9]+)\[([a-z-]+)\]$/i);
    if (data) return node.tagName === data[1].toUpperCase() && node.attrs[data[2]] != null;
    if (sel.includes(".")) {
      const [tag, cls] = sel.split(".");
      return node.tagName === tag.toUpperCase() && (node.className || "").split(/\s+/).includes(cls);
    }
    if (sel.includes("#")) {
      const [tag, id] = sel.split("#");
      return node.tagName === tag.toUpperCase() && node.id === id;
    }
    return node.tagName === sel.toUpperCase();
  }

  function queryAll(root, sel) {
    return walk(root).filter((n) => n !== root && match(n, sel));
  }

  const documentElement = el("html");
  const head = el("head");
  const body = el("body");
  documentElement.appendChild(head);
  documentElement.appendChild(body);

  // Extract id-bearing tags and script src / inline from the HTML.
  const tagRe = /<(h1|div|ul|li|input|button|span|p|form)([^>]*)>([^<]*)<\/\1>|<(h1|div|ul|li|input|button|span|p|form|script)([^>]*)\/?>/gi;
  let m;
  const extras = [];
  while ((m = tagRe.exec(html))) {
    const tag = (m[1] || m[4] || "").toLowerCase();
    const attr = m[2] || m[5] || "";
    const text = m[3] || "";
    if (tag === "script") continue;
    const id = (attr.match(/id=["']([^"']+)/) || [])[1] || "";
    const cls = (attr.match(/class=["']([^"']+)/) || [])[1] || "";
    const typ = (attr.match(/type=["']([^"']+)/) || [])[1] || "";
    const placeholder = (attr.match(/placeholder=["']([^"']+)/) || [])[1] || "";
    const node = el(tag, { id, className: cls, type: typ, placeholder });
    if (text) node.textContent = text;
    body.appendChild(node);
    extras.push(node);
  }

  const document = {
    documentElement,
    body,
    head,
    getElementById(id) {
      return walk(documentElement).find((n) => n.id === id) || null;
    },
    querySelector(sel) {
      return queryAll(documentElement, sel)[0] || null;
    },
    querySelectorAll(sel) {
      const found = queryAll(documentElement, sel);
      found.forEach = found.forEach.bind(found);
      return found;
    },
    createElement(tag) {
      return el(tag);
    },
    addEventListener() {},
  };

  const window = {
    document,
    localStorage,
    addEventListener(type, fn) {
      if (type === "DOMContentLoaded") fn();
    },
  };
  window.window = window;
  return { document, window, body };
}

function loadApp(dir, localStorage) {
  const htmlPath = path.join(dir, "index.html");
  const html = fs.existsSync(htmlPath) ? fs.readFileSync(htmlPath, "utf8") : "";
  const { document, window } = makeDocument(html, localStorage);
  const scriptPath = path.join(dir, "app.js");
  const source = fs.existsSync(scriptPath) ? fs.readFileSync(scriptPath, "utf8") : "";
  const ctx = vm.createContext({
    window,
    document,
    localStorage,
    console,
  });
  ctx.globalThis = ctx;
  if (source.trim()) {
    try {
      vm.runInContext(source, ctx, { filename: "app.js" });
    } catch (err) {
      return { document, window, error: String(err) };
    }
  }
  // Fire DOMContentLoaded-style boot if the app defined it.
  if (typeof ctx.window.init === "function") ctx.window.init();
  return { document, window, error: null };
}

function checks(title, storageKey) {
  const out = [];
  const storeA = makeStorage();
  let boot = loadApp(appRoot, storeA);
  const d = () => boot.document;

  const h1 = d().getElementById("title") || d().querySelector("h1#title") || d().querySelector("h1");
  const titleOk = !!(h1 && String(h1.textContent).includes(title));
  out.push({ id: "title", ok: titleOk, detail: h1 ? h1.textContent : "no heading" });

  const input = d().getElementById("item-text");
  const add = d().getElementById("add-item");
  const list = d().getElementById("item-list");
  let addOk = false;
  if (input && add && list && !boot.error) {
    input.value = "wick oil";
    add.click();
    const items = list.querySelectorAll("li");
    addOk = items.some((li) => String(li.textContent).includes("wick oil"));
  }
  out.push({ id: "add-item", ok: addOk, detail: boot.error || (addOk ? "added" : "add failed") });

  const raw = storeA.getItem(storageKey);
  let persistOk = false;
  if (raw) {
    const storeB = makeStorage();
    storeB.setItem(storageKey, raw);
    const reload = loadApp(appRoot, storeB);
    const list2 = reload.document.getElementById("item-list");
    persistOk = !!(list2 && list2.querySelectorAll("li").some((li) => String(li.textContent).includes("wick oil")));
  }
  out.push({ id: "persist", ok: persistOk, detail: persistOk ? "reloaded" : `storage=${raw}` });

  // Mark complete on a fresh boot with one item already in storage.
  const storeC = makeStorage();
  storeC.setItem(storageKey, raw || JSON.stringify([{ text: "wick oil", done: false }]));
  const bootC = loadApp(appRoot, storeC);
  let completeOk = false;
  const listC = bootC.document.getElementById("item-list");
  if (listC) {
    const li = listC.querySelectorAll("li")[0];
    const btn = li && (li.querySelector("[data-complete]") || li.querySelector("button"));
    if (btn) btn.click();
    const listAfter = bootC.document.getElementById("item-list");
    const li2 = listAfter && listAfter.querySelectorAll("li")[0];
    completeOk = !!(li2 && (li2.classList.contains("done") || /\bdone\b/i.test(li2.className)));
  }
  out.push({ id: "complete", ok: completeOk, detail: completeOk ? "done" : "no complete control" });

  const storeD = makeStorage();
  storeD.setItem(storageKey, JSON.stringify([{ text: "wick oil", done: true }, { text: "ribbon", done: false }]));
  const bootD = loadApp(appRoot, storeD);
  let filterOk = false;
  const active = bootD.document.getElementById("filter-active");
  const done = bootD.document.getElementById("filter-done");
  const all = bootD.document.getElementById("filter-all");
  const listD = bootD.document.getElementById("item-list");
  if (active && done && all && listD) {
    active.click();
    const onlyActive = listD.querySelectorAll("li").filter((li) => li.attrs && li.attrs["data-hidden"] !== "true").length
      || listD.querySelectorAll("li").filter((li) => !/none/i.test(li.attrs.style || "") && li.parent).length;
    // Count visible: not display none and not hidden attribute.
    const visible = (lst) =>
      lst.querySelectorAll("li").filter((li) => {
        const style = li.attrs.style || "";
        return !/display:\s*none/i.test(style) && li.attrs.hidden !== "true" && li.attrs["data-hidden"] !== "true";
      });
    const vActive = visible(listD);
    done.click();
    const vDone = visible(listD);
    all.click();
    const vAll = visible(listD);
    filterOk = vActive.length === 1 && vDone.length === 1 && vAll.length === 2;
    out.push({
      id: "filter",
      ok: filterOk,
      detail: `active=${vActive.length} done=${vDone.length} all=${vAll.length}`,
    });
  } else {
    out.push({ id: "filter", ok: false, detail: "missing filter controls" });
  }

  const passed = out.filter((c) => c.ok).length;
  return { passed, total: out.length, checks: out, notice: "FICTIONAL DATA. Invented for the B4 lab. No real personal data." };
}

const report = checks(expectedTitle, storageKey);
process.stdout.write(JSON.stringify(report, null, 2));
process.exit(0);
