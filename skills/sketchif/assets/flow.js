/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A process on the page: the look on its symbols, and which of its runs stop when a part is off.
 * The symbols and their places come from `signs.py` and `flow_place.py`. A look changes the colours
 * and the lines here and no shape, because the shapes are those of BPMN 2.0.2. Nothing is merged
 * again: each step has `data-at` with the steps of the runs that it stands for. */
const Flow = (() => {
  "use strict";
  const { g } = Shapes;

  /* ---------- the same shapes as in `signs.py` ---------- */
  const roundOf = (look) => Math.min(14, Math.max(5, look.corner));
  const penOf = (look) => Math.min(2, Math.max(1, look.line));
  const wideOf = (look, main) => (main ? Math.max(1, look.line) * 1.5 : Math.max(1, look.line * 0.875));

  /** The box of one step. */
  function task(box, look, ink) {
    const c = roundOf(look), under = look.edge === "shadow" ? Shapes.shadow(box, c) : "", line = ["none", "shadow"].includes(look.edge) ? ink.rim : ink.line;
    return `${under}<rect class="box" x="${g(box.x)}" y="${g(box.y)}" width="${g(box.w)}" height="${g(box.h)}" rx="${g(c)}" fill="${ink.box}" stroke="${line}" stroke-width="${g(penOf(look))}"/>`;
  }
  /** The line of an arrow with the bend of the look, and its head. */
  function arrow(line, look, main) {
    const far = (main ? 12 : 11) * look.head, half = far * 0.48, [a, b] = line.at(-2), [x, y] = line.at(-1), dx = Math.sign(a - x), dy = Math.sign(b - y);
    const neck = [x + far * dx, y + far * dy];
    return [Shapes.bent([...line.slice(0, -1), neck], Math.min(look.bend, 12)),
      `M${g(x)} ${g(y)}L${g(neck[0] + half * dy)} ${g(neck[1] + half * dx)}L${g(neck[0] - half * dy)} ${g(neck[1] - half * dx)}Z`];
  }

  /* ---------- the look ---------- */
  const set = (node, values) => { for (const [name, value] of Object.entries(values)) node.setAttribute(name, value); };

  /** Everything but the steps: the lanes, the arrows, the other symbols and the words. */
  function ground({ svg, look, flat, zones }) {
    const zoned = zones && !flat, line = zoned ? "var(--say0)" : "var(--line)", sign = Shapes.spread(look).length ? "var(--page)" : "var(--box)";
    const all = (query, action) => svg.querySelectorAll(query).forEach(action), tone = (node, usual) => (zoned ? `var(--say${node.closest("[data-lane]").dataset.lane % 6})` : usual);
    all("rect.lane", (lane, n) => set(lane, { fill: flat ? "var(--page)" : zoned ? `var(--lane${n % 6})` : n % 2 ? "var(--page)" : "var(--zone)" }));
    all("rect.stuck", (copy) => set(copy, { fill: svg.querySelectorAll("rect.lane")[copy.dataset.n].getAttribute("fill") }));
    all(".lane-name", (words) => set(words, { fill: tone(words, "var(--ink)") }));
    all(".said text", (words) => set(words, { fill: tone(words, words.closest(".said").matches(".strong") ? "var(--ink)" : "var(--quiet)") }));
    all(".kept text", (words) => set(words, { fill: tone(words, "var(--quiet)") }));
    all(".sym", (node) => set(node, { fill: sign }));
    all(".knot path.sym", (node) => set(node, { "stroke-width": penOf(look) }));
    all(".kept path, .key .jar path", (node) => set(node, { stroke: line }));
    all(".way", (way) => {
      const main = way.matches(".first"), wide = wideOf(look, main), [d, head] = arrow(way.dataset.way.split(" ").map((point) => point.split(",").map(Number)), look, main), own = main ? "var(--signal)" : line;
      set(way.querySelector(".line"), { d, stroke: own, "stroke-width": g(wide) });
      set(way.querySelector(".head"), { d: head, stroke: own, ...(way.matches(".message") ? {} : { fill: own }) });
      way.querySelector("circle")?.setAttribute("stroke", own);
      const edge = way.querySelector(".case");
      if (edge) set(edge, { d, "stroke-width": g(wide + 3) });
    });
    all(".key .first", (node) => set(node, { "stroke-width": g(wideOf(look, true)) }));
  }

  /** One step: its box and its words. A look with colours for the boxes gives each lane its own. */
  function row(node, { look, ink }) {
    const n = node.dataset.lane % (Shapes.spread(look).length || 1), own = Shapes.spread(look).length ? { ...ink, box: `var(--fill${n})`, ink: `var(--word${n})`, quiet: `var(--hush${n})` } : ink;
    const sign = node.querySelector(".does"), press = node.querySelector(".press"), holds = node.querySelector(".holds");
    while (sign.previousSibling) sign.previousSibling.remove();
    sign.before(...Wear.nodes(task(Wear.frame(press), look, own)));
    press.setAttribute("rx", roundOf(look));
    sign.setAttribute("stroke", own.quiet);
    for (const words of node.querySelectorAll(":scope > text")) words.setAttribute("fill", words.getAttribute("font-weight") === "400" ? own.quiet : own.ink);
    if (holds) { set(holds.querySelector("rect"), { fill: own.box, stroke: own.ink }); set(holds.querySelector("path"), { stroke: own.ink }); }
  }

  /** The names of the lanes stay in sight when people move along the process. */
  function heads(svg) {
    const lanes = [...svg.querySelectorAll("rect.lane")], wide = Number(svg.querySelector("path.pool").getAttribute("d").slice(1).split(" ")[0]);
    const nodes = lanes.map((lane, n) => { const copy = lane.cloneNode(); set(copy, { class: "stuck", width: wide, "data-n": n, opacity: 0, stroke: "var(--rim)", "stroke-width": 1 }); return copy; });
    return { nodes: [...nodes, ...svg.querySelectorAll(".lane-name")], top: 1e6, high: 0, left: 0 };
  }

  /* ---------- the runs ---------- */
  /** The steps that a symbol stands for: { run: [steps] }. */
  const stepsOf = (node) => Object.fromEntries(node.dataset.at.split(" ").map((one) => { const [run, steps] = one.split(":"); return [run, steps.split(",").map(Number)]; }));

  /** How far one run gets: the symbols and the arrows that it still uses, and where it stops. `net`
   *  has the steps by symbol, and the arrows. */
  function reach(net, run, out) {
    const when = new Map(Runs.moments(run).flatMap((list, m) => list.map((i) => [i, m]))), end = out.end === null ? Infinity : when.get(out.end);
    const nodes = new Set(), arrows = new Set(), mine = net.arrows.filter((one) => one.runs.includes(run.id)), goals = new Set(mine.map((one) => one.to));
    const stop = out.end === null ? null : Object.keys(net.steps).find((id) => net.steps[id][run.id]?.includes(out.end));
    const live = (id) => (id.startsWith("end") ? out.end === null : !net.steps[id] || net.steps[id][run.id]?.some((i) => when.get(i) <= end));
    const waiting = [...new Set(mine.map((one) => one.from))].filter((id) => id.startsWith("start") || !goals.has(id));
    while (waiting.length) {
      const id = waiting.pop();
      if (nodes.has(id)) continue;
      nodes.add(id);
      if (id !== stop) for (const one of mine) if (one.from === id && live(one.to)) { arrows.add(one.n); waiting.push(one.to); }
    }
    return { nodes, arrows, stop };
  }

  const netOf = (svg) => ({
    steps: Object.fromEntries([...svg.querySelectorAll(".row")].map((node) => [node.dataset.node, stepsOf(node)])),
    arrows: [...svg.querySelectorAll(".way")].map(({ dataset }) => ({ n: dataset.n, from: dataset.from, to: dataset.to, runs: dataset.runs.split(" ") })),
  });

  /** What people see now. While a run goes on, only its own way is strong. While a part is off, each
   *  run of the process says where it stops, and what nobody reaches any more is pale. */
  function trace({ svg, run, runs, index, moment, off, walk }) {
    const net = netOf(svg), all = [...new Set(net.arrows.flatMap((one) => one.runs))].map((id) => runs.get(id)), shown = index >= 0 && all.includes(run);
    const outs = new Map(all.map((one) => [one.id, walk(one)])), ways = all.map((one) => ({ run: one, ...reach(net, one, outs.get(one.id)) })), used = shown ? ways.filter((one) => one.run === run) : ways;
    const pale = (node, there) => { node.style.opacity = there ? "" : 0.22; };
    for (const node of svg.querySelectorAll(".row")) {
      const { node: id } = node.dataset, own = shown && net.steps[id][run.id];
      node.classList.remove("now", "dead", "skipped", "broken");
      node.querySelector(".badge")?.remove();
      if (own) node.dataset.step = own.findLast((i) => moment(i) <= index) ?? own[0]; else delete node.dataset.step;
      const there = used.filter((one) => one.nodes.has(id)), left = there.every((one) => net.steps[id][one.run.id].every((i) => outs.get(one.run.id).skipped.has(i)));
      pale(node, there.length);
      if (there.length && left) node.style.opacity = 0.55;
      const stop = off && ways.filter((one) => one.stop === id);
      if (stop?.length) node.append(badge(Wear.frame(node.querySelector(".press")), stop.map((one) => one.run.name), stop.every((one) => outs.get(one.run.id).result === "not known")));
      const kept = node.previousElementSibling;
      if (kept?.matches(".kept")) kept.style.opacity = node.style.opacity;
    }
    for (const node of svg.querySelectorAll(".knot")) pale(node, used.some((one) => one.nodes.has(node.dataset.node)));
    for (const node of svg.querySelectorAll(".way")) pale(node, used.some((one) => one.arrows.has(node.dataset.n)));
    for (const node of svg.querySelectorAll(".said")) {
      const [id, kind] = node.dataset.of.split(" ");
      pale(node, used.some((one) => (/^\d+$/.test(kind) ? one.arrows.has(kind) : one.nodes.has(id))));
    }
  }

  /** Which runs stop at a step. */
  function badge(box, names, open) {
    const list = say.list(names), words = open ? say("flow_open", { x: list }) : say("flow_stops", { x: list }), short = words.length > 40 ? say(open ? "flow_open_n" : "flow_stops_n", { n: names.length }) : words;
    const wide = 20 + short.length * 6.4, x = box.x + box.w / 2 - wide / 2, y = box.y - 13, all = Wear.make("g", { class: "badge" });
    all.append(Wear.make("rect", { x, y, width: wide, height: 21, rx: 10.5 }), Wear.make("text", { x: x + wide / 2, y: y + 14.5, "text-anchor": "middle", "font-size": 12, "font-weight": 700 }, Mirror.line(short)));
    return all;
  }

  Views.add("process", { ground, row, heads, trace });
  return { task, arrow, wideOf, stepsOf, reach };
})();
if (typeof module === "object") module.exports = Flow;
