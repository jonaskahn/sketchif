/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Every view of every drawing again, after a change in the page. It writes what `page.py` writes: the
 * sheets with their names, what each map shows for the files, and the looks that people can choose. */
const Redraw = (() => {
  "use strict";
  const TABLES = [["steps", "runs", Steps], ["lanes", "runs", Lanes], ["process", "processes", Process], ["plan", "plans", Plan]];
  const MINE = /((?: id| for)="|url\(#)/g, NAMED = /aria-labelledby="(\S+) (\S+)"/;

  /** The views of one drawing: [{ view, item, name, svg }]. `id` is null for the big one. `old` has what only
   *  the script knows about a plan, by its id: the names of the rows in lines, and what the picture says. */
  function level(data, id = null, old = new Map()) {
    const drawing = Model.of(data, id), sheet = Sheet.fill(drawing, Sheet.boxes(drawing)), own = { icons: data.look?.icons || {}, groups: Object.keys(data.groups || {}).length };
    const sheets = [{ view: "map", item: null, svg: Paint.map(drawing, sheet, own) }];
    for (const [view, table, one] of TABLES) for (const [item, { name }] of table === "runs" ? drawing.runs : Object.entries(drawing.source[table] || {})) {
      if (view === "plan" && !old.has(item)) continue;
      sheets.push({ view, item, name: table === "runs" ? null : String(name || item), svg: one.paint(drawing, item, view === "plan" ? old.get(item) : own) });
    }
    if (id) for (const one of sheets) one.svg = one.svg.replace(MINE, `$1${id}--`).replace(NAMED, `aria-labelledby="${id}--$1 ${id}--$2"`);
    return { sheets, scene: Scene.of(drawing, sheet, data), drawing, sheet };
  }

  /** What the plans of these sheets say, so that they can be drawn again. */
  const planned = (divs) => new Map(divs.filter((div) => div.dataset.view === "plan").map((div) => [div.dataset.item, { words: Plan.wordsOf(div.querySelector("svg")), said: div.querySelector("desc").textContent }]));

  /** The sheets as they wait in the page. Only the map is open. */
  function divs(sheets) {
    return sheets.map(({ view, item, name, svg }) => {
      const div = document.createElement("div");
      div.dataset.view = view; div.hidden = view !== "map";
      if (item !== null && name === null) div.dataset.run = item;
      else if (item !== null) Object.assign(div.dataset, { item, name });
      div.innerHTML = svg;
      // The script turns a finished picture, and so does the page.
      if (say.rtl) Mirror.there(div.firstChild);
      return div;
    });
  }

  /** The looks that people can choose, as the script writes them. Every look runs with the icons of the drawing. */
  function looks(data) {
    const count = Object.keys(data.groups || {}).length, { rider, riders } = data.look || {}, moves = { ...(rider ? { rider } : {}), ...(riders ? { riders } : {}) };
    return [{ id: "#first", look: Skin.full(data.look, count) }, ...Object.entries(data.looks || {}).map(([id, look]) => ({ id, look: Skin.full({ ...moves, ...look }, count) }))];
  }

  return { level, planned, divs, looks, VIEWS: TABLES.map(([view]) => view) };
})();
if (typeof module === "object") module.exports = Redraw;
