/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Boxes, arrows and labels together, for boxes that have a place already. It gives the same sheet as
 * `compose.py`. And it knows what lies on what, and where the nearest free place is. */
const Sheet = (() => {
  "use strict";
  const { UNIT } = Place, TRIES = 3, NEAR = 24, NEAR_GROUP = 12, FARTHEST = 60, MARGIN = 36;

  const open = Model.open;

  /* Where people read from right to left, the script draws in the mirror and turns the result. So the
   * page does the same, and everybody else sees only places as people see them. */
  const turned = (one) => (say.rtl ? Place.box(-one.x - one.w, one.y, one.w, one.h) : one), turnedAll = (all) => (say.rtl ? new Map([...all].map(([id, one]) => [id, turned(one)])) : all);
  const turnedLine = (line) => (say.rtl ? line.map(([x, y]) => [-x || 0, y]) : line);

  /** The tree of a drawing, when it has that shape and its groups don't cut through it. */
  function treeOf(drawing) {
    if (drawing.shape !== "tree") return null;
    if (drawing.tree === undefined) { const tree = Tree.open(drawing); drawing.tree = Tree.fresh(tree) ? tree : null; }
    return drawing.tree;
  }
  /** How big one box is. In a tree, the boxes of a row are equally high and all of them equally wide. */
  const size = (drawing, id) => treeOf(drawing)?.sizes.get(id) || Place.size(drawing.parts.get(id), drawing.show);
  /** The box of every part that has a saved place, on the grid. The ones that people moved come first, as in `place.py`. */
  function boxes(drawing) {
    const out = new Map();
    for (const [id, at] of [...drawing.places].sort(([, a], [, b]) => (b.length > 2) - (a.length > 2))) out.set(id, Place.box(Place.snap(at[0]), Place.snap(at[1]), ...size(drawing, id)));
    return out;
  }
  /** The places of a tree as the script would draw it new, and null for any other drawing. */
  function fresh(drawing) { const tree = treeOf(drawing), all = tree && Tree.fresh(tree); return all && turnedAll(all); }
  /** The border of every group. */
  function borders(drawing, all) {
    const tree = treeOf(drawing), found = Place.borders(drawing, turnedAll(all));
    return turnedAll(tree ? Tree.borders(tree, found) : found);
  }

  /** Every line and every label for these boxes. Words that fit nowhere have a letter in `keys`, or
   *  none, and stand below. `quick` is for the moment while somebody drags. */
  function fill(drawing, all, { quick = false } = {}) {
    const mine = turnedAll(all), sheet = treeOf(drawing) ? hung(drawing, mine) : routed(drawing, mine, quick);
    if (!say.rtl) return { ...sheet, boxes: all };
    return { ...sheet, boxes: all, borders: turnedAll(sheet.borders), labels: turnedAll(sheet.labels), lines: new Map([...sheet.lines].map(([key, line]) => [key, turnedLine(line)])) };
  }
  function routed(drawing, all, quick) {
    const frames = Place.borders(drawing, all), first = new Set(drawing.numbers.keys());
    let best = null;
    for (let n = 0; n < (quick ? 1 : TRIES); n += 1) {
      const lines = Route.lines(drawing, all, frames, first, quick), sheet = { boxes: all, borders: frames, lines, labels: Label.put(drawing, all, frames, lines), bundles: [] };
      const lost = [...drawing.links.keys()].filter((key) => !lines.has(key)), quiet = silent(drawing, sheet), missing = 10 * lost.length + quiet.length;
      if (!best || missing < best.missing) best = { missing, sheet };
      if (!missing || [...quiet, ...lost].every((key) => first.has(key))) break;
      [...quiet, ...lost].forEach((key) => first.add(key));
    }
    return letters(drawing, best.sheet);
  }
  /** The same for a tree: the arrows that have a simple way go straight down. */
  function hung(drawing, all) {
    const tree = treeOf(drawing), frames = Tree.borders(tree, Place.borders(drawing, all)), { ways, bundles } = Tree.ways(tree, all, frames), lines = Route.lines(drawing, all, frames, new Set(), false, ways), wish = Tree.spots(tree, ways);
    return letters(drawing, { boxes: all, borders: frames, lines, labels: Label.put(drawing, all, frames, lines, new Set(), wish), wish, bundles: [...bundles, ...Tree.joined(drawing, lines)] });
  }
  const silent = (drawing, { lines, labels }) => [...lines.keys()].filter((key) => (drawing.links.get(key).words || drawing.numbers.has(key)) && !labels.has(key));

  /** Words that have no room on their arrow become a letter. Not even that: no label at all. */
  function letters(drawing, sheet) {
    const short = new Set();
    for (let more = silent(drawing, sheet); more.length; more = silent(drawing, sheet).filter((key) => !short.has(key))) {
      more.forEach((key) => short.add(key));
      sheet.labels = Label.put(drawing, sheet.boxes, sheet.borders, sheet.lines, short, sheet.wish);
    }
    const seen = [...short].filter((key) => sheet.labels.has(key) && drawing.links.get(key).words);
    sheet.keys = new Map([...short].map((key) => [key, ""]));
    seen.forEach((key, i) => sheet.keys.set(key, String.fromCharCode(65 + i % 26).repeat(Math.floor(i / 26) + 1)));
    return sheet;
  }

  /** The smallest box around everything, with a margin. */
  const frame = ({ boxes, borders, lines, labels }) => Place.grow(Place.around([...boxes.values(), ...borders.values(), ...labels.values(), ...[...lines.values()].flat().map(([x, y]) => Place.box(x, y, 0, 0))]), MARGIN);

  /** The groups around a part or a group, the nearest one first. */
  function around(drawing, group) {
    const out = [];
    for (let id = group; id; id = drawing.groups.get(id).group) out.push(id);
    return out;
  }

  /** What lies on what, or too close to it: a Set of lines like "on api db". A stranger is never inside
   *  the border of a group, and two groups are apart when none of them holds the other one. */
  function clashes(drawing, all) {
    const found = new Set(), ids = [...all.keys()], frames = [...borders(drawing, all)];
    const look = (a, b, one, other, room) => { if (Place.hits(Place.grow(one, room - 1), other)) found.add(`${Place.hits(one, other) ? "on" : "near"} ${a} ${b}`); };
    ids.forEach((a, i) => {
      const own = around(drawing, drawing.parts.get(a).group);
      for (const b of ids.slice(i + 1)) look(a, b, all.get(a), all.get(b), NEAR);
      for (const [group, border] of frames) if (!own.includes(group)) look(a, `group ${group}`, all.get(a), border, NEAR_GROUP);
    });
    frames.forEach(([a, border], i) => {
      for (const [b, other] of frames.slice(i + 1)) if (!around(drawing, a).includes(b) && !around(drawing, b).includes(a)) look(`group ${a}`, `group ${b}`, border, other, NEAR_GROUP);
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

  return { open, size, boxes, borders, fresh, fill, frame, around, clashes, free };
})();
if (typeof module === "object") module.exports = Sheet;
