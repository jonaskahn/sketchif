/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Put a look on a drawing that already has its places. No part ever moves because of a look, and
 * it can happen again and again on the same drawing. Colours are variables, so day and night need
 * no new shapes. */
const Wear = (() => {
  "use strict";
  const SVG = "http://www.w3.org/2000/svg", SIDED = Rules.strips;
  /** The icons belong to the drawing and not to one look, so every look can use them. */
  let icons = {}, packs = {};
  const use = (look) => { icons = look?.icons || {}; packs = look?.packs || {}; };
  const packOf = (name) => name.split("/").slice(0, -1).join("/");
  /** The notices of the packs that these parts take their icons from, for a file that carries them. The twin of `notes` in `pack.py`. */
  function notes(shown, all = packs) {
    const used = new Set(shown.filter(Boolean).map(packOf));
    return Object.entries(all).filter(([id]) => used.has(id)).map(([, one]) => `Icons: ${one.name}, ${one.licence}, from ${one.from}\n${one.notice || ""}`.trim()).join("\n\n");
  }

  const make = (tag, attributes, words) => {
    const node = document.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (words !== undefined) node.textContent = words;
    return node;
  };
  const num = (node, name) => Number(node.getAttribute(name));
  /** Where a box is in its own group. */
  const near = (box) => (box.dataset.at ? JSON.parse(box.dataset.at) : { x: num(box, "x"), y: num(box, "y"), w: num(box, "width"), h: num(box, "height") });
  /** Where a box is in the drawing. The heads of the steps are a little bigger than on the map. */
  const frame = (box) => {
    const b = near(box), k = Number(box.closest("[data-scale]")?.dataset.scale || 1);
    return k === 1 ? b : { x: b.x * k, y: b.y * k, w: b.w * k, h: b.h * k };
  };
  /** The way along the edge of a part, in whatever shape the look has for it. */
  const outline = (g) => {
    const box = g.querySelector(".box"), whole = [...g.querySelectorAll(".edge, .box")].map((node) => node.getAttribute("d")).find((d) => /^M[^M]*Z$/i.test(d || ""));
    return whole || Shapes.outline(near(box), num(box, "rx"));
  };
  /** Shapes that come as text, as nodes. */
  const nodes = (markup) => { const box = make("g", {}); box.innerHTML = markup; return [...box.childNodes]; };
  const set = (node, values) => { for (const [name, value] of Object.entries(values)) { if (value === null) node.removeAttribute(name); else node.setAttribute(name, value); } };
  /** What a node had before the first look, so that every look starts from the same place. */
  const first = (node, name) => {
    const key = `data-own-${name.split("-").at(-1)}`;
    if (!node.hasAttribute(key)) node.setAttribute(key, node.getAttribute(name) || "");
    return node.getAttribute(key);
  };
  const base = (t) => Number(t.dataset.size ??= t.getAttribute("font-size"));

  let pen = null;
  const wide = (words, size, weight, font) => { pen ??= document.createElement("canvas").getContext("2d"); pen.font = `${weight} ${size}px ${font}`; return pen.measureText(words).width; };

  const inkOf = (look, count) => {
    const names = [...Rules.colours, "pale", "on", "alarm", "soft", "case", "tip"];
    for (let n = 0; n < count; n += 1) names.push(`zone${n}`, `tile${n}`, `soft${n}`);
    look.fills.forEach((_, n) => names.push(`fill${n}`, `word${n}`, `hush${n}`));
    return Object.fromEntries(names.map((name) => [name, `var(--${name})`]));
  };
  /** The full form of a part, as the shapes need it. */
  const whole = (source, id) => {
    const own = source.parts[id], about = typeof own === "string" ? { name: own } : own || {};
    return { id, name: about.name || id, kind: about.kind, facts: about.facts, mark: about.is || "work", outside: Boolean(about.outside), group: about.in ?? null, icon: about.icon, icons: about.icons, colour: about.colour };
  };
  /** What a number at the right and the reasons at the bottom take from the box: [wide, high]. */
  const taken = (g) => (g.dataset.taken || "0 0").split(" ").map(Number);
  const tailed = (about, look) => about.mark === "queue" && !about.outside && SIDED.includes(look.side);
  const barred = (about, look) => about.mark === "screen" && !about.outside && SIDED.includes(look.side);
  const nameFont = (look) => (look.font.names === "title" ? look.font.title : look.font.text);

  /** Put a look on one SVG. */
  function wear(svg, given, source, say = {}) {
    Mirror.back(svg);
    const look = { ...given, icons }, view = svg.parentNode.dataset.view, order = { parts: Object.keys(source.parts), groups: Object.keys(source.groups || {}) };
    const all = { svg, look, source, say, order, view, ink: inkOf(look, Math.max(3, order.groups.length)) };
    svg.querySelectorAll(".extra:not(.legend *)").forEach((node) => node.remove());
    svg.setAttribute("font-family", look.font.text);
    title(svg, look);
    svg.querySelector(".credit text").textContent = credits(look, source, [...svg.querySelectorAll(".part")].map((g) => g.dataset.part));
    paper(svg, look);
    roles(svg, all);
    grounds(all);
    for (const g of svg.querySelectorAll(".link")) link(g, all);
    for (const g of svg.querySelectorAll(".bridge")) bridge(g, look);
    const own = Views.of(view);
    if (own.row) for (const row of svg.querySelectorAll(".row")) own.row(row, all);
    fit(all);
    for (const g of svg.querySelectorAll(".part")) part(g, all);
    stamps(svg, look);
    for (const g of svg.querySelectorAll(".label:not(:has(.nums))")) {
      const own = [...g.querySelectorAll(".num")], at = (node) => num(node.querySelector("text"), "x");
      if (!own.length) continue;
      const nums = make("g", { class: "nums" }), back = g.querySelector("rect");
      own[0].before(nums); nums.append(...own);
      g.style.setProperty("--aside", `${num(back, "x") + num(back, "width") / 2 - (at(own[0]) + at(own.at(-1))) / 2}px`);
    }
    if (view === "map") plates(all);
    Mirror.there(svg);
  }

  /* ---------- the picture around the parts ---------- */

  /** The title of a saved picture. Big letters need more room, so the picture grows upwards. */
  function title(svg, look) {
    const g = svg.querySelector("g.title"), [left, was, across, high] = svg.dataset.full.split(" ").map(Number), low = was + high, top = Number(g.dataset.y);
    const big = look.font.size || 26, weight = look.font.weight || 700, tall = (big * 31) / 26, tile = big < 34 ? (44 * big) / 26 : 60, broad = logoWidth(look, tile), aside = broad && broad + 16, room = across - 72 - aside;
    const lines = (words, size, bold, font) => Lines.wrap(words, room, (line) => wide(line, size, bold, font));
    const names = lines(g.dataset.name, big, weight, look.font.title), asks = g.dataset.ask ? lines(g.dataset.ask, 15, 400, look.font.text) : [];
    const above = Math.round(36 + Math.max(tile, tall * names.length + 21 * asks.length) - 6 + (big > 26 ? 14 : 0)), x = left + 36, y = top - above + 36;
    g.innerHTML = bigSign(look, x, y, tile, broad)
      + names.map((line, i) => Shapes.text(x + aside, y + tall * (0.72 + i), big, weight, "var(--ink)", line, "start", look.font.title)).join("")
      + asks.map((line, i) => Shapes.text(x + aside, y + tall * names.length + 13 + 21 * i, 15, 400, "var(--quiet)", line)).join("");
    svg.dataset.full = [left, top - above, across, low - top + above].join(" ");
    set(svg.querySelector("rect.page"), { x: left, y: top - above, width: across, height: low - top + above });
  }
  const logoOf = (look) => icons[look.sign.icon]?.copy || "";
  /** A wide logo is less high than a square one, and takes more room before the title. */
  const logoWidth = (look, size) => {
    if (!look.sign.icon && !look.sign.length) return 0;
    const own = icons[look.sign.icon]?.wide || 1; return own > 1.5 ? Math.round(size * 0.55 * Math.min(6, own)) : size; };
  /** A shape of the sign is filled. With a width it's a drawn line. */
  const asDrawn = (colour, wide) => (wide ? { fill: "none", stroke: colour, "stroke-width": Number(wide), "stroke-linecap": "round", "stroke-linejoin": "round" } : { fill: colour });
  function bigSign(look, x, y, size, broad) {
    if (!broad) return "";
    if (!look.sign.icon) return `<g class="sign" transform="translate(${x} ${y}) scale(${(size / 48).toFixed(4)})">${look.sign.map(([colour, d, wide]) => `<path d="${Shapes.safe(d)}" ${Object.entries(asDrawn(`var(--${colour})`, wide)).map(([name, value]) => `${name}="${value}"`).join(" ")}/>`).join("")}</g>`;
    const high = broad > size ? size * 0.55 : size;
    return `<image class="sign" x="${x}" y="${y + (size - high) / 2}" width="${broad}" height="${high}" href="${Shapes.safe(logoOf(look))}"/>`;
  }
  /** The sign on a 48 by 48 grid, or the logo. `flip` swaps two colours, for a dark head. */
  const sign = (look, flip = {}, value = (name) => `var(--${name})`, broad = 48) => (look.sign.icon
    ? [make("image", { width: broad, height: 48, href: logoOf(look) })]
    : look.sign.map(([colour, d, wide]) => make("path", { d, ...asDrawn(value(flip[colour] || colour), wide) })));

  function paper(svg, look) {
    if (!look.paper) return;
    const page = svg.querySelector("rect.page"), { x, y, w, h } = frame(page), { size, path, wide: thick } = look.paper;
    const id = `paper-${svg.parentNode.dataset.view}-${svg.parentNode.dataset.run || ""}`, defs = make("defs", { class: "extra" });
    const pattern = make("pattern", { id, width: size, height: size, patternUnits: "userSpaceOnUse" });
    pattern.append(make("path", { d: path, fill: "none", stroke: "var(--paper)", "stroke-width": thick, "stroke-linecap": "round" }));
    defs.append(pattern);
    page.before(defs);
    page.after(make("rect", { class: "extra paper", x, y, width: w, height: h, fill: `url(#${id})`, "pointer-events": "none" }));
  }

  /** The legend names the shapes that this look draws, and hides the others. */
  function roles(svg, { look, source, ink }) {
    const now = Shapes.told(Object.keys(source.parts).map((id) => whole(source, id)), look);
    for (const g of svg.querySelectorAll(".legend .role")) {
      const { role } = g.dataset, [x, y] = g.dataset.at.split(" ").map(Number), words = g.querySelector("text");
      set(g, { display: now[role] ? null : "none" });
      while (words.previousSibling) words.previousSibling.remove();
      if (now[role]) words.before(...nodes(Shapes.small(role, now[role], x, y, look, ink)));
    }
  }

  /** Groups, rows and lanes: a colour, a line or nothing. */
  function grounds({ svg, look, source, view, ink }) {
    const flat = look.ground !== "fill", lined = ["line", "dash"].includes(look.ground), zones = look.zones.length > 0;
    const rule = (d) => nodes(`<path class="extra" fill="none"${Shapes.rule(look)} d="${d}"/>`)[0];
    // A patch that hides a line looks like the ground under it.
    for (const rect of svg.querySelectorAll(".group > rect:first-child, .label > rect, .bridge > rect, .row > .patch")) {
      const own = first(rect, "fill");
      if (/^var\(--zone\d*\)$/.test(own)) rect.setAttribute("fill", flat ? "var(--page)" : own);
    }
    for (const g of svg.querySelectorAll(".group")) {
      const [back, square] = g.querySelectorAll("rect"), n = !flat && /zone(\d+)/.exec(back.dataset.ownFill)?.[1], tone = !zones ? "var(--ink)" : n ? `var(--say${n % 6})` : "var(--say)";
      set(back, look.outline ? { stroke: "var(--rim)", "stroke-width": 1.5, "stroke-dasharray": null } : { stroke: lined ? "var(--rim)" : "none", "stroke-width": 1.25, "stroke-dasharray": look.ground === "dash" ? "3 5" : null, "stroke-linecap": "round" });
      set(back, { rx: Math.round(look.corner * 1.4) });
      set(square, { rx: Math.min(5.5, look.corner / 4), fill: tone });
      set(g.querySelector("text"), { fill: tone, "font-family": look.font.title });
    }
    Views.of(view).ground?.({ svg, look, source, ink, flat, lined, zones, rule });
  }
  /** The rows of the steps: every second one on a colour, or a line between them. */
  function bands({ svg, flat, lined, rule }) {
    svg.querySelectorAll(".band").forEach((band) => band.setAttribute("fill", flat ? "none" : "var(--zone)"));
    if (lined) for (const press of svg.querySelectorAll(".row > .press")) { const b = frame(press); press.closest(".row").before(rule(`M0 ${b.y + b.h}H${b.w}`)); }
  }
  /** The lanes with their heads, and the arrows from step to step. */
  function lanes({ svg, look, flat, lined, zones, rule }) {
    svg.querySelectorAll("rect.lane").forEach((lane, n) => {
      const b = frame(lane), own = first(lane, "fill");
      lane.setAttribute("fill", flat ? "var(--page)" : zones ? `var(--lane${n % 6})` : own);
      if (n && lined) lane.after(rule(`M${b.x} 0V${b.h}`));
    });
    // The heads that stay in sight are copies of the lanes.
    svg.querySelectorAll(".stuck.copy").forEach((copy, n) => copy.setAttribute("fill", svg.querySelectorAll("rect.lane")[n].getAttribute("fill")));
    for (const words of svg.querySelectorAll(".lane-name")) if (first(words, "fill") !== "var(--alarm)") words.setAttribute("fill", zones && !flat ? `var(--say${words.dataset.lane % 6})` : "var(--ink)");
    const line = zones ? "var(--say0)" : "var(--line)";
    svg.querySelectorAll(".lane-top").forEach((node) => node.setAttribute("stroke", zones ? "none" : "var(--rim)"));
    svg.querySelectorAll(".lane-frame").forEach((node) => node.setAttribute("stroke", zones || !["fill", "line"].includes(look.ground) ? "none" : "var(--rim)"));
    svg.querySelectorAll(".then").forEach((node) => set(node, { stroke: line, "stroke-width": Math.max(1, look.line), d: turned(first(node, "d"), look) }));
    svg.querySelectorAll(".then-head").forEach((node) => node.setAttribute("fill", line));
  }
  /** The arrow to the next step, with the bend of the look. Each corner is the middle of a curve. */
  function turned(own, look) {
    const two = "([-\\d.]+) ([-\\d.]+)", at = (pattern) => [...own.matchAll(new RegExp(pattern, "g"))].map((found) => found.slice(1).map(Number));
    return Shapes.bent([...at(`M${two}`), ...at(`Q${two}`), at(`L${two}$`).at(-1)], Math.min(look.bend, 16));
  }

  /* ---------- arrows ---------- */

  /** The dark edge of a bright line, and the light middle of a rail. */
  function around(line, d, thick, look, rail, dash) {
    let edge = line.parentNode.querySelector(".case");
    if (!edge) { edge = make("path", { class: "case", fill: "none", stroke: "var(--case)" }); line.before(edge); }
    set(edge, { d, "stroke-width": Shapes.g(thick + 3), "stroke-dasharray": rail || !dash ? null : dash });
    if (rail) line.after(make("path", { class: "extra inner", d, fill: "none", stroke: "var(--page)", "stroke-width": Shapes.g(thick * 0.28), ...(dash ? { "stroke-dasharray": dash } : {}) }));
    line.parentNode.style.setProperty("--now", Math.max(3, thick).toFixed(1));
  }

  /** One arrow of the map, with the lines and the heads of this look. */
  function link(g, { svg, look }) {
    const main = g.classList.contains("main"), rail = main && look.run === "rail", [line, head, tail] = [".line", ".head", ".tail"].map((name) => g.querySelector(name));
    const way = g.dataset.way.split(" ").map((point) => point.split(",").map(Number)), [from, to] = g.dataset.link.split(" #")[0].split(" > ");
    way[0][1] += hidden(svg, look, from, way[0], way[1]);
    way.at(-1)[1] += hidden(svg, look, to, way.at(-1), way.at(-2));
    const now = Shapes.arrow(way, look, main, Boolean(tail)), dash = first(line, "stroke-dasharray");
    set(line, { d: now.way, "stroke-width": Shapes.g(now.wide), "stroke-dasharray": rail || !dash ? null : dash });
    const stroke = main ? "var(--tip)" : "var(--line)";
    set(head, { d: now.head, stroke });
    if (tail) set(tail, { d: now.tail, stroke });
    for (const name of ["out", "into"]) { const stub = g.querySelector(`.${name}`); if (stub) set(stub, { d: now[name], "stroke-width": Shapes.g(now.thin) }); }
    around(line, now.way, now.wide, look, rail, dash);
  }
  /** The darker side of a box hides what comes from below. So there an arrow ends under it. */
  function hidden(svg, look, id, tip, before) {
    const box = svg.querySelector(`[data-part="${id}"] .box`), b = frame(box);
    return Shapes.hidden(look.edge, box.hasAttribute("stroke-dasharray"), b.y + b.h, tip[1], before[1]);
  }
  /** Where two arrows cross, a small piece of the upper one covers the other. */
  function bridge(g, look) {
    const main = g.classList.contains("main"), line = g.querySelector(".line"), { wide: thick } = Shapes.arrow([[0, 0], [99, 0]], look, main, false), gap = thick / 2 + 4, upright = line.getAttribute("d").includes("V");
    const [patch] = [...g.querySelectorAll("rect")].map(frame), middle = upright ? patch.x + patch.w / 2 : patch.y + patch.h / 2;
    for (const rect of g.querySelectorAll("rect")) set(rect, upright ? { x: middle - gap, width: 2 * gap } : { y: middle - gap, height: 2 * gap });
    set(line, { "stroke-width": Shapes.g(thick) });
    around(line, line.getAttribute("d"), thick, look, main && look.run === "rail", "");
  }
  /** The arrow of one step below the parts. */
  function step(row, { look }) {
    const line = row.querySelector("path.line"), head = row.querySelector("path.head");
    if (!line) return;
    const [a, y, end] = /^M([-\d.]+) ([-\d.]+)H([-\d.]+)$/.exec(first(line, "d")).slice(1).map(Number), tip = Number(/^M([-\d.]+)/.exec(first(head, "d"))[1]);
    const way = Math.sign(tip - end), rail = look.run === "rail", far = (Math.abs(tip - end) < 12 ? 9 : 15) * (rail ? 1.4 : 1) * look.head * Math.max(1, look.line / 2);
    const thick = Math.max(1, look.line) * 1.75 * (rail ? Shapes.RAIL : 1), d = `M${a} ${y}H${Shapes.g(tip - far * way)}`, dash = first(line, "stroke-dasharray");
    set(line, { d, "stroke-width": Shapes.g(thick), "stroke-dasharray": rail || !dash ? null : dash });
    set(head, { d: `M${tip} ${y}l${Shapes.g(-far * way)} ${Shapes.g(-far * 0.57)}v${Shapes.g(far * 1.14)}Z`, stroke: "var(--tip)" });
    around(line, d, thick, look, rail, dash);
  }

  /** The number of a step stands in a circle or in a square. */
  function stamps(svg, look) {
    // On a card of its own colour, the number needs no dark edge.
    const own = Shapes.spread(look).length && Views.of(svg.parentNode.dataset.view).coloured, ink = { signal: "var(--signal)", case: own ? "" : "var(--case)" };
    for (const g of svg.querySelectorAll(".num, .row")) {
      const words = [...g.querySelectorAll(":scope > text")].find((t) => t.getAttribute("fill") === "var(--on)");
      if (!words) continue;
      const [now] = nodes(Shapes.stamp(num(words, "x"), num(words, "y") - 4.3, g.matches(".num") ? 10 : 11, look, ink));
      now.classList.add("stamp");
      words.previousElementSibling.replaceWith(now);
    }
  }

  /** The card of one step in a lane. */
  function card(row, { look, ink }) {
    const press = row.querySelector(".press"), b = frame(press), n = row.dataset.lane % (Shapes.spread(look).length || 1), word = `var(--word${n})`;
    const own = Shapes.spread(look).length ? { ...ink, box: `var(--fill${n})`, ink: word, quiet: `var(--hush${n})`, alarm: word } : ink, edge = row.dataset.slow ? own.alarm : own.ink;
    let [under, over] = Shapes.frame(b, look.corner, own.box, edge, look, undefined, "", "card");
    if (look.edge === "block") under = Shapes.block(b, look.corner, edge, look.shape) + under;
    else if (look.edge === "double") over = Shapes.second(b, look.corner, 0, own.rim, look.shape);
    while (press.previousElementSibling) press.previousElementSibling.remove();
    press.before(...nodes(under + over));
    press.setAttribute("rx", look.corner);
    const tones = { "var(--ink)": own.ink, "var(--quiet)": own.quiet, "var(--alarm)": own.alarm };
    for (const t of row.querySelectorAll(":scope > text")) t.setAttribute("fill", tones[first(t, "fill")] || t.dataset.ownFill);
  }

  /* ---------- parts ---------- */

  /** All words of one kind get a little smaller together, until the widest one has room. The
   * picture says the room of each one, and `fit.py` does the same with a table of fonts. */
  function fit({ svg, look, source }) {
    const all = [...svg.querySelectorAll("text[data-fit]")].filter((t) => !t.closest(".title, .extra")), least = new Map();
    for (const t of all) {
      const [kind, own] = t.dataset.fit.split(" "), g = t.parentNode.matches(".part") && t.parentNode;
      const room = g ? near(g.querySelector(".box")).w - taken(g)[0] - (look.side === "none" ? (taken(g)[0] ? 34 : 28) : 60 + (tailed(whole(source, g.dataset.part), look) ? 36 : 14)) : Number(own);
      const font = kind === "name" ? nameFont(look) : t.getAttribute("font-family") || look.font.text;
      least.set(kind, Math.min(least.get(kind) ?? 1, room / Math.max(1, wide(t.textContent, base(t), t.getAttribute("font-weight"), font))));
    }
    for (const t of all) t.setAttribute("font-size", Number((base(t) * least.get(t.dataset.fit.split(" ")[0])).toFixed(2)));
  }

  /** The box of a part in this look, and its words for three distances. */
  function part(g, { svg, look, source, say, order, view, ink }) {
    const b = near(g.querySelector(".box")), about = whole(source, g.dataset.part), n = order.groups.indexOf(about.group), own = Shapes.dressed(about, look, ink, order);
    const behind = view === "map" && n >= 0 ? svg.querySelector(`.group[data-group="${about.group}"] > rect`).getAttribute("fill") : "var(--page)";
    const words = [...g.querySelectorAll(":scope > text[data-fit]")];  // without the letters that stand for a logo
    for (const node of [...g.children]) if (!words.includes(node) && !node.matches(".fate, .badge, .tally, .reasons")) node.remove();
    words[0].before(...nodes(Shapes.body(about, n < 0 ? null : n, b, look, own, behind)));
    // Who asks a box where it is gets the same answer, whatever its shape is.
    const now = g.querySelector(".box");
    now.dataset.at = JSON.stringify(b);
    if (now.localName === "path") set(now, { x: b.x, y: b.y, width: b.w, height: b.h });
    const dark = Shapes.filled(about, look), tone = { strong: dark ? own.page : own.ink, quiet: dark ? own.pale : own.quiet };
    const up = about.mark === "screen" && !about.outside && !barred(about, look) ? Shapes.BAR / 2 : 0, [aside, below] = taken(g), area = { ...b, w: b.w - aside, h: b.h - below };
    // Without a sign the words stand in the middle, or on the left when a number stands beside them.
    const bare = look.side === "none" && !aside, left = b.x + (look.side === "none" ? 20 : 60);
    for (const t of words) {
      const open = first(t, "fill") === "var(--alarm)" && !dark, quiet = t.getAttribute("font-weight") === "400";
      set(t, { x: bare ? b.x + b.w / 2 : left, y: Number(first(t, "y")) - up, "text-anchor": bare ? "middle" : null, fill: quiet ? tone.quiet : open ? own.alarm : tone.strong });
      if (base(t) === 15) set(t, { "font-family": look.font.names === "title" ? look.font.title : null });
    }
    for (const t of g.querySelectorAll(".tally text, .reasons text")) {
      const own1 = first(t, "fill"), open = own1 === "var(--alarm)" && !dark;
      t.setAttribute("fill", open ? own.alarm : t.getAttribute("font-weight") === "400" && own1 !== "var(--alarm)" ? tone.quiet : tone.strong);
    }
    const number = g.querySelector(".tally text"), why = g.querySelector(".reasons");
    const sign = view === "map" && Causes.sign(Causes.open(source), about.id);
    if (sign) g.append(...nodes(Shapes.gate(...sign, b.x + b.w / 2, b.y + b.h, look, ink)));
    if (number) set(number, { x: b.x + b.w - 16 - (tailed(about, look) ? 22 : 0), y: Number(first(number, "y")) - up });
    if (why) {
      const line = why.querySelector("path"), wider = look.side === "none" ? 40 : 0;
      set(why, { transform: wider ? "translate(-40 0)" : null });
      set(line, { d: first(line, "d").replace(/[\d.]+$/, (end) => Number(end) + wider) });
    }
    if (view === "map") distances(g, area, { look, about, say, ...tone, bare, left });
  }

  /** From further away only the name stays, as big as the box allows. Close up, all facts are there. */
  function distances(g, b, { look, about, say, strong, quiet, bare, left }) {
    const own = [...g.querySelectorAll(":scope > text[data-fit]")], font = nameFont(look);
    own.forEach((t) => t.classList.add("plain-words"));
    const room = bare ? b.w - 28 : b.w - (left - b.x) - (look.edge === "double" ? 18 : 15) - (tailed(about, look) ? 28 : 0), top = barred(about, look) ? Shapes.BAR : 0, middle = b.y + top + (b.h - top) / 2;
    const x = bare ? b.x + b.w / 2 : left, side = bare ? { "text-anchor": "middle" } : {};

    const text = about.name.trim();
    const lines = wrap(text, 24, room, font), big = Math.min(24, ...lines.map((line) => (24 * room) / wide(line, 24, 700, font))), far = make("g", { class: "extra far-words" });
    lines.forEach((line, i) => far.append(make("text", { x, ...side, y: (middle + big * 0.36 + (i - (lines.length - 1) / 2) * big * 1.08).toFixed(1), "font-size": big.toFixed(1), "font-weight": 700, "font-family": font, fill: strong }, line)));

    const facts = Object.entries(about.facts || {}).map(([name, value]) => {
      const known = Array.isArray(value) ? value[0] : value;
      return [name, known === undefined || known === null || known === "" ? say.unknown || "not known" : String(known)];
    });
    const rows = [[text, 12, 700, strong, 13], ...(about.kind ? [[about.kind, 9, 400, quiet, 14]] : []), ...facts.map((fact) => [fact, 8.6, 600, strong, 11.5])];
    const near = make("g", { class: "extra near-words" });
    let y = middle - rows.reduce((sum, row) => sum + row[4], 0) / 2 - 3;
    for (const [line, px, weight, fill, tall] of rows) {
      y += tall;
      const pair = Array.isArray(line), said = pair ? line.join(" ") : line, now = Math.min(px, (px * room) / wide(said, px, weight, look.font.text));
      const t = make("text", { x, ...side, y: y.toFixed(1), "font-size": now.toFixed(2), "font-weight": weight, fill }, pair ? undefined : line);
      if (pair) t.append(make("tspan", { "font-weight": 400, fill: quiet }, `${line[0]} `), make("tspan", {}, line[1]));
      near.append(t);
    }
    g.append(far, near);
  }

  function wrap(text, size, room, font) {
    const all = Lines.pieces(text);
    if (all.length < 2 || wide(text, size, 700, font) <= room) return [text];
    let best = [text], least = Infinity;
    for (let i = 1; i < all.length; i += 1) {
      const pair = [all.slice(0, i), all.slice(i)].map(Lines.joined), widest = Math.max(...pair.map((line) => wide(line, size, 700, font)));
      if (widest < least) { least = widest; best = pair; }
    }
    return best;
  }

  /** The names that stay on the map from far away. They keep their size on the screen. */
  function plates({ svg, look, source }) {
    const all = make("g", { class: "extra plates", "pointer-events": "none" });
    const add = (name, b, big, halo, font, fill = "var(--ink)") => {
      const t = make("text", { x: b.x + b.w / 2, y: b.y + b.h / 2, "text-anchor": "middle", "dominant-baseline": "central", "font-weight": 700, "font-family": font, fill }, name);
      t.style.cssText = `--big:${big};--halo:${halo};--room:${Math.round((b.w * 0.94) / wide(name, 1, 700, font))}px`;
      all.append(t);
    };
    for (const g of svg.querySelectorAll(".group")) {
      const back = g.querySelector("rect"), words = g.querySelector("text");
      // On the upper edge, so that the boxes stay in sight.
      add(words.textContent, { ...frame(back), h: 0 }, 15, back.getAttribute("fill"), look.font.title, words.getAttribute("fill"));
    }
    for (const g of svg.querySelectorAll(".part")) {
      const about = whole(source, g.dataset.part), b = frame(g.querySelector(".box"));
      if (about.group === null) add(about.name, { ...b, x: b.x - b.w * 0.2, w: b.w * 1.4 }, 13, "var(--page)", look.font.text);
    }
    svg.append(all);
  }

  /** The words that the owners of the logos ask for. */
  function credits(look, source, shown = Object.keys(source.parts)) {
    const names = new Set([look.sign.icon, ...(look.logos === "real" ? shown.map((id) => source.parts[id]?.icon) : [])]);
    const worn = Object.keys(icons).filter((name) => names.has(name)), from = new Set(worn.map(packOf)), theirs = Object.entries(packs).filter(([id]) => from.has(id)).map(([, one]) => one);
    const said = [...worn.map((name) => icons[name]), ...theirs].map((one) => one.credit).filter(Boolean);
    return [...new Set(said)].join(" | ").replaceAll(/\.? \| /g, ". ");
  }

  Views.add("steps", { ground: bands, row: step });
  Views.add("lanes", { ground: lanes, row: card });

  /** One arrow that got another way while people pull a box. */
  function rerouted(g, svg, look) { for (const old of g.querySelectorAll(".extra")) old.remove(); link(g, { svg, look }); }

  return { wear, rerouted, whole, use, make, nodes, turned, frame, outline, sign, stamps, logoOf, logoWidth, credits, notes };
})();
if (typeof module === "object") module.exports = Wear;
