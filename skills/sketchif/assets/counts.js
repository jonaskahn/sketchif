/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The number on a box, and below it why people left: how much room they take, and their lines. The
 * twin of the last part of `counts.py`. `model.js` reads the numbers. */
const Counts = (() => {
  "use strict";
  const SIZE = 18, REASON_SIZE = 12.5, REASON_LINE = 18, EDGE = 16, GAP = 16, BETWEEN = 8, REASON_LIMIT = 190;
  const widest = (words) => Math.max(0, ...words.map((one) => Text.width(one, REASON_SIZE)));

  /** People left here, and nobody said why. When nobody left, there is nothing to say. */
  const open = (part) => part.reasons?.size === 0 && !(part.tally && part.tally.number === 0);
  /** The reasons as lines: [[number or "", words]]. A long reason goes on in the next line. */
  function rows(part) {
    if (open(part)) return [["", say("draw_why_open")]];
    return [...part.reasons || []].flatMap(([why, one]) => Text.wrap(one.number === null ? `${why}: ${one.words}` : why, REASON_SIZE, REASON_LIMIT)
      .map((line, n) => [n === 0 && one.number !== null ? one.words : "", line]));
  }
  /** How wide the numbers before the reasons are. */
  const column = (part) => widest(rows(part).map(([number]) => number));
  /** How big the number on a box is. "Not known" is words, so it's smaller. */
  const size = (part) => (part.tally.number === null ? 12 : SIZE);
  /** What the number and the reasons take from the box: [at the right, at the bottom]. */
  function room(part) {
    const many = rows(part).length;
    return [part.tally ? Text.width(part.tally.words, size(part)) + EDGE : 0, many ? many * REASON_LINE + GAP : 0];
  }
  /** How wide the reasons are, with their numbers. */
  function wide(part) {
    const first = column(part);
    return widest(rows(part).map(([, words]) => words)) + first + (first > 0 ? BETWEEN : 0);
  }

  return { SIZE, REASON_SIZE, REASON_LINE, EDGE, GAP, BETWEEN, rows, column, size, room, wide };
})();
if (typeof module === "object") module.exports = Counts;
