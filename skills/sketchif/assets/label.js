/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Where the words on the arrows go. The twin of `label.py`. A label sits on its own line, so nobody
 * has to guess whose it is. */
const Label = (() => {
  "use strict";
  const { UNIT, GROUP_PAD, NUMBER, box, grow, hits } = Place;
  const TALL = 20, TIP = 16, CORNER = 8, LETTER = 24, TURNS = 6;
  const pairs = (line) => line.slice(1).map((point, i) => [line[i], point]);
  const long = ([a, b]) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]);
  const strip = ([a, b]) => box(Math.min(a[0], b[0]) - 3, Math.min(a[1], b[1]) - 3, Math.abs(a[0] - b[0]) + 6, Math.abs(a[1] - b[1]) + 6);
  const rim = ({ x, y, right, bottom }) => pairs([[x, y], [right, y], [right, bottom], [x, bottom], [x, y]]).map(strip);

  /** Find a free spot for every label: a Map from the link's key to its box. No free spot: the label
   *  isn't in it. A link in `short` shows only one letter. A label tries its `wish` first, which is a middle. */
  function put(drawing, boxes, borders, lines, short = new Set(), wish = new Map()) {
    const solid = [...boxes.values()].map((one) => grow(one, 3)), free = new Map();
    for (const [id, border] of borders) solid.push(box(border.x + GROUP_PAD - 6, border.y + 8, Math.trunc(Place.titleWidth(drawing.groups.get(id).name)) + 12, 22));
    for (const line of lines.values()) solid.push(tip(line));
    for (const [id, one] of boxes) { const sign = Route.signBox(drawing.parts.get(id), one); if (sign) solid.push(sign); }
    const pieces = new Map([...lines].map(([key, line]) => [key, pairs(line).map(strip)])), rims = [...borders.values()].flatMap(rim);
    for (const [key, line] of lines) {
      const count = drawing.numbers.get(key)?.length || 0;
      const wide = short.has(key) ? LETTER + (count ? NUMBER * count + 14 : 0) : Place.labelWidth(drawing.links.get(key).words, count);
      if (!wide) continue;
      const others = [...pieces].flatMap(([owner, all]) => (owner === key ? [] : all)), small = drawing.answers.has(key) ? [tip([...line].reverse())] : [];
      const found = spots(line, wide, [...solid, ...others], rims, small), [x, y] = wish.get(key) || [], first = wish.has(key) && box(Math.trunc(x - wide / 2), Math.trunc(y - TALL / 2), wide, TALL);
      free.set(key, first && ![...solid, ...others].some((one) => hits(first, one)) ? [first, ...found] : found);
    }
    return choose(free);
  }

  /** One spot for each label. The one with the fewest spots chooses first, and who found none goes to the front. */
  function choose(free) {
    let order = [...free.keys()].sort((a, b) => free.get(a).length - free.get(b).length), best = new Map();
    for (let n = 0; n < TURNS; n += 1) {
      const found = new Map();
      for (const key of order) {
        const taken = [...found.values()].map((one) => grow(one, 3)), spot = free.get(key).find((one) => !taken.some((other) => hits(one, other)));
        if (spot) found.set(key, spot);
      }
      if (found.size > best.size || !best.size) best = found;
      const missed = order.filter((key) => !found.has(key));
      if (!missed.length) break;
      order = [...missed, ...order.filter((key) => found.has(key))];
    }
    return best;
  }

  function tip(line) {
    const [x, y] = line.at(-1), [px, py] = line.at(-2), dx = Math.sign(px - x), dy = Math.sign(py - y);
    return box(Math.min(x, x + dx * TIP) - 6 * Math.abs(dy), Math.min(y, y + dy * TIP) - 6 * Math.abs(dx), dx ? TIP : 12, dy ? TIP : 12);
  }

  /** The free spots on one line. The best is flat, near the middle, on no group border, and never on
   *  the small head of an answer when there is another one. */
  function spots(line, wide, taken, rims, small) {
    const whole = pairs(line).reduce((sum, piece) => sum + long(piece), 0), found = [];
    let walked = 0;
    for (const [a, b] of pairs(line)) {
      const far = long([a, b]), flat = a[1] === b[1], dx = Math.sign(b[0] - a[0]), dy = Math.sign(b[1] - a[1]), need = (flat ? wide : TALL) / 2 + CORNER;
      for (let step = 0; step <= far - need; step += UNIT / 2) {
        if (step < need) continue;
        const x = a[0] + dx * step, y = a[1] + dy * step, spot = box(Math.trunc(x - wide / 2), Math.trunc(y - TALL / 2), wide, TALL), on = (all) => all.some((one) => hits(spot, one));
        if (!on(taken)) found.push([on(small), on(rims), Math.abs(walked + step - whole / 2) / whole + (flat ? 0 : 0.25), x, y, spot]);
      }
      walked += far;
    }
    return found.sort((a, b) => Route.inOrder(a.slice(0, 5), b.slice(0, 5))).map((one) => one[5]);
  }

  return { put };
})();
if (typeof module === "object") module.exports = Label;
