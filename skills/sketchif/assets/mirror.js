/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A drawing for people who read from right to left. `mirror.py` turns the finished picture about its
 * middle, and this file does it on the page. A look draws from left to right, as always: `back` turns
 * the picture to that side before, and `there` turns it again after. Whatever people see and press is
 * the turned one, so the camera, the points and the presses need nothing. In a language from left to
 * right, nothing here does anything. */
const Mirror = (() => {
  "use strict";
  const GRIDS = { mark: 24, does: 24, sign: 48 }, STILL = ["defs", "style", "title", "desc", "svg"];  // the same as in `mirror.py`
  const g = (n) => String(Number(n.toFixed(3)));
  const NUMBER = /-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/g, SPOT = /^-?[\d.]+ -?[\d.]+$/;
  /** A line of a picture has to say itself that it goes from right to left. */
  function line(words) {
    if (!say.rtl) return words;
    const own = say.whole(words);
    return /^[\p{L}\p{N}_]*$/u.test(own) || /^\u2068[^\u2068\u2069]*\u2069$/.test(own) ? own : `\u2067${own}\u2069`;
  }
  /** The words alone again, as a look needs them. */
  const bare = (words) => words.replace(/^\u2067([^]*)\u2069$/, "$1").replace(/^\u2068([^\u2068\u2069]*)\u2069$/, "$1");
  const SIDES = { start: "end", end: "start" };

  /** One step of a path. A small letter counts from the last point, so there only the way turns. */
  function step(sign, numbers, middle) {
    const many = { A: 7, H: 1 }[sign.toUpperCase()] || 2;
    let count = -1;
    return sign + numbers.replace(NUMBER, (one) => {
      const n = (count += 1) % many;
      if ("VvZz".includes(sign)) return one;
      if (many === 7 && n === 4) return Number(one) ? "0" : "1";  // an arc goes around the other way
      if (n !== (many === 7 ? 5 : 0)) return one;
      return g(sign === sign.toLowerCase() ? -one : middle - one);
    });
  }
  const way = (d, middle) => d.replace(/([A-DF-Za-df-z])([^A-DF-Za-df-z]*)/g, (_, sign, numbers) => step(sign, numbers, middle));

  /** Turn one shape and all in it. `middle` is twice the place of the line in which it turns. */
  function turn(node, middle, out = true) {
    const name = node.localName, get = (key) => node.getAttribute(key), set = (key, value) => node.setAttribute(key, value), move = get("transform");
    let inside = STILL.includes(name) ? null : middle;
    if (move) {
      const [, x, y, size] = /^translate\((\S+) (\S+)\)(?: scale\((\S+)\))?$/.exec(move) || [], grown = /^scale\((\S+)\)$/.exec(move)?.[1];
      if (size) return set("transform", `translate(${g(middle - x - (GRIDS[get("class")] || 0) * size)} ${y}) scale(${size})`);
      if (grown) inside = middle / grown; else if (y === undefined) return undefined; else set("transform", `translate(${g(-x)} ${y})`);
    }
    if (get("x") !== null && !/[^\d.]/.test(get("width") || "0")) set("x", g(middle - get("x") - (get("width") || 0)));
    if (get("cx") !== null) set("cx", g(middle - get("cx")));
    if (get("d") !== null) set("d", way(get("d"), middle));
    if (get("data-way") !== null) set("data-way", get("data-way").replace(/-?[\d.]+(?=,)/g, (x) => g(middle - x)));
    for (const key of ["data-tip", "data-at"]) if (SPOT.test(get(key) || "")) set(key, get(key).replace(/^-?[\d.]+/, (x) => g(middle - x)));
    if (get("data-at")?.startsWith("{")) { const at = JSON.parse(get("data-at")); set("data-at", JSON.stringify({ ...at, x: Number(g(middle - at.x - at.w)) })); }
    const aside = node.style?.getPropertyValue("--aside");
    if (aside) node.style.setProperty("--aside", `${-Number.parseFloat(aside)}px`);
    if (name === "text") { const side = get("text-anchor") || "start"; if (side in SIDES) { if (side === "end") node.removeAttribute("text-anchor"); else set("text-anchor", "end"); } }  // it begins at its other end
    if (inside === null) return undefined;
    for (const child of node.childNodes) {
      if (child.nodeType === 1) turn(child, inside, out);
      else if (["text", "tspan"].includes(name)) child.data = out ? line(child.data) : bare(child.data);
    }
    return undefined;
  }
  function whole(svg, out) {
    if (!say.rtl) return;
    const [x, , wide] = svg.dataset.full.split(" ").map(Number);
    for (const child of svg.childNodes) if (child.nodeType === 1) turn(child, 2 * x + wide, out);
  }
  const back = (svg) => whole(svg, false), there = (svg) => whole(svg, true);

  return {
    turn, back, there, line,
    /** Draw something in a finished picture as if it went from left to right. */
    within(svg, action) { back(svg); const result = action(); there(svg); return result; },
    /** 1 where people read from left to right, and -1 for the other way. */
    get side() { return say.rtl ? -1 : 1; },
    /** This far into a box from the end of its words. */
    end: (box, far) => (say.rtl ? box.x + far : box.x + box.w - far),
    /** The frame of some words loses room at their end, and its group stays in the middle. */
    trim(frame, by, group) {
      frame.setAttribute("width", frame.getAttribute("width") - by);
      if (say.rtl) frame.setAttribute("x", Number(frame.getAttribute("x")) + by);
      group.setAttribute("transform", `translate(${say.rtl ? -by / 2 : by / 2} 0)`);
    },
  };
})();
if (typeof module === "object") module.exports = Mirror;
