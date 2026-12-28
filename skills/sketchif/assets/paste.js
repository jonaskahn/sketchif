/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * An icon that somebody pastes. It is text from outside, so it goes through the same rules as an
 * icon file (`picture.py`): plain shapes only, no code, nothing from outside, and not too big. It
 * then stays one closed picture, or, when it is a plain line icon, one path in the theme's colour.
 * The same text can become a running icon, and that one gets its middle and its size here. */
const Paste = (() => {
  "use strict";
  const MOST = Rules.iconKb * 1024, SVG = "http://www.w3.org/2000/svg";
  const SHAPES = new Set(Rules.iconShapes);
  const OUTSIDE = /url\(\s*['"]?(?!#)|[@]import|javascript:|expression\(/i, PATH = /^[Mm][MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]*$/;

  /** Why this text can't be an icon, as a word for `say` and its values. */
  function unsafe(node) {
    // Notes that drawing apps leave behind. Nothing draws them.
    if (node.namespaceURI !== SVG) return /xhtml/.test(node.namespaceURI || "") ? ["v_shape", { x: node.localName }] : null;
    if (!SHAPES.has(node.localName)) return ["v_shape", { x: node.localName }];
    for (const { name, value } of node.attributes) {
      const key = name.split(":").at(-1).toLowerCase();
      if (key.startsWith("on")) return ["v_code", { x: key }];
      if (!name.startsWith("xmlns") && (OUTSIDE.test(value) || (key === "href" && !value.startsWith("#")))) return ["v_outside"];
    }
    return node.localName === "style" && OUTSIDE.test(node.textContent) ? ["v_outside"] : null;
  }

  /** `text` as a safe SVG: { root, all }, or { why } with what is wrong. */
  function open(text) {
    // The first lines of a file say nothing about the picture. A DOCTYPE with rules of its own stays out.
    const whole = String(text).trim().replace(/^\uFEFF?(?:\s*<\?xml[^>]*\?>|\s*<!--(?:(?!-->)[^])*-->|\s*<!DOCTYPE\s+svg[^>[]*>)*\s*/i, "");
    if (!whole) return { why: ["v_empty"] };
    if (new Blob([whole]).size > MOST) return { why: ["v_big", { n: MOST / 1024 }] };
    if (/<!DOCTYPE|<!ENTITY/i.test(whole)) return { why: ["v_doctype"] };
    // Code from a web page often leaves out the name of the language.
    const own = (name, there, value) => (there && !new RegExp(`<svg[^>]*\\s${name}\\s*=`).test(whole) ? ` ${name}="${value}"` : "");
    const named = whole.replace(/<svg\b/, `<svg${own("xmlns", true, SVG)}${own("xmlns:xlink", whole.includes("xlink:"), "http://www.w3.org/1999/xlink")}`);
    const page = new DOMParser().parseFromString(named, "image/svg+xml"), root = page.documentElement;
    if (page.querySelector("parsererror") || root.localName !== "svg" || root.namespaceURI !== SVG) return { why: ["v_broken"] };
    if (!root.hasAttribute("viewBox") && !(root.hasAttribute("width") && root.hasAttribute("height"))) return { why: ["v_size"] };
    const all = [root, ...root.querySelectorAll("*")], wrong = all.map(unsafe).find(Boolean);
    if (wrong) return { why: wrong };
    if (!all.some((node) => ["path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "use"].includes(node.localName))) return { why: ["v_nothing"] };
    return { root };
  }
  /** An SVG as text that fits into the page. */
  function closed(root) {
    const bytes = new TextEncoder().encode(new XMLSerializer().serializeToString(root));
    return `data:image/svg+xml;base64,${btoa(Array.from(bytes, (one) => String.fromCharCode(one)).join(""))}`;
  }
  const FROM = "your own SVG";
  /** `text` as an icon: { icon }, or { why } with what is wrong. */
  function read(text) {
    const { root, why } = open(text);
    return why ? { why } : { icon: line(root) || { copy: closed(root), wide: ratio(root), from: FROM } };
  }

  function ratio(root) {
    const box = (root.getAttribute("viewBox") || "").match(/-?\d*\.?\d+/g) || [], [w, h] = box.length > 3 ? box.slice(2).map(Number) : ["width", "height"].map((name) => Number.parseFloat(root.getAttribute(name)));
    return w > 0 && h > 0 ? Number((w / h).toFixed(2)) : 1;
  }

  /* ---------- a plain line icon ---------- */
  const n = (node, name) => Number(node.getAttribute(name) || 0), short = (value) => Number(value.toFixed(3));
  const round = (cx, cy, rx, ry) => `M${short(cx - rx)} ${cy}a${rx} ${ry} 0 1 0 ${2 * rx} 0a${rx} ${ry} 0 1 0 ${-2 * rx} 0z`;
  const points = (node) => (node.getAttribute("points").match(/-?\d*\.?\d+(?:e-?\d+)?/gi) || []).reduce((out, one, i) => out + (i ? (i % 2 ? " " : "L") : "M") + one, "");
  const WAYS = {
    path: (node) => (node.getAttribute("d") || "").trim().replace(/^m\s*(-?\d*\.?\d+)[\s,]*(-?\d*\.?\d+)\s*,?\s*(?=([-\d.]?))/, (_, x, y, more) => `M${x} ${y}${more ? "l" : ""}`),
    line: (node) => `M${n(node, "x1")} ${n(node, "y1")}L${n(node, "x2")} ${n(node, "y2")}`,
    polyline: points, polygon: (node) => `${points(node)}z`,
    circle: (node) => round(n(node, "cx"), n(node, "cy"), n(node, "r"), n(node, "r")),
    ellipse: (node) => round(n(node, "cx"), n(node, "cy"), n(node, "rx"), n(node, "ry")),
    rect(node) {
      const [x, y, w, h] = ["x", "y", "width", "height"].map((name) => n(node, name)), r = Math.min(n(node, "rx") || n(node, "ry"), w / 2, h / 2), a = (dx, dy) => (r ? `a${r} ${r} 0 0 1 ${dx} ${dy}` : "");
      return `M${short(x + r)} ${y}h${short(w - 2 * r)}${a(r, r)}v${short(h - 2 * r)}${a(-r, r)}h${short(2 * r - w)}${a(-r, -r)}v${short(2 * r - h)}${a(r, -r)}z`;
    },
  };
  /** One path on the 24 by 24 grid, when the icon is only lines in one colour. Or else null. */
  function line(root) {
    if ((root.getAttribute("viewBox") || "").trim().split(/[\s,]+/).join(" ") !== "0 0 24 24") return null;
    const colours = new Set(), out = [];
    const take = (node, fill, stroke) => {
      if (["title", "desc", "metadata"].includes(node.localName) || node.namespaceURI !== SVG) return true;
      if (["transform", "style", "opacity", "stroke-dasharray", "clip-path", "mask"].some((name) => node.hasAttribute(name))) return false;
      const paint = node.getAttribute("fill") ?? fill, pen = node.getAttribute("stroke") ?? stroke;
      if (["svg", "g"].includes(node.localName)) return [...node.children].every((child) => take(child, paint, pen));
      if (!WAYS[node.localName]) return false;
      if (paint === "none" && (!pen || pen === "none")) return true;   // an empty frame that some sets have
      if (paint !== "none" || !pen || pen === "none") return false;
      colours.add(pen); out.push(WAYS[node.localName](node));
      return true;
    };
    const path = take(root) && colours.size === 1 ? out.join(" ") : "";
    return fits(path) ? path : null;
  }
  /** Can this path be a line icon? */
  const fits = (path) => { const own = Shapes.SHAPE.exec(path); return own ? PATH.test(own[7]) && own[7].length <= Rules.longestShape : PATH.test(path) && path.length <= Rules.longestIcon && inGrid(path); };
  const inGrid = (path) => !(path.match(/-?\d*\.?\d+/g) || []).some((one) => Math.abs(one) > 24);

  /* ---------- a running icon ---------- */
  const SAFE = ["title", "desc", "metadata", "defs"], CLEVER = ["style", "class", "opacity", "fill-opacity", "stroke-opacity", "stroke-dasharray", "clip-path", "mask", "filter"];
  /** The matrix [a, b, c, d, e, f] of a "transform", or null when it can do more than this. */
  function matrix(text) {
    let now = [1, 0, 0, 1, 0, 0];
    const left = (text || "").replace(/(\w+)\s*\(([^)]*)\)[\s,]*/g, (whole, name, list) => {
      const v = (list.match(/-?\d*\.?\d+(?:e-?\d+)?/gi) || []).map(Number), t = ((v[0] || 0) * Math.PI) / 180, [cos, sin] = [Math.cos(t), Math.sin(t)], [x, y] = [v[1] || 0, v[2] || 0];
      const step = { matrix: v, translate: [1, 0, 0, 1, v[0], x], scale: [v[0], 0, 0, v[1] ?? v[0], 0, 0], rotate: [cos, sin, -sin, cos, x - cos * x + sin * y, y - sin * x - cos * y] }[name];
      if (step?.length !== 6) return whole;
      now = after(now, step);
      return "";
    });
    return left.trim() ? null : now;
  }
  const after = ([a, b, c, d, e, f], [g, h, i, j, k, l]) => [a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f];
  const grey = (colour) => { const own = colour.trim().toLowerCase(), hex = /^#(?:([0-9a-f])([0-9a-f])([0-9a-f])|([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2}))$/.exec(own)?.slice(1).filter(Boolean); return ["currentcolor", "black", "white", "gray", "grey"].includes(own) || (hex && new Set(hex).size === 1); };

  /** One path with its middle on 12 12, when the picture has one quiet colour and is only filled, or only
   *  drawn with a line. It then wears the colour of the run. Or else null: a logo keeps its own colours. */
  function plain(root) {
    const colours = new Set(), kinds = new Set(), pieces = [], counts = [];
    const take = (node, fill, pen, at) => {
      if (SAFE.includes(node.localName) || node.namespaceURI !== SVG) return !node.querySelector?.("style");
      if (CLEVER.some((name) => node.hasAttribute(name))) return false;
      const paint = node.getAttribute("fill") ?? fill, line = node.getAttribute("stroke") ?? pen, move = node === root ? at : matrix(node.getAttribute("transform")), now = move && after(at, move);
      if (!now) return false;
      if (["svg", "g"].includes(node.localName)) return (node === root || node.localName === "g") && [...node.children].every((child) => take(child, paint, line, now));
      if (!WAYS[node.localName]) return false;
      const full = paint !== "none", drawn = line !== "none";
      if (!full && !drawn) return true;
      if (full && drawn && paint !== line) return false;
      colours.add(full ? paint : line); kinds.add(full ? "full" : "line");
      const [a, b, c, d, e, f] = now;
      const own = Rider.read(Rider.write(Rider.read(WAYS[node.localName](node)), (x, y) => [a * x + c * y + e, b * x + d * y + f], 4));
      pieces.push(...own); counts.push(own.length);
      return true;
    };
    if (!take(root, "black", "none", [1, 0, 0, 1, 0, 0]) || colours.size !== 1 || kinds.size !== 1 || ![...colours].every(grey) || !pieces.length) return null;
    const line = kinds.has("line");
    // Big numbers first come to the grid, because the balance is measured in its units.
    const [l, t, r, o] = Rider.balance({ path: Rider.write(pieces, undefined, 4) }).box, big = 20 / Math.max(r - l, o - t, 1e-6), near = Rider.read(Rider.write(pieces, (x, y) => [(x - (l + r) / 2) * big + 12, (y - (t + o) / 2) * big + 12], 4));
    // Shapes that lie on each other would become holes, so such a picture stays as it is.
    if (!line && counts.length > 1 && !apart(near, counts)) return null;
    const now = Rider.balance({ path: Rider.write(near, undefined, 4), line }), far = Math.max(now.x - now.box[0], now.box[2] - now.x, now.y - now.box[1], now.box[3] - now.y), size = Math.min(1.05, 11.5 / far);
    for (const digits of [2, 1]) {
      const path = Rider.write(near, (x, y) => [(x - now.x) * size + 12, (y - now.y) * size + 12], digits);
      if (path.length <= Rules.longest && inGrid(path)) return { path, turn: false, ...(line ? { line: true } : {}) };
    }
    return null;
  }
  /** True when no shape lies on another one: each alone fills as much as all of them together. */
  function apart(pieces, counts) {
    const all = Rider.corners(pieces), long = (row) => row.reduce((sum, [a, b]) => sum + b - a, 0);
    let first = 0, alone = 0, both = 0;
    const each = counts.map((count) => all.slice(first, first += count));
    for (let y = 1; y < 23; y += 0.5) { alone += each.reduce((sum, shape) => sum + long(Rider.filled(shape, y)), 0); both += long(Rider.filled(all, y)); }
    return alone > 0 && Math.abs(alone - both) / alone < 0.02;
  }

  /** The middle and the size of what a picture really shows, in its own units: { x, y, size }. */
  async function shown(root) {
    const box = (root.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number), [x, y, w, h] = box.length === 4 && box.every(Number.isFinite) ? box : [0, 0, Number.parseFloat(root.getAttribute("width")), Number.parseFloat(root.getAttribute("height"))];
    const long = Math.max(w, h), fine = 96, copy = root.cloneNode(true);
    for (const [name, value] of Object.entries({ viewBox: `${x + w / 2 - long / 2} ${y + h / 2 - long / 2} ${long} ${long}`, width: fine, height: fine })) copy.setAttribute(name, value);
    const image = Object.assign(new Image(), { src: closed(copy) }), paper = Object.assign(document.createElement("canvas"), { width: fine, height: fine }), pen = paper.getContext("2d", { willReadFrequently: true });
    await image.decode();
    pen.drawImage(image, 0, 0, fine, fine);
    const { data } = pen.getImageData(0, 0, fine, fine), seen = [fine, fine, 0, 0];
    for (let n = 3; n < data.length; n += 4) if (data[n] > 24) { const i = ((n - 3) / 4) % fine, j = Math.floor((n - 3) / 4 / fine); seen[0] = Math.min(seen[0], i); seen[1] = Math.min(seen[1], j); seen[2] = Math.max(seen[2], i + 1); seen[3] = Math.max(seen[3], j + 1); }
    if (seen[2] <= seen[0]) return null;
    const unit = long / fine, [l, t, r, o] = seen;
    return { x: x + w / 2 - long / 2 + ((l + r) / 2) * unit, y: y + h / 2 - long / 2 + ((t + o) / 2) * unit, size: Math.hypot(r - l, o - t) * unit };
  }
  /** A picture with colours of its own stands on a round white plate, so it is even on every side. */
  async function plate(root) {
    const middle = await shown(root);
    if (!middle) return null;
    const { x, y, size } = middle, make = (tag, given) => { const node = root.ownerDocument.createElementNS(SVG, tag); for (const [name, value] of Object.entries(given)) node.setAttribute(name, value); return node; };
    const out = make("svg", { viewBox: "0 0 24 24" }), inner = root.cloneNode(true);
    for (const [name, value] of Object.entries({ viewBox: `${short(x - size / 2)} ${short(y - size / 2)} ${short(size)} ${short(size)}`, x: 1.5, y: 1.5, width: 21, height: 21 })) inner.setAttribute(name, value);
    out.append(make("circle", { cx: 12, cy: 12, r: 12, fill: "#FFFFFF" }), inner);
    const copy = closed(out);
    return copy.length * 0.75 > MOST ? null : copy;
  }

  /** `text` as a running icon: { rider }, or { why } with what is wrong. */
  async function rider(text) {
    const { root, why } = open(text);
    if (why) return { why };
    const own = plain(root);
    if (own) {
      const { sides, over } = Rider.balance(own);
      // The same above and below, but with a front: it points to the right, so it can turn.
      return { rider: { ...own, turn: over >= Rules.balanced && sides < Rules.balanced, from: FROM } };
    }
    const copy = await plate(root).catch(() => null);
    return copy ? { rider: { copy, turn: false, from: FROM } } : { why: ["v_nothing"] };
  }
  /** An icon that looks up, turned to the right, so that it can follow the arrow. */
  const ahead = (path) => Rider.write(Rider.read(path), (x, y) => [24 - y, x]);

  return { read, rider, ahead, fits, matrix, FROM };
})();
if (typeof module === "object") module.exports = Paste;
