/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What a map shows, as plain data, for the files that `others.js` writes. The script puts it into every page.
 * After a change in the page, this file writes the same data as `scene.py` and `doors.py`. */
const Scene = (() => {
  "use strict";
  const WAYS = { in: "from", out: "door_out", both: "door_both" }, LETTER = 6.4, SIGN = 26;
  const flat = ({ x, y, w, h }) => [x, y, w, h], slim = (values) => Object.fromEntries(Object.entries(values).filter(([, value]) => value && !(Array.isArray(value) && !value.length)));

  /** One map: `drawing` from `Model.of`, and its sheet. `data` has all drawings, for the doors of a smaller one. */
  function of(drawing, sheet, data) {
    const { parts, links, numbers, answers, groups } = drawing, home = ([x, y]) => [...sheet.borders].filter(([id, one]) => groups.has(id) && one.x < x && x < one.right && one.y < y && y < one.bottom).at(-1)?.[0];
    return {
      frame: flat(Sheet.frame(sheet)), groups: Object.fromEntries([...sheet.borders].map(([id, one]) => [id, flat(one)])),
      parts: Object.fromEntries([...sheet.boxes].map(([id, one]) => [id, { at: flat(one), ...words(drawing, parts.get(id), one.h) }])),
      links: Object.fromEntries([...links].map(([key, link]) => {
        const label = sheet.labels.get(key);
        return [key, slim({ way: sheet.lines.get(key) || [link.start, link.end].map((id) => sheet.boxes.get(id).middle), words: link.words, steps: numbers.get(key), back: answers.has(key), label: label && flat(label), on: label && home(label.middle) })];
      })),
      doors: drawing.id ? doors(drawing, sheet, data) : [],
    };
  }
  /** What stands on a box: its lines, the number at its right, why people left, and the sign of what it needs. */
  function words(drawing, part, high) {
    const { names, kinds, fact } = Place.words(part, drawing.show), [right, low] = Counts.room(part), { tally } = part;
    return slim({
      name: names, kind: kinds, fact, gap: fact.length > 0 && !part.facts.some((one) => one.name === drawing.show && one.value), tally: tally && [tally.words, Counts.size(part), tally.number === null],
      room: right || low ? [right, low && high - Place.high(part, drawing.show)] : null, why: Counts.rows(part), first: Counts.column(part), sign: Causes.sign(drawing.causes, part.id),
    });
  }

  /** The point in the middle of an arrow, where its numbers stand when it has no words. */
  function middle(line) {
    const long = (i) => Math.abs(line[i][0] - line[i - 1][0]) + Math.abs(line[i][1] - line[i - 1][1]);
    let left = line.slice(1).reduce((sum, _, i) => sum + long(i + 1), 0) / 2;
    for (let i = 1; i < line.length; i += 1) {
      const far = long(i);
      if (left <= far && far) return { x: line[i - 1][0] + ((line[i][0] - line[i - 1][0]) * left) / far, y: line[i - 1][1] + ((line[i][1] - line[i - 1][1]) * left) / far };
      left -= far;
    }
    return { x: line.at(-1)[0], y: line.at(-1)[1] };
  }

  /** The tags of a smaller drawing with their places. */
  function doors({ id, main }, sheet, data) {
    const found = new Map(), ends = main ? [main.steps[0].needs[0], main.steps.at(-1).needs.at(-1)] : [];
    for (const [up, source] of [[null, data], ...Object.entries(data.inner)]) {
      const one = Model.open(source);
      for (const part of one.parts.values()) if (part.inside === id) for (const link of one.links.values()) {
        if (link.start !== part.id && link.end !== part.id) continue;
        const into = link.end === part.id, door = into ? link.enters || ends[0] : link.leaves || ends[1], { name } = one.parts.get(into ? link.start : link.end), key = `${door}\n${name}`;
        if (!sheet.boxes.has(door)) continue;
        if (!found.has(key)) found.set(key, { part: door, up, name, ways: new Set() });
        for (const way of link.answer ? ["in", "out"] : [into ? "in" : "out"]) found.get(key).ways.add(way);
      }
    }
    const tags = [...found.values()].map(({ name, ways, ...tag }) => { const way = ways.size > 1 ? "both" : [...ways][0]; return { ...tag, way, words: say(WAYS[way], { x: name }) }; });
    const groups = Model.open(data.inner[id]).groups, spots = Doors.place(tags.map((tag) => ({ box: sheet.boxes.get(tag.part), w: SIGN + [...tag.words].length * LETTER })), {
      boxes: [...sheet.boxes.values()], ways: [...sheet.lines.values()], labels: [...sheet.labels.values()], zones: [...sheet.borders.values()], numbers: [...sheet.lines].filter(([key]) => !sheet.labels.has(key)).map(([, line]) => middle(line)), titles: [...sheet.borders].map(([one, border]) => { const at = Place.titleBox(border, groups.get(one).name); return { x: at.x + 19, y: at.y + 11, w: at.w - 19 }; }),
    });
    return tags.map((tag, n) => ({ ...tag, at: [Place.round(spots[n].x), Place.round(spots[n].y), Math.ceil(spots[n].w), spots[n].h] }));
  }

  return { of, doors };
})();
if (typeof module === "object") module.exports = Scene;
