/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The tags at the edge of a smaller drawing: where the big one comes in and goes out. Each tag looks
 * for the nearest free place at its box, so it lies on nothing. */
const Doors = (() => {
  "use strict";
  const HIGH = 22, GAP = 7, AIR = 4, STEP = 6;

  const meet = (a, b, air = 0) => a.x < b.x + b.w + air && b.x < a.x + a.w + air && a.y < b.y + b.h + air && b.y < a.y + a.h + air;
  const inside = (a, b) => a.x >= b.x + AIR && a.y >= b.y + AIR && a.x + a.w <= b.x + b.w - AIR && a.y + a.h <= b.y + b.h - AIR;
  const apart = (a, b) => Math.hypot(Math.max(0, b.x - a.x - a.w, a.x - b.x - b.w), Math.max(0, b.y - a.y - a.h, a.y - b.y - b.h));

  /** The room that an arrow takes: each straight piece of it, and its two heads. */
  const line = (way) => [
    ...way.slice(1).map(([x, y], n) => ({ x: Math.min(way[n][0], x) - 2, y: Math.min(way[n][1], y) - 2, w: Math.abs(x - way[n][0]) + 4, h: Math.abs(y - way[n][1]) + 4 })),
    ...[way[0], way.at(-1)].map(([x, y]) => ({ x: x - 14, y: y - 14, w: 28, h: 28 })),
  ];

  /** What a tag may not cover: boxes with the signs at their corners, arrows, words with their numbers,
   *  numbers without words, and the titles of the groups. */
  const busy = ({ boxes, ways, labels, numbers = [], titles = [] }) => [
    ...boxes.flatMap(({ x, y, w, h }) => [[x + w - 4, y + 4], [x + w - 5, y + h - 4]].map(([a, b]) => ({ x: a - 14, y: b - 14, w: 28, h: 28 }))),
    ...ways.flatMap(line),
    ...labels.map((b) => ({ ...b, x: b.x - 24, w: b.w + 24 })),  // the numbers of another run stand left of the words
    ...numbers.map(({ x, y }) => ({ x: x - 34, y: y - 14, w: 68, h: 28 })),
    ...titles.map(({ x, y, w }) => ({ x: x - 28, y: y - 21, w: w + 34, h: 30 })),
  ];

  /** Where a tag can begin along one side of a box: before it, beside it and after it. */
  function steps(start, long, own, far) {
    const out = [start - own - GAP, start + long + GAP];
    for (let at = STEP; at <= far; at += STEP) out.push(start - own - GAP - at, start + long + GAP + at);
    for (let at = start; at > start - own - GAP; at -= STEP) out.push(at);
    for (let at = start + STEP; at < start + long + GAP; at += STEP) out.push(at);
    return out;
  }

  /** A place for each tag. `wants` has the box and the width of each one, `boxes` are all
   *  parts, `room` has the rest of the drawing, and `zones` are the groups: a tag stands in one or out of it, never half. */
  function place(wants, room) {
    const { boxes, zones = [] } = room, taken = [...busy(room), ...boxes];
    return wants.map(({ box, w }) => {
      const free = (spot) => !taken.some((one) => meet(spot, one, AIR)) && zones.every((zone) => !meet(spot, zone, AIR) || inside(spot, zone));
      let best = null;
      for (let far = 60; !best && far < 4000; far *= 2.5) {
        for (const y of steps(box.y, box.h, HIGH, far)) {
          for (const x of steps(box.x, box.w, w, far)) {
            const spot = { x, y, w, h: HIGH }, away = apart(spot, box);
            if (away < GAP) continue;
            // Under the box and at its left edge is the first choice. Nearer to another box, a tag seems to belong there.
            const cost = away * 4 + (y < box.y ? 14 : 0) + (y > box.y - HIGH && y < box.y + box.h ? 20 + Math.abs(y + HIGH / 2 - box.y - box.h / 2) * 0.3 : Math.abs(x - box.x) * 0.15)
              + (boxes.some((one) => one !== box && apart(spot, one) < away) ? 120 : 0);
            if ((!best || cost < best.cost) && free(spot)) best = { ...spot, cost };
          }
        }
      }
      best ||= { x: box.x, y: box.y + box.h + GAP, w, h: HIGH };
      taken.push(best);
      return { x: best.x, y: best.y, w, h: HIGH };
    });
  }

  return { place, busy, meet };
})();
if (typeof module === "object") module.exports = Doors;
