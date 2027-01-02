/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What the page has to know about each view. The map is the first one, and `views.py` names the
 * others. A view adds itself with `Views.add`, and nothing else on the page asks for its name.
 *
 *   clear      how small the view may be when a film begins, so that people can read it. Without it,
 *              the film begins with the whole view, as the page always does
 *   top        the top of the view, given the frame of everything in it
 *   heads      heads that stay in sight: (svg) => { nodes, top, high }. The first node is the ground.
 *              With `left`, they also stay when people move to the side
 *   ground     put the look on what lies behind: ({ svg, look, source, ink }) => {}
 *   row        put the look on one step: (row, the same) => {}
 *   coloured   true when a step stands on a colour of its own
 *   columns    true when a step goes from the column of one part to that of another
 *   moves      true when the points of a run move here
 *   holds      where the sign for a smaller drawing stands: (row, part, svg) => { x, y }
 *   time       where the time of a step stands: (row) => [{ x, y, off, left }], or nothing
 *   narrow     how wide the time of a step may get before it needs a second line
 *   runs       false when the view shows no run. Then the bar below goes away
 *   whole      more boxes that people see when they see everything: (svg) => [{ x, y, w, h }]
 *   trace      its steps belong to several runs, so it says itself which ones it shows now:
 *              ({ svg, run, runs, index, moment, off, walk }) => {}. After it, `data-step` counts
 *   open       what people can do here: (svg, app) => {}. It runs when they come to this sheet, and
 *              what it gives back runs when they leave it
 *
 * A view with a table of its own has one sheet for each entry, with `data-item` in place of `data-run`,
 * and the page lets people choose between them. */
const Views = (() => {
  "use strict";
  const all = {}, NONE = {};
  const add = (name, traits) => { all[name] = { ...all[name], ...traits }; };
  const of = (name) => all[name] || NONE;

  const num = (node, name) => Number(node.getAttribute(name));
  const frame = (node) => Wear.frame(node), make = (tag, values) => Wear.make(tag, values);  // `wear.js` comes later
  const above = (svg, low, but) => [...svg.querySelectorAll("text")].filter((text) => !text.closest(but) && num(text, "y") < low);
  const first = (svg) => Math.min(...[...svg.querySelectorAll(".row .press")].map((node) => num(node, "y")));

  add("map", { moves: true });

  add("steps", {
    clear: 0.6,  // the words of the steps are bigger
    columns: true, moves: true,
    heads(svg) {
      const home = frame(svg.querySelector("rect.page")), at = frame(svg.querySelector(".part .box"));
      const ground = make("rect", { class: "stuck", x: home.x, y: at.y - 14, width: home.w, height: at.h + 28, fill: "var(--page)", opacity: 0 });
      return { nodes: [ground, ...above(svg, first(svg), ".row, .title, .part, .split"), svg.querySelector(".heads-at")], top: at.y - 14, high: at.h + 28 };
    },
    holds(row, part, svg) {
      const b = frame(row.querySelector(".press")), head = frame(svg.querySelector(`.part[data-part="${part}"] .box`));   // beside the number, under its part
      return { x: head.x + head.w / 2 + 30 * Mirror.side, y: b.y + b.h / 2 };
    },
    time(row) {
      for (const text of row.querySelectorAll(".patch + text")) { text.classList.add("row-words"); text.previousElementSibling.classList.add("row-words"); }
      const line = row.querySelector(".line")?.getBBox();
      return line && [{ x: line.x + line.width / 2, y: line.y + line.height / 2, off: 0 }];
    },
  });

  add("lanes", {
    clear: 0.75, coloured: true, narrow: 178,
    top: () => -14,
    heads(svg) {
      const high = first(svg) - 20, lanes = [...svg.querySelectorAll("rect.lane")], copies = lanes.map((lane) => lane.cloneNode());
      for (const copy of copies) { copy.setAttribute("height", high); copy.setAttribute("class", "stuck copy"); }
      const ground = make("rect", { class: "stuck", x: 0, y: -14, width: lanes.reduce((sum, lane) => sum + num(lane, "width"), 0), height: 14, fill: "var(--page)", opacity: 0 });
      return { nodes: [ground, ...copies, ...above(svg, high, ".row, .title").filter((text) => num(text, "y") > 0)], top: 0, high };
    },
    holds(row) { const b = frame(row.querySelector(".press")); return { x: Mirror.end(b, 6), y: b.y + b.h - 6 }; },
    time(row) {
      const texts = [...row.querySelectorAll(':scope > text[data-size="12"]:not([text-anchor=middle])')];
      texts.forEach((text) => text.classList.add("row-words"));
      return texts.length ? [{ x: num(texts[0], "x") - 3 * Mirror.side, y: num(texts[0], "y") - 1, off: 0, left: true }] : null;
    },
  });

  // What a process shows is in `flow.js`.
  add("process", { clear: 0.75, coloured: true, whole: (svg) => [...svg.querySelectorAll("rect.pool")].map(frame) });

  add("plan", { clear: 0.62, runs: false, top: () => -14 });  // the rest is in `plan.js`

  return { add, of };
})();
if (typeof module === "object") module.exports = Views;
