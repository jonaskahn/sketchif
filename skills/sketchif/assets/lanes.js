/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Who does what in a run: one lane for each owner or group, and the steps go down. The twin of `lanes.py`,
 * for a run that somebody changed in the page. */
const Lanes = (() => {
  "use strict";
  const { g, safe } = Shapes, { box } = Place, { text, ink, EDGE, WORDS } = Paint;
  const LANE = 232, BOX = 204, PAD = 14, BETWEEN = 40, CLOSE = 7, SAY = 15, LINE = 18.5, HEAD_LINE = 20, HEAD_SIZE = 16;

  /** What makes a lane, and the lane of each of these parts: the fact that every box shows is the best
   *  one, then another fact, then the group. It has to bring parts together somewhere in the drawing. */
  function lanesFor({ parts, groups, show }, doers) {
    const nobody = say("draw_nobody"), facts = new Map([...parts].map(([id, part]) => [id, new Map(part.facts.map((fact) => [fact.name, fact.value || nobody]))]));
    const names = new Set([show, ...doers.flatMap((part) => [...facts.get(part).keys()])]), ways = [...names].map((name) => [name, new Map([...facts].map(([id, own]) => [id, own.get(name)]))]);
    ways.push(["group", new Map([...parts].map(([id, part]) => [id, groups.get(part.group)?.name]))]);
    for (const [name, lanes] of ways) {
      const known = [...lanes.values()].filter((lane) => lane && lane !== nobody);
      if (new Set(known).size === known.length || doers.filter((part) => lanes.get(part)).length <= doers.length / 2) continue;
      const mine = new Map(doers.map((part) => [part, lanes.get(part) || parts.get(part).name]));
      if (new Set(mine.values()).size > 1) return [name, mine];
    }
    return ["part", new Map(doers.map((part) => [part, parts.get(part).name]))];
  }

  /** The lanes as SVG. `own` has what belongs to the whole page, as in `Paint.map`. */
  function paint(drawing, id, own = {}) {
    const run = drawing.runs.get(id), look = Paint.bare(own.icons), table = Steps.rows(drawing, run), [what, lane] = lanesFor(drawing, [...new Set(table.map((row) => row.start))]), names = [...new Set(table.map((row) => lane.get(row.start)))];
    const heads = names.map((name) => Text.wrap(name, HEAD_SIZE, BOX)), top = Math.max(...heads.map((lines) => lines.length)) * HEAD_LINE + 26, boxes = [], stacks = new Map();
    let y = top + 20, moment = null, lows = new Map();
    for (const row of table) {
      const mine = names.indexOf(lane.get(row.start));
      if (row.moment !== moment) { y = Math.max(y, ...[...lows.values()].map((low) => low + BETWEEN)); moment = row.moment; lows = new Map(); }
      const at = lows.has(mine) ? lows.get(mine) + CLOSE : y, x = mine * LANE + (LANE - BOX) / 2, [svg, high] = draw(drawing, row, mine, x, at, look);
      boxes.push(svg); lows.set(mine, at + high);
      row.stack = `${moment} ${mine}`; stacks.set(row.stack, box(x, y, BOX, at + high - y));
    }
    const ways = new Map(pairs(run.steps).map(([a, b]) => [`${table[a].stack} ${table[b].stack}`, [stacks.get(table[a].stack), stacks.get(table[b].stack)]])), arrows = [...ways.values()].map(([a, b]) => then(a, b, [...stacks.values()], look));
    const bottom = Math.max(...[...stacks.values()].map((one) => one.bottom)) + 24, wide = LANE * names.length, room = Math.max(wide, 300);
    const out = heads.map((lines, n) => `<rect class="lane" x="${n * LANE}" y="0" width="${LANE}" height="${g(bottom)}" fill="${n % 2 ? ink.page : ink.zone}"/>`
      + lines.map((line, i) => text(n * LANE + (LANE - BOX) / 2, 26 + HEAD_LINE * i, HEAD_SIZE, 700, names[n] === say("draw_nobody") ? ink.alarm : ink.ink, line, { fit: ["head", LANE - 20] }).replace("<text", `<text class="lane-name" data-lane="${n}"`)).join(""));
    out.push(`<path class="lane-top" d="M0 ${top}H${wide}" stroke="${ink.rim}" stroke-width="1.5"/><rect class="lane-frame" x="0" y="0" width="${wide}" height="${g(bottom)}" fill="none" stroke="${ink.rim}" stroke-width="1.5"/>`);
    const beside = run.splits.some((split) => split.kind === "together"), note = say.sentences([say("draw_lane", { x: what === "group" || what === "part" ? say(`draw_${what}`) : say.small(what) }), beside && say("draw_beside"), Steps.timesFrom(drawing.times)]), lines = Text.wrap(note, WORDS, room);
    lines.forEach((line, n) => out.push(text(0, bottom + 30 + LINE * n, WORDS, 400, ink.quiet, line, { fit: ["note", room] })));
    return Steps.framed(drawing, run, box(-EDGE, -EDGE, Math.max(wide, 420) + 2 * EDGE, bottom + 24 + LINE * lines.length + 2 * EDGE), look, [...out, ...arrows, ...boxes].join(""), `lanes-${id}`, "lanes");
  }

  /** One box: the number, the sentence, the part that does it, and the time. Returns its height, too. */
  function draw({ parts }, row, lane, x, y, look) {
    const told = Text.wrap(row.say, SAY, BOX - 2 * PAD - 26), doer = parts.get(row.start).name, where = Text.wrap(row.start === row.end ? doer : say("a_to_b", { a: doer, b: parts.get(row.end).name }), 12.5, BOX - 2 * PAD);
    const time = Text.wrap(row.slowest ? say("row_slow", { x: row.soFar }) : row.soFar, 12, BOX - 2 * PAD).filter(Boolean), high = 2 * PAD + LINE * (told.length + where.length + time.length) + 6, edge = row.slowest ? ink.alarm : ink.ink;
    const [base, over] = Shapes.frame(box(x, y, BOX, high), look.corner, ink.box, edge, look, undefined, "", "card"), out = [`<g class="row" data-step="${row.index}" data-lane="${lane}"${row.slowest ? ' data-slow="1"' : ""}>${base}${over}`
      + `<rect class="press" x="${g(x)}" y="${g(y)}" width="${BOX}" height="${g(high)}" rx="12" fill="none" pointer-events="all"/>${Shapes.stamp(x + PAD + 9, y + PAD + 8, 11, look, ink)}${Paint.numberOn(x + PAD + 9, y + PAD + 8, row.number)}`];
    let at = y + PAD + 12.5;
    told.forEach((line, n) => out.push(text(x + PAD + 26, at + LINE * n, SAY, 600, ink.ink, line, { fit: ["say", BOX - PAD - 34] })));
    at += LINE * told.length + 6;
    where.forEach((line, n) => out.push(text(x + PAD, at + LINE * n, 12.5, 400, ink.quiet, line, { fit: ["where", BOX - PAD - 8] })));
    at += LINE * where.length;
    time.forEach((line, n) => out.push(text(x + PAD, at + LINE * n, 12, row.slowest ? 600 : 400, row.slowest ? edge : ink.quiet, line, { fit: ["time", BOX - PAD - 8] })));
    return [`${out.join("")}</g>`, high];
  }

  /** Which step leads to which one. All ways of a split begin after the step before it, and the step after it begins when they meet. */
  function pairs(steps) {
    const out = [];
    let ends = [];
    steps.forEach((step, n) => {
      const same = steps.slice(0, n).map((one, i) => i).filter((i) => step.split !== null && steps[i].split === step.split), mine = same.filter((i) => steps[i].way === step.way);
      if (mine.length) { out.push([mine.at(-1), n]); return; }
      if (!same.length) ends = last(steps.slice(0, n));
      for (const i of ends) out.push([i, n]);
    });
    return out;
  }
  /** The steps that nothing follows yet: one, or the last one of each way. */
  function last(steps) {
    if (!steps.length) return [];
    const { split } = steps.at(-1), found = new Map();
    steps.forEach((step, n) => { if (n === steps.length - 1 || (split !== null && step.split === split)) found.set(split === null ? 0 : step.way, n); });
    return [...found.values()];
  }

  /** The arrow to the next step. When another box stands in the way, it goes down beside the lane, where no box can be. */
  function then(a, b, boxes, look) {
    const start = a.bottom, end = b.y, [one] = a.middle, [two] = b.middle, turn = end - start > BETWEEN ? end - BETWEEN / 2 - 3 : start + (end - start) / 2 - 3, side = a.right + (LANE - BOX) / 2;
    const blocked = boxes.some((other) => other !== a && other !== b && other.x === a.x && start < other.bottom && other.y < end);
    const points = blocked ? [[one, start], [one, start + 9], [side, start + 9], [side, turn], [two, turn]] : one === two ? [[one, start]] : [[one, start], [one, turn], [two, turn]];
    return `<path class="then" d="${Shapes.bent([...points, [two, end - 11]], Math.min(look.bend, 16))}" fill="none" stroke="${ink.line}" stroke-width="2"/><path class="then-head" d="M${g(two)} ${g(end)}l-5.5 -11h11Z" fill="${ink.line}"/>`;
  }

  return { lanesFor, paint };
})();
if (typeof module === "object") module.exports = Lanes;
