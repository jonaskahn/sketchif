/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A process as SVG, after somebody changed its runs in the page. The twin of `signs.py`. The symbols are those
 * of BPMN 2.0.2, `weave.js` says where they stand, and `flow.js` puts the look on them. */
const Process = (() => {
  "use strict";
  const { g } = Shapes, { box } = Place, { text, EDGE, WORDS } = Paint, { START, END, STEP, ASK, ALL, TASK_TEXT, TASK_LINE, WHO, WHO_LINE, WORD, WORD_LINE, SIGN_ROOM, HEAD_TEXT, HEAD_LINE, HEAD_ROOM, SIDE } = Weave;
  const ink = { ...Paint.ink, sign: Paint.ink.box }, look = Paint.bare();

  /** The process as SVG. `own` has what belongs to the whole page, as in `Paint.map`. */
  function paint(drawing, id) {
    const sheet = Weave.open(drawing, id), { flow } = sheet, wide = Math.max(sheet.wide, 420), steps = [...flow.nodes.values()].filter((node) => node.kind === STEP), [foot, low] = below(sheet, drawing, steps);
    const out = [...sheet.lanes.map((lane, n) => laneOf(lane, n, sheet)), ...sheet.pools.map((pool) => poolOf(pool, sheet)), ...[...sheet.lines.keys()].sort((a, b) => flow.arrows[a].main - flow.arrows[b].main).map((n) => arrow(n, sheet)), ...[...flow.nodes.values()].map((node) => symbol(node, sheet, drawing)), ...sheet.words.map((words) => said(words, sheet)), foot];
    const told = { name: flow.process.name, steps: steps.map((step, n) => ({ number: n + 1, say: step.say })) };
    return Steps.framed(drawing, told, box(-EDGE, -EDGE, Place.round(wide) + 2 * EDGE, Place.round(low) + 2 * EDGE), look, out.join(""), `process-${id}`, "process");
  }

  function laneOf(lane, n, sheet) {
    const lines = Text.wrap(lane.name, HEAD_TEXT, HEAD_ROOM), top = lane.y + (lane.h - HEAD_LINE * lines.length) / 2 + 14.5;
    return `<rect class="lane" x="0" y="${g(lane.y)}" width="${g(sheet.wide)}" height="${g(lane.h)}" fill="${n % 2 ? ink.page : ink.zone}"/>${lines.map((line, k) => text(SIDE, top + HEAD_LINE * k, HEAD_TEXT, 700, ink.ink, line, { fit: ["head", HEAD_ROOM] }).replace("<text", `<text class="lane-name" data-lane="${n}"`)).join("")}`;
  }
  /** The frame of a pool, the line beside its names, and the lines between its lanes. */
  function poolOf(pool, sheet) {
    const inner = sheet.lanes.filter((lane) => pool.y < lane.y && lane.y < pool.bottom).map((lane) => `M0 ${g(lane.y)}H${g(pool.w)}`).join("");
    return `<path class="pool" d="M${g(sheet.head)} ${g(pool.y)}V${g(pool.bottom)}${inner}" fill="none" stroke="${ink.rim}" stroke-width="1"/><rect class="pool" x="0" y="${g(pool.y)}" width="${g(pool.w)}" height="${g(pool.h)}" fill="none" stroke="${ink.rim}" stroke-width="1.5"/>`;
  }

  /* ---------- the symbols ---------- */
  function symbol(node, sheet, { parts }) {
    const spot = sheet.spots.get(node.id), n = sheet.laneOf.get(node.id), at = spot.box, [x, y] = at.middle;
    if (node.kind !== STEP) return `<g class="knot" data-node="${node.id}">${{ [ASK]: ask, [ALL]: all, [START]: (a, b, r) => circle(a, b, r - 1, 1.25), [END]: (a, b, r) => circle(a, b, r - 2, 4) }[node.kind](x, y, at.w / 2)}</g>`;
    const part = parts.get(node.part), steps = [...node.at].map(([run, own]) => `${run}:${own.join(",")}`).join(" ");
    return `${node.store ? kept(spot, parts.get(node.store).name, n) : ""}<g class="row" data-part="${part.id}" data-lane="${n}" data-node="${node.id}" data-at="${steps}">${Flow.task(at, look, ink)}${words(spot, part)}${node.inside ? plus(at, part.id) : ""}`
      + `<rect class="press" x="${g(at.x)}" y="${g(at.y)}" width="${g(at.w)}" height="${g(at.h)}" rx="12" fill="none" pointer-events="all"/></g>`;
  }
  /** A sign on a 24 by 24 grid, `size` wide, with its middle here. */
  const icon = (path, x, y, size) => `<path class="does" transform="translate(${g(x - size / 2)} ${g(y - size / 2)}) scale(${g(size / 24)})" d="${path}" fill="none" stroke="${ink.quiet}" stroke-width="${Number((36 / size).toPrecision(3))}" stroke-linecap="round" stroke-linejoin="round"/>`;
  function words({ box: at, lines, who }, part) {
    const x = at.x + SIGN_ROOM, top = at.y + (at.h - lines.length * TASK_LINE - who.length * WHO_LINE) / 2, y = top + who.length * WHO_LINE, room = at.w - SIGN_ROOM - 7;
    return icon(Shapes.GLYPHS[part.mark === "person" ? "person" : "work"], at.x + 19, at.y + 19, 17) + who.map((line, n) => text(x, top + 11.5 + WHO_LINE * n, WHO, 400, ink.quiet, line, { fit: ["who", room] })).join("")
      + lines.map((line, n) => text(x, y + 13 + TASK_LINE * n, TASK_TEXT, 600, ink.ink, line, { fit: ["say", room] })).join("");
  }
  /** The small (+) at the bottom of a step that holds a smaller process. */
  function plus(at, part) {
    const x = at.x + at.w / 2, y = at.y + at.h - 8;
    return `<g class="holds" data-into="${part}"><rect x="${g(x - 7)}" y="${g(y - 7)}" width="14" height="14" fill="${ink.box}" stroke="${ink.ink}" stroke-width="1.25"/><path d="M${g(x - 4)} ${g(y)}h8M${g(x)} ${g(y - 4)}v8" fill="none" stroke="${ink.ink}" stroke-width="1.5"/></g>`;
  }
  /** A data store: a jar with the lines of its lid. */
  function jar({ x, y, w, h }) {
    const lid = 5, high = lid * 1.33, curve = `c0 ${g(high)} ${g(w)} ${g(high)} ${g(w)} 0`;
    return `<path d="M${g(x)} ${g(y + lid)}c0 ${g(-high)} ${g(w)} ${g(-high)} ${g(w)} 0v${g(h - 2 * lid)}c0 ${g(high)} ${g(-w)} ${g(high)} ${g(-w)} 0z" class="sym" fill="${ink.sign}" stroke="${ink.line}" stroke-width="1.25"/>`
      + `<path d="M${g(x)} ${g(y + lid)}${curve}M${g(x)} ${g(y + lid + 4)}${curve}" fill="none" stroke="${ink.line}" stroke-width="1.25"/>`;
  }
  /** What a step reads or writes, below it, with a dotted line. */
  function kept({ box: at, store }, name, lane) {
    const x = store.x + store.w / 2, room = at.w - SIGN_ROOM - store.w - 8, lines = Text.wrap(name, WHO, room), y = store.y + store.h / 2 - 7 * lines.length + 10.5;
    return `<g class="kept" data-lane="${lane}"><path d="M${g(x)} ${g(at.bottom + 2)}V${g(store.y - 2)}" fill="none" stroke="${ink.line}" stroke-width="1.25" stroke-dasharray="0.1 3.4" stroke-linecap="round"/>`
      + `<path d="M${g(x - 4)} ${g(store.y - 6)}l4 5l4 -5" fill="none" stroke="${ink.line}" stroke-width="1.25"/>${jar(store)}${lines.map((line, n) => text(store.x + store.w + 8, y + 14 * n, WHO, 400, ink.quiet, line, { fit: ["store", room] })).join("")}</g>`;
  }
  const diamond = (x, y, r) => `<path d="M${g(x - r)} ${g(y)}L${g(x)} ${g(y - r)}L${g(x + r)} ${g(y)}L${g(x)} ${g(y + r)}Z" class="sym" fill="${ink.sign}" stroke="${ink.ink}" stroke-width="2" stroke-linejoin="round"/>`;
  const strong = (way) => `<path d="${way}" fill="none" stroke="${ink.ink}" stroke-width="3"/>`;
  const ask = (x, y, r) => diamond(x, y, r) + strong(`M${g(x - 6.5)} ${g(y - 8)}l13 16M${g(x + 6.5)} ${g(y - 8)}l-13 16`);
  const all = (x, y, r) => diamond(x, y, r) + strong(`M${g(x - 10)} ${g(y)}h20M${g(x)} ${g(y - 10)}v20`);
  const circle = (x, y, r, wide) => `<circle cx="${g(x)}" cy="${g(y)}" r="${g(r)}" class="sym" fill="${ink.sign}" stroke="${ink.ink}" stroke-width="${wide}"/>`;

  /* ---------- the arrows and the words ---------- */

  /** A thick or a thin arrow. To another pool it's a message: dashed, from a small circle to an open head. */
  function arrow(n, sheet) {
    const { start, end, runs, main } = sheet.flow.arrows[n], line = sheet.lines.get(n), [from, to] = [start, end].map((id) => sheet.lanes[sheet.laneOf.get(id)].pool), message = from !== to, [way, head] = Flow.arrow(line, look, main);
    const colour = main ? ink.signal : ink.line, wide = Flow.wideOf(look, main), dash = message ? ' stroke-dasharray="6 5"' : "", [[x, y], [a, b]] = line;
    const dot = message ? `<circle cx="${g(x + 4 * Math.sign(a - x))}" cy="${g(y + 4 * Math.sign(b - y))}" r="3.5" fill="${ink.page}" stroke="${colour}" stroke-width="1.25"/>` : "";
    return `<g class="way${main ? " first" : ""}${message ? " message" : ""}" data-n="${n}" data-from="${start}" data-to="${end}" data-runs="${runs.join(" ")}" data-way="${line.map(([p, q]) => `${g(p)},${g(q)}`).join(" ")}">${main ? Paint.thin(way, colour, wide, dash) : ""}`
      + `<path class="line" d="${way}" fill="none" stroke="${colour}" stroke-width="${g(wide)}"${dash}/><path class="head" d="${head}" fill="${message ? ink.page : colour}" stroke="${colour}" stroke-width="1.25" stroke-linejoin="round"/>${dot}</g>`;
  }
  /** A question, the name of a way, or what the symbols can't say. */
  function said({ id, of, lines, anchor, box: at }, sheet) {
    const x = { start: at.x, middle: at.x + at.w / 2, end: at.x + at.w }[anchor], question = of === ASK, dark = question || of === END;
    return `<g class="said${dark ? " strong" : ""}" data-lane="${sheet.laneOf.get(id)}" data-of="${id} ${of}">${lines.map((line, n) => text(x, at.y + 12 + WORD_LINE * n, WORD, question ? 700 : 400, dark ? ink.ink : ink.quiet, line, { anchor, fit: [question ? "asked" : "way", at.w + 6] })).join("")}</g>`;
  }

  /** What the symbols mean, for people who don't know them, and what a lane is: [svg, height]. */
  function below(sheet, drawing, steps) {
    const room = Math.max(sheet.wide, 420), out = [];
    let x = 0, y = sheet.high + 34;
    for (const [draw, wide, name] of signs(sheet, drawing, steps)) {
      const long = wide + 9 + Text.width(name, WORDS);
      if (x && x + long > room) { x = 0; y += 32; }
      out.push(draw(x, y) + text(x + wide + 9, y + 4.5, WORDS, 400, ink.quiet, name, { fit: ["sign", long - wide] }));
      x += Place.round(long + 26);
    }
    y += 34;
    const lines = Text.wrap(say.sentences([say("draw_lane", { x: ["group", "part"].includes(sheet.what) ? say(`draw_${sheet.what}`) : say.small(sheet.what) }), say("flow_bpmn")]), WORDS, room);
    return [`<g class="key">${out.join("")}${lines.map((line, n) => text(0, y + 18 * n, WORDS, 400, ink.quiet, line, { fit: ["note", room] })).join("")}</g>`, y + 18 * (lines.length - 1) + 6];
  }
  /** Only the symbols that this process has: [how to draw it, its width, its words]. */
  function signs(sheet, { parts, runs }, steps) {
    const kinds = new Set([...sheet.flow.nodes.values()].map((node) => node.kind)), person = (node) => parts.get(node.part).mark === "person", small = (draw) => (x, y) => `<g transform="translate(${g(x + 11)} ${g(y)}) scale(0.44)">${draw(0, 0, 25)}</g>`;
    return [
      [(x, y) => `<path class="first" d="M${g(x)} ${g(y)}h28" fill="none" stroke="${ink.signal}" stroke-width="3"/>`, 28, runs.get(sheet.flow.process.runs[0]).name],
      steps.some(person) && [(x, y) => icon(Shapes.GLYPHS.person, x + 9, y, 18), 18, say("flow_person")], !steps.every(person) && [(x, y) => icon(Shapes.GLYPHS.work, x + 9, y, 18), 18, say("flow_work")],
      kinds.has(ASK) && [small(ask), 22, say("flow_ask")], kinds.has(ALL) && [small(all), 22, say("flow_all")],
      steps.some((node) => node.inside) && [(x, y) => plus(box(x, y - 6, 14, 14), "").replace(' class="holds" data-into=""', ""), 14, say("draw_holds")],
      steps.some((node) => node.store) && [(x, y) => `<g class="jar">${jar(box(x, y - 9, 22, 18))}</g>`, 22, say("draw_is_store")],
      sheet.pools.length > 1 && [(x, y) => `<path d="M${g(x + 3)} ${g(y)}h22" fill="none" stroke="${ink.line}" stroke-width="1.5" stroke-dasharray="6 5"/><circle cx="${g(x + 3)}" cy="${g(y)}" r="3" fill="${ink.page}" stroke="${ink.line}"/><path d="M${g(x + 34)} ${g(y)}l-10 -5v10Z" fill="${ink.page}" stroke="${ink.line}" stroke-width="1.25"/>`, 34, say("flow_message")],
    ].filter(Boolean);
  }

  return { paint };
})();
if (typeof module === "object") module.exports = Process;
