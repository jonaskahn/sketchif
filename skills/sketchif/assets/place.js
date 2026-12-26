/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Boxes, how big they are, and the border of a group. The twin of `place.py`, for boxes that have a
 * place already: a new drawing is laid out by the script. */
const Place = (() => {
  "use strict";
  const UNIT = 12, SIZES = 2, GROUP_PAD = 24, GROUP_TITLE = 36, NUMBER = 22, TITLE_TOP = 9, TITLE_HIGH = 15;
  const NAME_SIZE = 15, KIND_SIZE = 12.5, LABEL_SIZE = 12.5, TITLE_SIZE = 14, NAME_LINE = 18, KIND_LINE = 16;
  const MARK_ROOM = 60, PAD = 14, SCREEN_BAR = 12, MORE_ROOM = { queue: 24, person: 12 };
  const FACT_SIZE = 12, FACT_LINE = 16, FACT_GAP = 6, FACT_LINES = 2, TEXT_LIMIT = 150, FACT_LIMIT = 175;

  const box = (x, y, w, h) => ({ x, y, w, h, right: x + w, bottom: y + h, middle: [x + w / 2, y + h / 2] });
  const grow = (one, by) => box(one.x - by, one.y - by, one.w + 2 * by, one.h + 2 * by);
  const hits = (a, b) => a.x < b.right && b.x < a.right && a.y < b.bottom && b.y < a.bottom;
  const shift = (one, dx, dy) => box(one.x + dx, one.y + dy, one.w, one.h);
  /** The smallest box around some others, or null when there are none. */
  function around(boxes) {
    if (!boxes.length) return null;
    const x = Math.min(...boxes.map((one) => one.x)), y = Math.min(...boxes.map((one) => one.y));
    return box(x, y, Math.max(...boxes.map((one) => one.right)) - x, Math.max(...boxes.map((one) => one.bottom)) - y);
  }
  /** The next multiple of `step`, and the nearest line of the grid. A half goes to the even one, as in Python. */
  const up = (value, step) => Math.ceil(value / step) * step;
  function round(value) {
    const low = Math.floor(value), rest = value - low;
    return rest > 0.5 || (rest === 0.5 && low % 2) ? low + 1 : low;
  }
  const snap = (value) => round(value / UNIT) * UNIT;

  /** The lines of a part: its name, then its kind, then the one fact that every box shows. */
  function words(part, show) {
    return { names: Text.wrap(part.name, NAME_SIZE, TEXT_LIMIT), kinds: part.kind ? Text.wrap(part.kind, KIND_SIZE, TEXT_LIMIT) : [], fact: factOf(part, show) };
  }
  function factOf(part, show) {
    const found = show && part.facts.find((one) => one.name === show);
    if (!found) return [];
    const lines = Text.wrap(found.value || say("draw_fact", { x: show }), FACT_SIZE, FACT_LIMIT);
    if (lines.length <= FACT_LINES) return lines;
    let last = [...lines[FACT_LINES - 1]];
    while (Text.width(`${last.join("")}…`, FACT_SIZE) > FACT_LIMIT) last = [...last.slice(0, -1).join("").trimEnd()];
    return [...lines.slice(0, FACT_LINES - 1), `${last.join("")}…`];
  }

  /** How high the words of a part are, with the free space around them. Reasons stand below. */
  function high(part, show, { names, kinds, fact } = words(part, show)) {
    const tall = 2 * PAD + names.length * NAME_LINE + kinds.length * KIND_LINE + (fact.length ? FACT_GAP + fact.length * FACT_LINE : 0) + (part.mark === "screen" ? SCREEN_BAR : 0);
    return up(Math.max(72, tall), 24);
  }
  /** The size that a part needs for its text. */
  function size(part, show = "") {
    const all = words(part, show), { names, kinds, fact } = all, [right, below] = Counts.room(part);
    const text = Math.max(...names.map((line) => Text.width(line, NAME_SIZE)), ...kinds.map((line) => Text.width(line, KIND_SIZE)), ...fact.map((line) => Text.width(line, FACT_SIZE)));
    return [up(Math.max(168, MARK_ROOM + Math.max(text + right, Counts.wide(part)) + PAD + (MORE_ROOM[part.mark] || 0)), 24), up(high(part, show, all) + below, 24)].map((n, i) => n + (Rules.bigger[part.size]?.[i] || 0));
  }
  /** The room for the words on an arrow, with a number for each step of the main run. */
  const labelWidth = (name, steps = 0) => (name || steps ? Math.trunc(Text.width(name, LABEL_SIZE)) + 20 + NUMBER * steps : 0);
  /** The room that a group's name needs, with the little square before it. */
  const titleWidth = (name) => 19 + Text.width(name, TITLE_SIZE);

  /** Where the name of a group stands. A long one gets smaller, so it never leaves the group. */
  const titleBox = (border, name) => box(border.x + GROUP_PAD, border.y + TITLE_TOP, Math.min(titleWidth(name), border.right - 5 - border.x - GROUP_PAD), TITLE_HIGH);

  /** The border of every group that has parts, outermost first. */
  function borders({ parts, groups }, boxes) {
    const inside = new Map([...groups.keys()].map((id) => [id, []])), children = new Map([...groups.keys()].map((id) => [id, []])), found = new Map();
    for (const part of parts.values()) if (part.group && boxes.has(part.id)) inside.get(part.group).push(boxes.get(part.id));
    for (const group of groups.values()) if (group.group) children.get(group.group).push(group.id);
    const border = (id) => {
      const all = [...inside.get(id), ...children.get(id).map(border).filter(Boolean)], held = around(all);
      if (!held) return null;
      const x = held.x - GROUP_PAD, y = held.y - GROUP_TITLE, title = up(titleWidth(groups.get(id).name) + 2 * GROUP_PAD, UNIT);
      found.set(id, box(x, y, Math.max(held.right + GROUP_PAD - x, title), held.bottom + GROUP_PAD - y));
      return found.get(id);
    };
    for (const group of groups.values()) if (!group.group) border(group.id);
    return new Map([...found].sort(([, a], [, b]) => b.w * b.h - a.w * a.h));
  }

  return {
    UNIT, SIZES, GROUP_PAD, GROUP_TITLE, NUMBER, NAME_SIZE, KIND_SIZE, LABEL_SIZE, TITLE_SIZE, NAME_LINE, KIND_LINE, MARK_ROOM, SCREEN_BAR, FACT_SIZE, FACT_LINE, FACT_GAP, TITLE_TOP,
    box, grow, hits, shift, around, up, round, snap, words, high, size, labelWidth, titleWidth, titleBox, borders,
  };
})();
if (typeof module === "object") module.exports = Place;
