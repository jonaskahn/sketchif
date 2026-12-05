/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Boxes, arrows and labels together, for boxes that have a place already. It gives the same sheet as
 * `compose.py`. And it knows what lies on what, and where the nearest free place is. */
const Sheet = (() => {
  "use strict";
  const { UNIT } = Place, TRIES = 3, NEAR = 24, NEAR_GROUP = 12, FARTHEST = 60;

  /** One drawing as the files beside this one need it. `source` is its short form: the big one, or a
   *  smaller one inside. */
  function open(source) {
    const { parts, links, runs } = Runs.open(source), groups = new Map();
    for (const [id, value] of Object.entries(source.groups || {})) groups.set(id, { id, name: (typeof value === "string" ? value : value?.name) || id, group: value?.in ?? null });
    for (const part of parts.values()) Object.assign(part, { name: String(part.name || part.id), kind: String(part.kind || ""), mark: part.is || "work", group: part.in ?? null });
    for (const link of links.values()) link.name = String(link.name || "");
    const main = runs.values().next().value, numbers = new Map(), answers = new Set();
    for (const step of main?.steps || []) if (step.link) numbers.set(step.link, [...(numbers.get(step.link) || []), step.number]);
    for (const link of links.values()) if (link.answer) answers.add(link.key);
    for (const run of runs.values()) for (const step of run.steps) if (step.back) answers.add(step.link);
    return { source, parts, links, groups, runs, numbers, answers, marked: marked(main), show: String(source.show || "") };
  }
  /** The parts with a mark that says how the main run ends without them. */
  function marked(run) {
    if (!run?.steps.some((step) => Object.keys(step.without).length)) return new Set();
    return new Set(run.steps.flatMap((step) => step.needs).filter((id) => Runs.walk(run, new Set([id])).say !== null));
  }

  /** The box of every part that has a saved place, on the grid. */
  function boxes(drawing) {
    const out = new Map();
    for (const part of drawing.parts.values()) {
      const at = drawing.source.places?.[part.id];
      if (at) out.set(part.id, Place.box(Place.snap(at[0]), Place.snap(at[1]), ...Place.size(part, drawing.show)));
    }
    return out;
  }

  /** Every line and every label for these boxes. Words that fit nowhere have a letter in `keys`, or
   *  none, and stand below. `quick` is for the moment while somebody drags. */
  function fill(drawing, all, { quick = false } = {}) {
    const borders = Place.borders(drawing, all), first = new Set(drawing.numbers.keys());
    let best = null;
    for (let n = 0; n < (quick ? 1 : TRIES); n += 1) {
      const lines = Route.lines(drawing, all, borders, first, quick), sheet = { boxes: all, borders, lines, labels: Label.put(drawing, all, borders, lines) };
      const lost = [...drawing.links.keys()].filter((key) => !lines.has(key)), quiet = silent(drawing, sheet), missing = 10 * lost.length + quiet.length;
      if (!best || missing < best.missing) best = { missing, sheet };
      if (!missing || [...quiet, ...lost].every((key) => first.has(key))) break;
      [...quiet, ...lost].forEach((key) => first.add(key));
    }
    return letters(drawing, best.sheet);
  }
  const silent = (drawing, { lines, labels }) => [...lines.keys()].filter((key) => (drawing.links.get(key).name || drawing.numbers.has(key)) && !labels.has(key));

  /** Words that have no room on their arrow become a letter. Not even that: no label at all. */
  function letters(drawing, sheet) {
    const short = new Set();
    for (let more = silent(drawing, sheet); more.length; more = silent(drawing, sheet).filter((key) => !short.has(key))) {
      more.forEach((key) => short.add(key));
      sheet.labels = Label.put(drawing, sheet.boxes, sheet.borders, sheet.lines, short);
    }
    const seen = [...short].filter((key) => sheet.labels.has(key) && drawing.links.get(key).name);
    sheet.keys = new Map([...short].map((key) => [key, ""]));
    seen.forEach((key, i) => sheet.keys.set(key, String.fromCharCode(65 + i % 26).repeat(Math.floor(i / 26) + 1)));
    return sheet;
  }

  /** The groups around a part or a group, the nearest one first. */
  function around(drawing, group) {
    const out = [];
    for (let id = group; id; id = drawing.groups.get(id).group) out.push(id);
    return out;
  }

  /** What lies on what, or too close to it: a Set of lines like "on api db". A stranger is never inside
   *  the border of a group, and two groups are apart when none of them holds the other one. */
  function clashes(drawing, all) {
    const found = new Set(), ids = [...all.keys()], borders = [...Place.borders(drawing, all)];
    const look = (a, b, one, other, room) => { if (Place.hits(Place.grow(one, room - 1), other)) found.add(`${Place.hits(one, other) ? "on" : "near"} ${a} ${b}`); };
    ids.forEach((a, i) => {
      const own = around(drawing, drawing.parts.get(a).group);
      for (const b of ids.slice(i + 1)) look(a, b, all.get(a), all.get(b), NEAR);
      for (const [group, border] of borders) if (!own.includes(group)) look(a, `group ${group}`, all.get(a), border, NEAR_GROUP);
    });
    borders.forEach(([a, border], i) => {
      for (const [b, other] of borders.slice(i + 1)) if (!around(drawing, a).includes(b) && !around(drawing, b).includes(a)) look(`group ${a}`, `group ${b}`, border, other, NEAR_GROUP);
    });
    return found;
  }

  const RING = [[1, 0], [0, 1], [-1, 0], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]];
  /** How far some boxes have to go, all together, until they are free: [dx, dy], or null when there is
   *  no such place near by. `ids` are the boxes that move, and `from` is where they try first. What was
   *  too close before (`known`) may stay like that, but nothing comes to lie on something else. */
  function free(drawing, all, ids, { from = [0, 0], known = new Set(), far = FARTHEST } = {}) {
    const good = (dx, dy) => {
      const moved = new Map(all);
      for (const id of ids) moved.set(id, Place.shift(all.get(id), dx, dy));
      for (const clash of clashes(drawing, moved)) if (!known.has(clash)) return false;
      return true;
    };
    if (good(...from)) return from;
    for (let ring = 1; ring < far; ring += 1) for (const [x, y] of RING) {
      const at = [from[0] + x * ring * 2 * UNIT, from[1] + y * ring * 2 * UNIT];
      if (good(...at)) return at;
    }
    return null;
  }

  return { open, boxes, fill, around, clashes, free };
})();
if (typeof module === "object") module.exports = Sheet;
