/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The way that people came in: a small map of each drawing around the open one. The box that they went into is
 * bright, and a press on a map goes straight there. `inside.js` does the flight, and says where each run is. */
const Around = (() => {
  "use strict";
  const HIGH = 56, AIR = 12, NEAR = 6;   // so many of the nearest maps always show, and the first one

  /** A drawing with its boxes, groups and lines alone. At this size nobody can read a word. */
  function small(svg, part) {
    const rect = (b, more) => Wear.make("rect", { x: b.x, y: b.y, width: b.w, height: b.h, ...more });
    const groups = [...svg.querySelectorAll(".group > rect:first-child")].map(Wear.frame), boxes = [...svg.querySelectorAll(".part")].map((g) => [g.dataset.part, Wear.frame(g.querySelector(".box"))]);
    const lines = [...svg.querySelectorAll(".links .link .line")].map((line) => Wear.make("path", { d: line.getAttribute("d") })), all = [...groups, ...boxes.map(([, b]) => b)];
    const x = Math.min(...all.map((b) => b.x)) - AIR, y = Math.min(...all.map((b) => b.y)) - AIR, w = Math.max(...all.map((b) => b.x + b.w)) + AIR - x, h = Math.max(...all.map((b) => b.y + b.h)) + AIR - y;
    const out = Wear.make("svg", { viewBox: `${x} ${y} ${w} ${h}`, preserveAspectRatio: say.rtl ? "xMaxYMid" : "xMinYMid", "aria-hidden": "true" });
    out.style.setProperty("--wide", `${Math.round(Math.min(150, Math.max(64, (HIGH * w) / h)))}px`);
    out.append(...groups.map((b) => rect(b, { class: "zone", rx: 14 })), ...lines, ...boxes.map(([id, b]) => rect(b, { class: id === part ? "entered" : "", rx: 14 })));
    return out;
  }

  /** `way` gives the places from the big drawing down to the open one: { path, words, step, waits, svg }. */
  function create({ $, say, go, press, make }) {
    const strip = $("trail"), opener = $("way");
    let all = "";   // the place where people opened the maps in between
    // With many drawings in little room, the nearest ones are in sight.
    const last = () => { strip.scrollLeft = say.rtl ? -strip.scrollWidth : strip.scrollWidth; strip.scrollTop = strip.scrollHeight; };
    function open(yes) { strip.classList.toggle("shown", yes); opener.setAttribute("aria-expanded", String(yes)); if (yes) last(); }
    function draw(way) {
      const inside = way.length > 1, at = way.at(-1);
      strip.hidden = opener.hidden = !inside;
      if (!inside) { open(false); strip.replaceChildren(); return; }
      Buttons.set(opener, at.words, "route");
      // A long way is folded: the first map, a button for those in between, and the nearest ones.
      const folded = way.length > NEAR + 3 && all !== at.path ? way.length - NEAR - 2 : 0;
      strip.classList.toggle("unfolded", way.length > NEAR + 3 && !folded);
      const unfold = () => { all = at.path; draw(way); strip.querySelectorAll("button")[1].focus({ preventScroll: true }); };
      strip.replaceChildren(make("ol", {}, ...way.map(({ path, words, name, step, waits, svg }, n) => {
        if (n > 0 && n <= folded) return n > 1 ? null : make("li", {}, make("button", { type: "button", className: "fold", textContent: `+${folded}`, ariaLabel: say("levels_between", { n: folded }), onclick: unfold }));
        if (n === way.length - 1) { const here = make("span", { className: "here" }, make("b", { textContent: words }), make("span", { className: "step", textContent: say("level_n", { n }) })); here.setAttribute("aria-current", "location"); return make("li", {}, here); }
        const button = make("button", { type: "button", ariaLabel: say.list([say("up_to", { x: name }), step].filter(Boolean)), onclick: () => { open(false); go(path); } }, small(svg, Nest.below(path, at.path)), make("b", { textContent: words }),
          step && make("span", { className: "step" }, waits && Buttons.sign("clock"), make("span", { textContent: step })));
        button.dataset.hint = say("up_to", { x: name });
        return make("li", {}, button);
      })));
      last();
    }
    opener.addEventListener("click", () => open(!strip.classList.contains("shown")));
    addEventListener("pointerdown", (event) => { if (!strip.contains(event.target) && !opener.contains(event.target)) open(false); }, true);
    strip.addEventListener("keydown", (event) => { if (event.key === "Escape" && strip.classList.contains("shown")) { event.stopPropagation(); open(false); opener.focus(); } });
    return { draw };
  }

  return { create };
})();
if (typeof module === "object") module.exports = Around;
