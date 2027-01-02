/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The editor: the data as it is now, what is picked, which drawing is open, and the picture of it. The
 * hands are in `hands.js`, the actions in `keys.js`, the card in `editcard.js` and the steps in `rail.js`.
 * All of them talk to one object, `ed`. Every change goes through `ed.do`, so every change can be undone. */
const Edit = (() => {
  "use strict";
  const MOST = 200, NONE = () => ({ parts: [], groups: [], links: [], steps: [], door: null });
  const SIZES = { least: 0.2, most: 3, first: 1.1, read: 0.6 };
  const clamp = (n, low, high) => Math.min(high, Math.max(low, n)), full = (value) => (typeof value === "string" ? { name: value } : value || {});

  /** A node with what belongs to it. `a` is the name of an action, and `f` the name of a field. */
  function make(tag, props = {}, ...children) {
    const { attributes = {}, a, f, ...rest } = props, node = document.createElement(tag);
    for (const [name, value] of Object.entries(rest)) if (value !== undefined) node[name] = value;
    for (const [name, value] of Object.entries({ ...attributes, "data-a": a, "data-f": f })) if (value !== undefined && value !== null && value !== false) node.setAttribute(name, value);
    node.append(...children.flat().filter((one) => one !== null && one !== undefined && one !== false && one !== ""));
    return node;
  }
  /** Bring one tree of nodes to look like another one. What stays the same stays the same node, so a press
   *  that began on a button ends on it, and a field keeps its cursor. */
  function morph(old, next) {
    for (const { name } of [...old.attributes]) if (!next.hasAttribute(name) && name !== "style") old.removeAttribute(name);
    for (const { name, value } of next.attributes) if (old.getAttribute(name) !== value) old.setAttribute(name, value);
    if ("value" in next && old !== document.activeElement && old.value !== next.value) old.value = next.value;
    const now = [...old.childNodes], want = [...next.childNodes], same = (a, b) => a?.nodeType === b.nodeType && a.nodeName === b.nodeName && (a.nodeType !== 1 || (a.dataset?.a === b.dataset?.a && a.dataset?.f === b.dataset?.f && a.dataset?.k === b.dataset?.k));
    want.forEach((one, i) => {
      if (!same(now[i], one)) { const at = now.findIndex((other, n) => n > i && same(other, one)); if (at < 0) { old.insertBefore(one, now[i] || null); now.splice(i, 0, one); return; } const [found] = now.splice(at, 1); old.insertBefore(found, now[i]); now.splice(i, 0, found); }
      if (now[i].nodeType === 1) morph(now[i], one); else if (now[i].data !== one.data) now[i].data = one.data;
    });
    now.slice(want.length).forEach((one) => one.remove());
  }

  function start(app) {
    const { $, say } = app, box = $("editor"), coarse = matchMedia("(pointer: coarse)");
    if (!box) return;
    const canvas = make("div", { id: "canvas", attributes: { "data-view": "map" } }), past = [], next = [];
    let svg = null, dirty = true, worn = "", flying = 0, dressed = null;

    const ed = app.edit = {
      make, app, box, canvas, on: false,
      data: app.data, path: [], sel: NONE(), tool: "select", from: null, view: { x: 0, y: 0, k: 1 }, free: false,
      told: null, adding: false, goal: false, tab: "facts", sheet: "low", finger: coarse.matches, step: null, recording: false, opened: false,
      seen: null, over: "", actions: {}, fields: {}, panes: [],
      past, next,
    };

    /* ---------- the data ---------- */
    /** The drawing that is open, or an empty one: a box without a drawing inside has no data yet. */
    const at = (path, data = ed.data) => path.reduce((one, id) => one && data.inner?.[full(one.parts?.[id]).inside], data) || null;
    Object.defineProperties(ed, Object.getOwnPropertyDescriptors({
      full, at,
      get source() { return at(ed.path) || {}; },
      get up() { return at(ed.path.slice(0, -1)) || {}; },
      get id() { return ed.path.length ? full(ed.up.parts?.[ed.path.at(-1)]).inside || null : null; },
      part: (id, source = ed.source) => full(source.parts?.[id]), group: (id) => full(ed.source.groups?.[id]), link: (key, source = ed.source) => full(source.links?.[key]),
      ends: (key) => Change.LINK.exec(key).slice(1, 3),
      upOf: (id) => ed.group(id).in,
      family: (id) => [id, ...Object.keys(ed.source.groups || {}).filter((one) => ed.upOf(one) === id).flatMap(ed.family)],
      members: (id) => { const all = new Set(ed.family(id)); return Object.keys(ed.source.parts || {}).filter((one) => all.has(ed.part(one).in)); },
      /** What is picked, in one word. Several things are "many". */
      get kind() { const { parts, groups, links, door } = ed.sel, n = parts.length + groups.length; return door ? "door" : n > 1 ? "many" : parts.length ? "part" : groups.length ? "group" : links.length ? "link" : null; },
      /** Every picked part, also those in a picked group. */
      get parts() { return [...new Set([...ed.sel.parts, ...ed.sel.groups.flatMap(ed.members)])]; },
      /** The run that the line of steps shows: the first one, or the one that people chose. */
      get runId() { const all = Object.keys(ed.source.runs || {}); return ed.chosenRun === "" || all.includes(ed.chosenRun) ? ed.chosenRun || undefined : all[0]; },
      get steps() { return ed.seen?.drawing?.main?.steps || []; },
      get changed() { return ed.data !== ed.first; },
    }));

    /** Say something in the one quiet line. An action of `acts.js` says it with a key and its values. */
    ed.tell = (said, undo = false) => {
      const words = typeof said === "string" ? said : said && say.sentences([say(said.key, said), said.steps > 0 && say("edit_gone_steps", { n: said.steps }), said.lost > 0 && say("edit_nested_lost", { n: said.lost })]);
      ed.told = words ? { words, undo } : null;
    };
    const moment = () => ({ data: ed.data, path: [...ed.path], sel: ed.sel });
    /** Do one thing. `where` is for the drawing around: an arrow that comes in from outside belongs to it. */
    ed.do = (name, more = {}, { picked = ed.sel, path = ed.path, keep = false } = {}) => {
      const was = moment(), out = Acts.run(name, ed.data, path, picked, more);
      ed.tell(out.said, !out.no && Boolean(out.patch));
      if (out.no || !out.patch) { ed.draw(); return false; }
      past.push(was); if (past.length > MOST) past.shift();
      next.length = 0;
      ed.data = out.data; dirty = true;
      if (!keep) ed.sel = { ...NONE(), ...out.picked };
      const open = ed.seen ? Gaps.find(ed.seen.drawing).map(({ id, key }) => id + key) : [];
      after(); ed.draw();
      // The script refuses such a drawing. So say it now, and go on.
      const now = ed.seen ? Gaps.find(ed.seen.drawing).filter(({ id, key }) => !open.includes(id + key)) : [];
      if (now.length) { ed.told = { words: say.sentences([ed.told?.words, ed.gap(now[0])].filter(Boolean)), undo: true }; ed.draw(); }
      return true;
    };
    ed.gap = ({ id, key }) => say(key, { x: ed.seen.drawing.parts.get(id).name });
    /** What everybody has to know after a change: how many colours the groups need, the look, and the file. */
    function after() {
      const count = Math.max(3, ...[ed.data, ...Object.values(ed.data.inner || {})].map((one) => Object.keys(one.groups || {}).length));
      if (count !== app.count || ed.data.look !== dressed) { dressed = ed.data.look; app.count = count; app.restyle(ed.data); app.wear(); }
      app.newest = ed.data; app.changed?.();
    }
    /** What is picked and still there. */
    const left = (sel) => { const has = (table, ids) => ids.filter((id) => id in (ed.source[table] || {})); return { ...sel, parts: has("parts", sel.parts), groups: has("groups", sel.groups), links: has("links", sel.links), steps: [], door: sel.door && sel.door in (ed.up.links || {}) ? sel.door : null }; };
    function travel(from, to) {
      if (!from.length) return;
      const way = ed.path.join("/");
      to.push(moment());
      const old = from.pop();
      ed.data = old.data; ed.path = old.path; ed.told = null; ed.step = null; ed.opened = false; ed.adding = false; dirty = true;
      ed.sel = left(old.sel);
      after();
      if (way !== ed.path.join("/")) { paint(); ed.fit(true); }
      ed.draw();
    }
    ed.undo = () => travel(past, next);
    ed.redo = () => travel(next, past);

    /* ---------- what is picked, the tools and the levels ---------- */
    ed.pick = (sel = {}) => { ed.sel = { ...NONE(), ...sel }; if (!ed.kind) ed.adding = false; };
    /** Several parts. Every part of a group is that group, with all in it. */
    ed.pickParts = (ids) => {
      const mine = new Set(ids), whole = ids.length > 1 ? Object.keys(ed.source.groups || {}).filter((id) => { const all = ed.members(id); return all.length && all.every((one) => mine.has(one)); }) : [];
      const tops = whole.filter((id) => !whole.includes(ed.upOf(id))), taken = new Set(tops.flatMap(ed.members));
      ed.pick({ parts: [...mine].filter((id) => !taken.has(id)), groups: tops });
    };
    const HINT = { part: "edit_hint_part", arrow: "edit_hint_arrow", group: "edit_hint_group" };
    ed.use = (tool) => {
      ed.tool = tool; ed.from = null; ed.recording = false; ed.step = null; ed.opened = false; ed.adding = false; ed.goal = false; ed.menu = null;
      if (tool !== "select") ed.pick();
      ed.tell(HINT[tool] ? say(HINT[tool]) : null);
      dirty = true; ed.draw();
    };
    ed.go = (path, sel) => {
      const deeper = path.length > ed.path.length;
      ed.path = [...path]; ed.pick(sel); ed.step = null; ed.opened = false; ed.recording = false; ed.from = null; ed.menu = null; ed.goal = false; ed.told = null;
      if (ed.tool !== "steps") ed.tool = "select";
      dirty = true; paint(); ed.fit(true);
      const to = ed.view, k = deeper ? 0.9 : 1.1, { W, H } = ed.mode;
      ed.view = { k: to.k * k, x: W / 2 - (W / 2 - to.x) * k, y: H / 2 - (H / 2 - to.y) * k };
      fly(to); ed.draw();
    };
    ed.twins = () => { const [id] = ed.path.slice(-1), mine = id && ed.part(id, ed.up).inside; return mine ? Object.keys(ed.up.parts).filter((one) => one !== id && ed.part(one, ed.up).inside === mine) : []; };

    /* ---------- the room on the screen ---------- */
    Object.defineProperty(ed, "mode", { get() {
      const W = innerWidth || 1440, H = innerHeight || 900, thin = W < 820 && !(H < 500 && W > H * 1.2), short = H < 500, { finger } = ed;
      return { W, H, thin, short, finger, big: thin || finger, edge: finger && !thin && !short };
    } });
    /** People open the details once, and this browser remembers it. On a phone the sheet is always there. */
    const SHELF = "sketchif details";
    let details = false;
    try { details = localStorage.getItem(SHELF) === "1"; } catch { /* then they begin closed */ }
    Object.defineProperty(ed, "details", { get: () => details, set(yes) { details = yes; try { localStorage.setItem(SHELF, yes ? "1" : "0"); } catch { /* until the page closes */ } } });
    /** The card shows something: what is picked, or the step that people opened. */
    Object.defineProperty(ed, "carded", { get: () => (ed.tool === "select" && Boolean(ed.kind) && (details || ed.mode.thin)) || (ed.opened && ed.step !== null) });
    /** What of the screen nothing covers. */
    ed.room = (card = ed.carded) => {
      const { W, H, thin, short, big } = ed.mode, high = (name, otherwise) => box.querySelector(name)?.offsetHeight || otherwise, rail = ed.tool === "steps";
      const far = !thin && card ? (big ? 372 : 336) : 16, near = !thin && app.listed?.() ? 288 : 16;
      const bottom = thin ? (card ? high("#edit-card", 200) : rail ? high("#edit-rail", 150) : 78) : (rail ? high("#edit-rail", 88) : 0) + (short ? 8 : 56);
      return { left: say.rtl ? far : near, top: thin ? 64 : high(".edit-top", 53) + 16, right: W - (say.rtl ? near : far), bottom: H - bottom - 8 };
    };
    const around = (boxes) => Place.around(boxes);
    const everything = () => { const { boxes, borders, labels } = ed.seen?.sheet || {}; return boxes?.size ? around([...boxes.values(), ...borders.values(), ...labels.values()]) : null; };
    /** The view that shows this box in the free room. */
    function around2(one, { most = SIZES.first, air = 20, card } = {}) {
      const room = ed.room(card), w = room.right - room.left, h = room.bottom - room.top, k = clamp(Math.min(w / (one.w + 2 * air), h / (one.h + 2 * air)), SIZES.least, most);
      return { k, x: room.left + w / 2 - (one.x + one.w / 2) * k, y: room.top + h / 2 - (one.y + one.h / 2) * k };
    }
    ed.fit = (quick) => { const all = everything(), { W, H } = ed.mode, to = all ? around2(all, { card: false }) : { x: W / 2, y: H / 2, k: 1 }; ed.free = false; if (quick) { ed.view = to; look(); } else fly(to); };
    ed.zoom = (times, x = ed.mode.W / 2, y = ed.mode.H / 2, quick = false) => {
      const k = clamp(ed.view.k * times, SIZES.least, SIZES.most), { x: px, y: py } = ed.paper(x, y), to = { k, x: x - px * k, y: y - py * k };
      ed.free = true; if (quick) { ed.view = to; look(); } else fly(to);
    };
    ed.pan = (x, y) => { cancelAnimationFrame(flying); ed.free = true; ed.view = { ...ed.view, x, y }; look(); };
    ed.paper = (x, y) => ({ x: (x - ed.view.x) / ed.view.k, y: (y - ed.view.y) / ed.view.k });
    ed.screen = (x, y) => ({ x: x * ed.view.k + ed.view.x, y: y * ed.view.k + ed.view.y });
    /** The boxes that belong to what is picked, or to the step that is open. */
    ed.chosen = () => {
      const { sheet } = ed.seen || {}, one = ed.step === null ? null : ed.steps[ed.step];
      if (!sheet) return [];
      const ids = one ? one.needs : ed.sel.links.length ? ed.sel.links.flatMap(ed.ends) : ed.sel.parts;
      return [...ids.map((id) => sheet.boxes.get(id)), ...ed.sel.groups.map((id) => sheet.borders.get(id))].filter(Boolean);
    };
    /** The drawing stands still when people pick something. It moves only as far as it must when a card or an
     *  edge hides that, and comes closer only when nobody could read it. */
    ed.reveal = (near = false) => {
      const all = ed.chosen();
      if (!all.length) return;
      const one = around(all), { left, top, right, bottom } = ed.room(), a = ed.screen(one.x - 12, one.y - 12), z = ed.screen(one.right + 12, one.bottom + 12), { big } = ed.mode;
      if (near || (big && ed.view.k < SIZES.read)) { ed.free = true; return void fly(around2(one, { most: near ? 1.6 : 0.9, air: 48 })); }
      if (z.x - a.x > right - left || z.y - a.y > bottom - top) return;
      const dx = z.x > right ? right - z.x : a.x < left ? left - a.x : 0, dy = z.y > bottom ? bottom - z.y : a.y < top ? top - a.y : 0;
      if (dx || dy) { ed.free = true; fly({ ...ed.view, x: ed.view.x + dx, y: ed.view.y + dy }); }
    };
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    function fly(to) {
      cancelAnimationFrame(flying);
      const from = ed.view, begin = performance.now();
      if (calm.matches || document.hidden || Math.abs(from.x - to.x) + Math.abs(from.y - to.y) + 400 * Math.abs(from.k - to.k) < 1) { ed.view = to; return look(); }
      const turn = (time) => {
        const t = clamp((time - begin) / 220, 0, 1), e = 1 - (1 - t) ** 3;
        ed.view = { k: from.k + (to.k - from.k) * e, x: from.x + (to.x - from.x) * e, y: from.y + (to.y - from.y) * e };
        if (t < 1) flying = requestAnimationFrame(turn); else ed.view = to;
        look();
      };
      return turn(begin);
    }
    ed.still = () => { cancelAnimationFrame(flying); };

    /* ---------- the picture ---------- */
    const { nodes } = Wear;
    /** Show this part of the paper. */
    function look() {
      const { W, H } = ed.mode, { x, y, k } = ed.view;
      if (svg) { svg.setAttribute("viewBox", `${-x / k} ${-y / k} ${W / k} ${H / k}`); svg.classList.toggle("mid", k < 0.5); svg.style.setProperty("--k", k); }
      const much = box.querySelector("[data-a=fit] .much");
      if (much) much.textContent = say("zoom_now", { n: Math.round(k * 100) });
      if (ed.mode.big && ed.seen) ed.mark();  // the handles of a finger keep their size
      ed.placeQuick?.();
    }
    /** Draw the open drawing again, as it will be on the page. While people build, the run stays quiet. */
    function paint() {
      dirty = false; worn = "";
      const { data, id, source } = ed;
      if (!Object.keys(source.parts || {}).length) { canvas.replaceChildren(); svg = null; ed.seen = null; return; }
      const drawing = Model.of(firstRun(data, id), id), sheet = Sheet.fill(drawing, Sheet.boxes(drawing)), calmer = ed.tool === "steps" ? drawing : { ...drawing, numbers: new Map(), answers: new Set([...drawing.links.values()].filter((one) => one.answer).map((one) => one.key)), fates: new Map() };
      ed.seen = { drawing, sheet };
      canvas.innerHTML = Paint.map(calmer, sheet, { icons: data.look?.icons || {}, groups: Object.keys(data.groups || {}).length });
      svg = ed.svg = canvas.firstChild;
      if (say.rtl) Mirror.there(svg);
      for (const name of ["width", "height", "role", "aria-labelledby"]) svg.removeAttribute(name);
      wear(); extras(); look();
    }
    /** The map shows the numbers of the first run. So the run that people edit comes first here. */
    function firstRun(data, id) {
      const own = id ? data.inner[id] : data, now = ed.runId;
      if (ed.tool === "steps" && ed.chosenRun === "" && !now) { const bare = { ...own, runs: {} }; return id ? { ...data, inner: { ...data.inner, [id]: bare } } : bare; }
      if (ed.tool !== "steps" || !now || Object.keys(own.runs)[0] === now) return data;
      const mine = { ...own, runs: { [now]: own.runs[now], ...own.runs } };
      return id ? { ...data, inner: { ...data.inner, [id]: mine } } : mine;
    }
    function wear() { Wear.use(ed.data.look); Wear.wear(svg, app.look, { ...ed.source, look: { icons: ed.data.look?.icons } }, { unknown: say("unknown") }); }
    /** What only the editor has: signs on boxes that hold something, tags for what comes from outside, and
     *  more room around each arrow for a hand. */
    function extras() {
      const { drawing, sheet } = ed.seen, name = (id) => ed.part(id).name || id;
      for (const g of svg.querySelectorAll(".part")) {
        const id = g.dataset.part, { inside } = drawing.parts.get(id);
        button(g, say.list([name(id), ed.part(id).kind].filter(Boolean)));
        if (inside) { const one = sheet.boxes.get(id), sign = Wear.make("g", { class: "holds", "data-into": id, transform: `translate(${Mirror.end(one, 5)} ${one.bottom - 4})` }); sign.append(...app.sign()); g.append(sign); }
      }
      for (const g of svg.querySelectorAll(".group")) button(g, say("edit_group_x", { x: ed.group(g.dataset.group).name || g.dataset.group }));
      const hits = Wear.make("g", { class: "hits" });
      for (const [key, line] of sheet.lines) {
        const [from, to] = ed.ends(key), path = Wear.make("path", { "data-link": key, d: `M${line.map((point) => point.join(" ")).join("L")}`, fill: "none", stroke: "transparent" });
        button(path, say("edit_arrow_x", { a: name(from), b: name(to), x: ed.link(key).name || "" }));
        hits.append(path);
      }
      svg.querySelector(".labels").before(hits);
      if (ed.path.length) {
        const layer = Wear.make("g", { class: "doors" });
        for (const tag of tags()) { const g = Inside.tag(tag); g.dataset.door = tag.keys[0]; button(g, tag.words); layer.append(g); }
        svg.querySelector(".parts").before(layer);
      }
      svg.append(Wear.make("g", { class: "over" }));
      ed.mark();
    }
    const button = (node, words) => { node.setAttribute("tabindex", "0"); node.setAttribute("role", "button"); node.setAttribute("aria-label", words); };
    /** The arrows of the drawing around: where they come in and go out. */
    function tags() {
      const { drawing, sheet } = ed.seen, me = ed.path.at(-1), ends = drawing.main ? [drawing.main.steps[0].needs[0], drawing.main.steps.at(-1).needs.at(-1)] : [];
      return Scene.doors(drawing, sheet, ed.data).map((tag) => ({ ...tag, keys: Object.keys(ed.up.links || {}).filter((key) => {
        const [from, to] = ed.ends(key), into = to === me, { enters, leaves } = ed.link(key, ed.up), other = ed.part(into ? from : to, ed.up).name || (into ? from : to);
        return (into || from === me) && ((into ? enters || ends[0] : leaves || ends[1]) === tag.part) && ["from", "door_out", "door_both"].some((word) => say(word, { x: other }) === tag.words);
      }) })).filter((tag) => tag.keys.length);
    }

    /** What lies over the drawing: what is picked, the handles, and what the hands say in `ed.over`. */
    ed.mark = () => {
      if (!svg) return;
      const { sheet } = ed.seen, { sel } = ed, { k } = ed.view, big = ed.mode.big, ring = (one, by, round) => `<rect class="ring" x="${one.x - by}" y="${one.y - by}" width="${one.w + 2 * by}" height="${one.h + 2 * by}" rx="${round}"/>`;
      let out = "";
      for (const id of sel.groups) { const one = sheet.borders.get(id); if (one) out += ring(one, 0, 14); }
      for (const id of [...sel.parts, ed.from].filter(Boolean)) { const one = sheet.boxes.get(id); if (one) out += ring(one, 5, Math.min(24, (app.look.corner || 0) + 5)); }
      for (const key of [...sel.links]) { const line = sheet.lines.get(key); if (line) out += `<path class="lit-way" d="M${line.map((point) => point.join(" ")).join("L")}"/>`; }
      if (ed.kind === "part" && ed.tool === "select" && !ed.busy && (!big || k >= 0.8)) out += handles(sheet.boxes.get(sel.parts[0]), k, big);
      svg.querySelector(".over").replaceChildren(...nodes(out + ed.over));
      for (const g of svg.querySelectorAll("[data-door]")) g.classList.toggle("lit", g.dataset.door === sel.door);
      steps(); ed.placeQuick?.();
    };
    /** The open step is clear, and the rest goes back a little. */
    function steps() {
      const one = ed.tool === "steps" && ed.step !== null ? ed.steps[ed.step] : null, mine = one ? new Set(one.needs) : null;
      svg.classList.toggle("quiet", Boolean(one));
      for (const g of svg.querySelectorAll(".part")) g.classList.toggle("lit", Boolean(mine?.has(g.dataset.part)));
      for (const g of svg.querySelectorAll(".links > [data-link], .label")) g.classList.toggle("lit", Boolean(one && g.dataset.link === one.link));
    }
    const SIDES = ed.SIDES = { right: [1, 0], left: [-1, 0], down: [0, 1], up: [0, -1] };
    /** Four small dots. They become a plus when somebody points at them. A finger sees the plus at once. */
    function handles(one, k, big) {
      if (!one) return "";
      const size = big ? 1 / k : 1, far = (big ? 26 : 18) * size, r = big ? 11 * size : 10;
      return Object.entries(SIDES).map(([side, [dx, dy]]) => {
        const x = one.x + one.w / 2 + dx * (one.w / 2 + far), y = one.y + one.h / 2 + dy * (one.h / 2 + far), arm = r * 0.5;
        return `<g class="handle" data-handle="${side}" tabindex="0" role="button" aria-label="${say(`edit_new_${side}`)}"><circle class="reach" cx="${x}" cy="${y}" r="${(big ? 22 : 18) * size}"/><circle class="dot" cx="${x}" cy="${y}" r="4"/><g class="plus"><circle cx="${x}" cy="${y}" r="${r}"/><path d="M${x - arm} ${y}H${x + arm}M${x} ${y - arm}V${y + arm}" stroke-width="${1.8 * size}"/></g></g>`;
      }).join("");
    }

    /* ---------- while something moves ---------- */
    /** Only what moves is drawn again, so it follows the hand. On letting go, everything is. */
    ed.slide = (ids, dx, dy) => {
      const { drawing, sheet } = ed.seen, boxes = new Map(sheet.boxes), mine = new Set(ids);
      for (const id of ids) boxes.set(id, Place.shift(sheet.boxes.get(id), dx, dy));
      const now = Sheet.fill(drawing, boxes, { quick: true });
      for (const g of svg.querySelectorAll(".part")) if (mine.has(g.dataset.part)) g.setAttribute("transform", `translate(${dx} ${dy})`);
      for (const g of svg.querySelectorAll(".group")) {
        const was = sheet.borders.get(g.dataset.group), one = now.borders.get(g.dataset.group), [back] = g.children;
        g.setAttribute("transform", `translate(${one.x - was.x} ${one.y - was.y})`);
        back.setAttribute("width", one.w); back.setAttribute("height", one.h);
      }
      for (const g of svg.querySelectorAll(".links > .link")) {
        const line = now.lines.get(g.dataset.link), way = line?.map((point) => point.join(",")).join(" ");
        g.toggleAttribute("hidden", !line);
        if (line && g.dataset.way !== way) { g.dataset.way = way; Wear.rerouted(g, svg, app.look); }
      }
      for (const g of svg.querySelectorAll(".labels > .label")) {
        const was = sheet.labels.get(g.dataset.link), one = now.labels.get(g.dataset.link);
        g.toggleAttribute("hidden", !one);
        if (one) g.setAttribute("transform", `translate(${one.x - was.x} ${one.y - was.y})`);
      }
      svg.classList.add("sliding");
      ed.sliding = { dx, dy, sheet: now };
      return now;
    };
    /** Put everything back where it was. */
    ed.settle = () => { ed.sliding = null; dirty = true; };

    /* ---------- everything together ---------- */
    /** Every pane says what it shows now. Nobody else touches the page. */
    /** Put down what is picked, and close what stands over the drawing. */
    ed.clear = () => { ed.menu = null; ed.opened = false; ed.adding = false; ed.pick(); ed.draw(); };
    ed.draw = () => {
      if (!ed.on) return;
      // Somebody picked a thing, or opened a menu: the Theme card makes room.
      if (app.cardOpen?.() && (ed.carded || ed.menu)) return app.closeCard();
      const now = [ed.tool === "steps", ed.path.join("/")].join();
      if (dirty || now !== worn) { paint(); worn = now; }
      ed.actions = {}; ed.fields = {};
      for (const pane of ed.panes) pane();
      const { thin, short, big, edge, finger } = ed.mode;
      for (const [name, yes] of Object.entries({ thin, short, big, edge, finger, inside: ed.path.length > 0, carded: ed.carded, stepping: ed.tool === "steps", high: ed.sheet === "high", empty: !ed.seen })) box.classList.toggle(name, Boolean(yes));
      // On a phone, other things stand above the sheet or the line of steps.
      if (thin) box.style.setProperty("--under", `${(ed.carded ? box.querySelector("#edit-card") : ed.tool === "steps" ? box.querySelector("#edit-rail") : null)?.offsetHeight || (ed.carded ? 200 : ed.tool === "steps" ? 130 : 78)}px`);
      box.dataset.tool = ed.tool;
      document.body.classList.toggle("stepping", ed.tool === "steps");
      // The cards end above the line of steps.
      document.body.style.setProperty("--line-high", `${ed.tool === "steps" ? box.querySelector("#edit-rail")?.offsetHeight || 88 : 0}px`);
      box.classList.toggle("beside", Boolean(app.cardOpen?.()));
      ed.mark(); app.drawList?.();
    };
    /** The look is new: the same picture in other clothes. */
    ed.wear = () => { if (ed.on) { dirty = true; ed.draw(); } };
    /** Put these nodes into a pane, and keep the ones that are there already. */
    ed.put = (pane, ...children) => { const next = pane.cloneNode(false); next.append(...children.flat().filter(Boolean)); morph(pane, next); };
    /** A button. Its action has a name, and the newest one counts. */
    ed.press = (a, words, icon, action, { hint, key, pressed, off, className, only, attributes = {}, ...props } = {}) => {
      ed.actions[a] = action;
      const label = say.whole(words), more = key && !ed.finger ? `${hint || label} (${key})` : hint || label;
      return make("button", { type: "button", a, className, ...props, attributes: { "aria-label": only || more !== label ? label : undefined, "aria-pressed": pressed === undefined ? undefined : String(Boolean(pressed)), "aria-disabled": off ? "true" : undefined, "data-hint": only || hint || key ? more : undefined, ...attributes } },
        icon && Buttons.sign(icon), !only && make("span", { className: "word", textContent: label }));
    };
    box.addEventListener("click", (event) => { const one = event.target.closest("[data-a]"); if (one && one.getAttribute("aria-disabled") !== "true") ed.actions[one.dataset.a]?.(event); });
    box.addEventListener("change", (event) => { const one = event.target.closest("[data-f]"); if (one) ed.fields[one.dataset.f]?.(one.value.trim(), one); });

    /* ---------- in and out ---------- */
    ed.open = (path = app.at ? app.at.split("/") : []) => {
      app.drawing.halt?.(); app.closeCard?.();
      ed.data = ed.first = app.data; dressed = ed.data.look; past.length = next.length = 0;
      ed.on = true; ed.pick(); ed.tool = "select"; ed.told = null; ed.step = null; ed.adding = false;
      box.hidden = false; document.body.classList.add("editing");
      ed.path = path; dirty = true; paint(); ed.fit(true); ed.draw();
      if (ed.finger) ed.tell(say("edit_hint_first")); else canvas.focus({ preventScroll: true });
      ed.draw();
    };
    /** Back to reading. The page draws the views again that are not as before. */
    ed.close = () => {
      ed.shut?.();
      ed.on = false; box.hidden = true; document.body.classList.remove("editing", "stepping"); document.body.style.removeProperty("--line-high"); ed.still();
      app.closeCard?.();
      const path = ed.path.filter((_, n) => at(ed.path.slice(0, n + 1))).join("/");
      app.drawList?.();
      if (ed.changed && $("unsaved")) $("unsaved").hidden = false;
      if (ed.changed) app.take(ed.data, path); else if (path !== app.at) app.visit(path);
      $("edit")?.focus();
    };
    app.told = () => { if (!ed.on) return; const { now, words } = app.saved(); if (["other", "refused", "failed", "left"].includes(now)) ed.tell(words); ed.draw(); };
    canvas.tabIndex = 0; canvas.setAttribute("role", "application"); canvas.setAttribute("aria-label", say("edit_canvas"));
    box.append(canvas);
    $("edit").addEventListener("click", () => ed.open());
    addEventListener("resize", () => { if (!ed.on) return; if (!ed.free) ed.fit(true); ed.draw(); });
    coarse.addEventListener?.("change", () => { ed.finger = coarse.matches; ed.draw(); });
    Keys.start(ed); EditCard.start(ed); Rail.start(ed); Hands.start(ed);
  }

  return { start, make, morph };
})();
if (typeof module === "object") module.exports = Edit;
