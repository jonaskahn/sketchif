/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * One run as a list: the parts stand on top, and each step is a row below them. The twin of `steps.py`, for
 * a run that somebody changed in the page. `lanes.js` reads the same rows. */
const Steps = (() => {
  "use strict";
  const { g } = Shapes, { box } = Place, { text, ink, EDGE, WORDS, WAIT } = Paint;
  const STORY = 330, ANSWER = 250, GAP = 20, ROW = 72, LINE = 21, SAY = 17, ON_LINE = 15, HEAD = 1.15, CAPTION = 34;

  /** The steps of a run with all that people want to know about them. */
  function rows(drawing, run) {
    const times = run.steps.map((step) => step.ms), known = times.filter(Boolean), ends = Runs.clock(run), late = run.steps.map((step) => step.split !== null && run.splits[step.split].wait === "first" && step.way !== Runs.ahead(run, step.split));
    const longest = Math.max(0, ...times.filter((time, i) => time && !late[i])), nth = new Map(Runs.moments(run).flatMap((list, m) => list.map((i) => [i, m])));
    return run.steps.map((step, index) => {
      const link = drawing.links.get(step.link), { ms: total, sure } = ends[index], start = step.needs[0], end = step.needs.at(-1);
      let soFar = known.length ? (step.ms === null ? say("row_none") : Runs.sayTime(step.ms)) : "";  // one note below the drawing is enough
      if (nth.get(index) && total) soFar = say.list([soFar, say(sure ? "row_sure" : "row_least", { x: Runs.sayTime(total) })]);
      const walked = Runs.walk(run, new Set([end]));
      return {
        number: step.number, index, say: step.say, name: !link ? "" : step.back ? link.answer || link.name : link.name, start, end, moment: nth.get(index), back: Boolean(step.back), waits: !link || step.back || link.waits, soFar,
        slowest: known.length === run.steps.length && run.steps.length > 1 && !late[index] && step.ms === longest && step.ms > Rules.slow * ends.total, without: walked.result, why: why(walked),
      };
    });
  }
  function why({ say: said, result, skipped }) {
    if (said === null) return "";
    if (result === "not known") return say("unknown");
    return said || say.list([...skipped.values()].filter(Boolean), true) || say({ "works differently": "draw_changes", works: "draw_works" }[result] || "draw_stops");
  }

  /** The list as SVG. `own` has what belongs to the whole page, as in `Paint.map`. */
  function paint(drawing, id, own = {}) {
    const run = drawing.runs.get(id), look = Paint.bare(own.icons), colours = Paint.inks(own.groups ?? drawing.groups.size), table = rows(drawing, run), seen = [...new Set(table.flatMap((row) => [row.start, row.end]))];
    const head = new Map(seen.map((part) => [part, Place.size(drawing.parts.get(part), drawing.show).map((n) => n * HEAD)])), middle = columns(seen, head, table);
    const left = STORY + EDGE, right = Math.max(...seen.map((part) => middle.get(part) + head.get(part)[0] / 2)), told = table.some((row) => row.why && row.without !== "not known"), wide = right + GAP + (told ? ANSWER : 0), tall = Place.round(Math.max(...[...head.values()].map(([, high]) => high))), top = tall + 20;
    const title = (x, words, anchor) => text(x, top - 30, 14, 600, ink.quiet, words, { anchor }), out = [title(left - 20, say("draw_what"), "end"), ...(told ? [title(right + GAP, say("draw_without"))] : [])];
    const bands = [], body = [], splits = new Map();
    let y = top;
    table.forEach((row, n) => {
      const { split } = run.steps[n];
      if (split !== null && !splits.has(split)) { splits.set(split, [y, y]); y += CAPTION; }
      const lines = Text.wrap(row.say, SAY, STORY - 30), because = row.why && told ? Text.wrap(row.why, SAY, ANSWER - 50) : [], high = Math.max(ROW, LINE * (lines.length + Boolean(row.soFar)) + 30, LINE * because.length + 22);
      if (n % 2 === 0) bands.push(`<rect class="band" x="0" y="${y}" width="${g(wide)}" height="${high}" rx="10" fill="${ink.zone}"/>`);
      body.push(draw(row, lines, y, high, middle, right + GAP, wide, because, look, n % 2 ? ink.page : ink.zone));
      y += high;
      if (split !== null) splits.get(split)[1] = y;
    });
    for (const [n, [from, to]] of splits) body.push(joined(run.splits[n], from, to, wide));
    const threads = seen.map((part) => `<path d="M${g(middle.get(part))} ${tall}V${y}" stroke="${ink.line}" stroke-width="1.25" stroke-dasharray="2 5"/>`), ground = new Paint.Ground(drawing, null, colours);
    const boxes = seen.map((part) => { const [w] = head.get(part); return Paint.part(drawing, drawing.parts.get(part), box((middle.get(part) - w / 2) / HEAD, 0, w / HEAD, tall / HEAD), look, colours, ground, null); });
    const note = say.sentences([table.some((row) => row.back) && say("draw_small_head"), table.some((row) => !row.waits) && say("draw_dashed"), say("draw_numbers"), timesFrom(drawing.times)]);
    const foot = `<path d="M0 ${y + 28}H${g(wide)}" stroke="${ink.rim}" stroke-width="1.5"/>${text(0, y + 60, WORDS, 400, ink.quiet, note, { fit: ["note", wide] })}`;
    return framed(drawing, run, box(-EDGE, -EDGE, Place.round(wide) + 2 * EDGE, y + 80 + 2 * EDGE), look, [...out, ...bands, ...threads, `<g class="heads-at" data-scale="${HEAD}" transform="scale(${HEAD})">`, ...boxes, "</g>", ...body, foot].join(""), `steps-${id}`, "steps", seen);
  }

  /** One sentence about the origin of the times, or nothing when the data doesn't say it. */
  const timesFrom = (times) => (times?.trim().toLowerCase() === "made up" ? say("draw_made_up") : times ? say("draw_times", { x: times }) : "");
  /** The picture with its title, which waits for a saved file. `seen` are the parts that have a box here. */
  function framed(drawing, { name, steps }, frame, look, picture, id, view, seen = []) {
    const words = say("draw_view", { x: name, y: say(`draw_view_${view}`) }), [head, above] = Paint.title(drawing.title, words, frame, look), full = box(frame.x, frame.y - above, frame.w, frame.h + above);
    return `${Paint.start(frame, full, look, id, words, say.sentences(steps.map((step) => `${step.number}. ${step.say}`)), Paint.iconsOf(drawing, seen))}<g class="title" display="none"${Paint.again(drawing.title, words, frame)}>${head}</g>${picture}</svg>`;
  }

  /** The middle of each part. Neighbours stand further apart when the words between are long. */
  function columns(seen, head, table) {
    const middle = new Map();
    let x = STORY + EDGE;
    seen.forEach((part, n) => {
      const far = head.get(part)[0] / 2, before = seen[n - 1];
      x += far;
      if (n) x = Math.max(x, middle.get(before) + Math.max(0, ...table.filter((row) => row.start !== row.end && [row.start, row.end].every((one) => one === part || one === before)).map((row) => Text.width(row.name, ON_LINE) + 50)));
      middle.set(part, Place.round(x));
      x = middle.get(part) + far + GAP;
    });
    return middle;
  }

  function draw(row, lines, y, high, middle, answer, wide, because, look, back) {
    const centre = y + high / 2, first = centre - LINE * (lines.length + Boolean(row.soFar)) / 2 + 15, x = STORY + EDGE - 20, a = middle.get(row.start), b = middle.get(row.end), at = centre + (row.name ? 8 : 0);
    const out = [`<g class="row" data-step="${row.index}"><rect class="press" x="0" y="${y}" width="${g(wide)}" height="${high}" fill="none" pointer-events="all"/>`];
    lines.forEach((line, n) => out.push(text(x, first + LINE * n, SAY, 600, ink.ink, line, { anchor: "end", fit: ["say", STORY - 14] })));
    if (row.soFar) out.push(text(x, first + LINE * lines.length, 13, row.slowest ? 600 : 400, row.slowest ? ink.alarm : ink.quiet, row.slowest ? say("row_slow", { x: row.soFar }) : row.soFar, { anchor: "end", fit: ["time", STORY - 14] }));
    if (a !== b) {
      const side = b > a ? 1 : -1, dash = row.waits ? "" : WAIT, far = row.back ? 9 : 15, way = `M${g(a)} ${g(at)}H${g(b - far * side)}`;
      out.push(`${Paint.thin(way, ink.signal, 3.5, dash)}<path class="line" d="${way}" stroke="${ink.signal}" stroke-width="3.5"${dash}/>`
        + `<path class="head" d="M${g(b)} ${g(at)}l${g(-far * side)} ${g(-far * 0.57)}v${g(far * 1.14)}Z" fill="${ink.signal}" stroke="${ink.tip}" stroke-width="1.5" stroke-linejoin="round"/>`);
    }
    if (row.name) {
      const long = Text.width(row.name, ON_LINE) + 12, mid = (a + b) / 2;
      out.push(`<rect x="${g(mid - long / 2)}" y="${g(at - 31)}" width="${g(long)}" height="21" class="patch" fill="${back}"/>${text(mid, at - 15.5, ON_LINE, 600, ink.ink, row.name, { anchor: "middle", fit: ["line", long - 4] })}`);
    }
    out.push(Shapes.stamp(a, at, 11, look, ink) + Paint.numberOn(a, at, row.number));
    if (because.length && row.without !== "works") out.push(Paint.fateMark(answer + 13, centre, row.without));
    because.forEach((line, n) => out.push(text(answer + 36, centre - LINE * because.length / 2 + 13 + LINE * n, SAY, 400, row.without === "not known" ? ink.quiet : ink.ink, line, { fit: ["why", ANSWER - 38] })));
    return `${out.join("")}</g>`;
  }
  /** A bar beside the steps of a split, and one sentence about how they go. */
  function joined({ kind, wait }, top, bottom, wide) {
    const said = say.sentences([say(kind === "together" ? "draw_together" : "draw_in_turn"), say(wait === "first" ? "draw_first" : "draw_all")]);
    return `<g class="split"><path d="M4 ${top + 6}V${bottom - 6}" fill="none" stroke="${ink.signal}" stroke-width="4" stroke-linecap="round"/>${text(18, top + CAPTION / 2 + 6, 14, 700, ink.ink, said, { fit: ["split", wide - 30] })}</g>`;
  }

  return { rows, paint, framed, timesFrom };
})();
if (typeof module === "object") module.exports = Steps;
