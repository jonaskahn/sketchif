/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Every part in one list, also those in the smaller drawings. People look for one, go to it, and see at once what
 * stops without it. The same list stands beside the drawing while people read and while they edit. */
const List = (() => {
  "use strict";
  const MARKS = { stops: "s_stop", "works differently": "s_go", "not known": "s_ask" };
  const full = (value) => (typeof value === "string" ? { name: value } : value || {});

  /** One line for each group and part, in the order of the data: { kind, id, name, deep, path }. `path` leads
   *  through the smaller drawings. */
  function rows(data, source = data, path = [], deep = 0) {
    const out = [], groups = source.groups || {}, parts = Object.entries(source.parts || {}).map(([id, one]) => [id, full(one)]);
    const part = ([id, one], level) => {
      out.push({ kind: "part", id, name: one.name || id, more: one.kind || "", is: one.is || "work", deep: level, path: [...path, id].join("/"), holds: Boolean(one.inside) });
      const inner = one.inside && data.inner?.[one.inside];
      if (inner && path.length < 3) out.push(...rows(data, inner, [...path, id], level + 1));
    };
    const group = (id, level) => {
      out.push({ kind: "group", id, name: full(groups[id]).name || id, deep: level, path: [...path, id].join("/") });
      for (const one of parts) if (one[1].in === id) part(one, level + 1);
      for (const other of Object.keys(groups)) if (full(groups[other]).in === id) group(other, level + 1);
    };
    for (const id of Object.keys(groups)) if (!full(groups[id]).in) group(id, deep);
    for (const one of parts) if (!one[1].in) part(one, deep);
    return out;
  }
  /** What fits these words, with the groups around it. */
  function fits(all, text) {
    const words = text.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return all;
    const hit = (one) => one.kind === "part" && words.every((word) => `${one.name} ${one.more}`.toLowerCase().includes(word));
    return all.filter((one, n) => hit(one) || (one.kind === "group" && all.slice(n + 1).some((other, k, rest) => hit(other) && rest.slice(0, k + 1).every((mid) => mid.deep > one.deep))));
  }

  function start(app) {
    const { $, say, hooks } = app, box = $("parts"), list = $("parts-list"), find = $("find"), body = document.body, ed = () => (app.edit?.on ? app.edit : null);
    const make = (tag, props = {}, ...children) => { const { attributes = {}, ...rest } = props, node = Object.assign(document.createElement(tag), rest); for (const [name, value] of Object.entries(attributes)) if (value !== undefined) node.setAttribute(name, value); node.append(...children.filter(Boolean)); return node; };
    const openers = () => document.querySelectorAll("[data-opens=parts]");

    /** What the run that people see does without this part alone. */
    function fate(path) {
      const up = path.split("/").slice(0, -1).join("/"), place = app.places.get(up), id = app.drawing?.about().run, run = place?.runs.get(id) || place?.runs.values().next().value;
      return run ? Nest.walk(app.places, up, run, new Set([path])).result : "";
    }
    const mark = (kind) => {
      const svg = Wear.make("svg", { viewBox: "0 0 22 22", class: `mark ${kind.split(" ")[0]}`, "aria-hidden": "true" });
      svg.append(Wear.make("circle", { cx: 11, cy: 11, r: 8 }), kind === "stops" ? Wear.make("rect", { x: 8, y: 8, width: 6, height: 6 }) : kind === "works differently" ? Wear.make("path", { d: "M9 7.5l6 3.500-6 3.500z" }) : Wear.make("text", { x: 11, y: 14.8, "text-anchor": "middle", "font-size": 11, "font-weight": 700 }, say("unknown_sign")));
      return svg;
    };

    function draw() {
      if (box.hidden) return;
      const edit = ed(), data = edit ? edit.data : app.data, all = fits(rows(data), find.value), at = edit ? edit.path.join("/") : app.at, about = app.drawing?.about();
      const picked = new Set(edit ? [...edit.parts, ...edit.sel.groups].map((id) => [...edit.path, id].join("/")) : about?.chosen ? [[at, about.chosen].filter(Boolean).join("/")] : []);
      const held = list.contains(document.activeElement) ? document.activeElement.dataset.k : null;
      list.replaceChildren(...all.map((one) => {
        const row = make("div", { className: `row-${one.kind}` }), on = picked.has(one.path), off = !edit && app.off?.has(one.path), end = edit || one.kind === "group" ? "" : fate(one.path), said = MARKS[end] && say(MARKS[end]);
        row.style.setProperty("--deep", one.deep);
        row.classList.toggle("on", on); row.classList.toggle("is-off", Boolean(off));
        row.append(make("button", { type: "button", className: "go", onclick: () => go(one), attributes: { "data-k": `go ${one.path}`, "aria-current": on ? "true" : undefined } },
          one.kind === "part" && Buttons.sign(`role-${one.is}`), make("span", { textContent: say.whole(one.name) }), one.holds && Buttons.sign("inside")));
        if (said) { const sign = make("span", { className: "fate-of", attributes: { role: "img", "aria-label": said, "data-hint": said } }, mark(end)); row.append(sign); }
        if (!edit && one.kind === "part" && app.data.runs && Object.keys(app.data.runs).length) row.append(make("button", { type: "button", className: "switch", onclick: () => flip(one), attributes: { role: "switch", "aria-checked": String(!off), "aria-label": one.name, "data-hint": say(off ? "on_again" : "what_if"), "data-k": `off ${one.path}` } }, make("i")));
        return row;
      }), ...(all.length ? [] : [make("p", { textContent: say("no_part") })]));
      if (held) [...list.querySelectorAll("[data-k]")].find((one) => one.dataset.k === held)?.focus({ preventScroll: true });
    }

    async function go(one) {
      const way = one.path.split("/"), id = way.at(-1), up = way.slice(0, -1), edit = ed();
      if (edit) {
        if (up.join() !== edit.path.join()) edit.go(up);
        edit.tool = "select"; edit.pick(one.kind === "group" ? { groups: [id] } : { parts: [id] }); edit.draw(); return edit.reveal(edit.view.k < 0.6);
      }
      await app.visit(up.join("/"));
      app.drawing.see("map");
      if (one.kind === "group") return app.toGroup(id);
      app.drawing.choose(id); return app.near(id);
    }
    async function flip(one) {
      const way = one.path.split("/"), up = way.slice(0, -1).join("/");
      if (up !== app.at) await app.visit(up);
      app.drawing.toggle(way.at(-1)); draw();
    }

    function open(yes = box.hidden, focus = false) {
      const was = !box.hidden;
      if (yes !== was) app.keeping(() => { box.hidden = !yes; body.classList.toggle("listing", yes); });
      for (const one of openers()) { one.setAttribute("aria-expanded", String(yes)); one.setAttribute("aria-pressed", String(yes)); }
      if (yes) draw(); else find.value = "";
      if (yes && focus) find.focus();
      if (app.edit?.on) { if (!app.edit.free) app.edit.fit(true); app.edit.draw(); }
    }
    app.openList = open; app.listed = () => !box.hidden; app.drawList = draw;
    addEventListener("click", (event) => { if (event.target.closest("[data-opens=parts]")) open(); });
    find.addEventListener("input", draw);
    find.addEventListener("keydown", (event) => {
      event.stopPropagation();
      if (event.key === "Escape") { event.preventDefault(); open(false); return; }
      if (event.key === "ArrowDown") { event.preventDefault(); list.querySelector(".row-part .go")?.focus(); }
      if (event.key === "Enter") { event.preventDefault(); const first = fits(rows(ed()?.data || app.data), find.value).find((one) => one.kind === "part"); if (first) go(first); }
    });
    list.addEventListener("keydown", (event) => {
      const by = { ArrowDown: 1, ArrowUp: -1 }[event.key];
      if (event.key === "Escape") { event.stopPropagation(); return open(false); }
      if (!by) return undefined;
      const all = [...list.querySelectorAll(".go")], n = all.indexOf(document.activeElement.closest("[class^=row-]")?.querySelector(".go"));
      event.preventDefault(); event.stopPropagation();
      return n + by < 0 ? find.focus() : all[Math.min(all.length - 1, n + by)]?.focus();
    });
    box.querySelector(".x").addEventListener("click", () => open(false));
    const told = hooks.picked;
    hooks.picked = (...all) => { told(...all); draw(); };
  }

  return { start, rows, fits };
})();
if (typeof module === "object") module.exports = List;
