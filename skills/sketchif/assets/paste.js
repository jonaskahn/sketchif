/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * An icon that somebody pastes. It is text from outside, so it goes through the same rules as an
 * icon file (`picture.py`): plain shapes only, no code, nothing from outside, and not too big. It
 * then stays one closed picture, or, when it is a plain line icon, one path in the theme's colour. */
const Paste = (() => {
  "use strict";
  const MOST = 40 * 1024, SVG = "http://www.w3.org/2000/svg";
  const SHAPES = new Set(["svg", "g", "defs", "symbol", "use", "title", "desc", "metadata", "style", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "linearGradient", "radialGradient", "stop", "clipPath", "mask"]);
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

  /** `text` as an icon: { icon }, or { why } with what is wrong. */
  function read(text) {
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
    const bytes = new TextEncoder().encode(new XMLSerializer().serializeToString(root));
    return { icon: line(root) || { copy: `data:image/svg+xml;base64,${btoa(Array.from(bytes, (one) => String.fromCharCode(one)).join(""))}`, wide: ratio(root), from: "your own SVG" } };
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
    return PATH.test(path) && path.length <= 1200 && !(path.match(/-?\d*\.?\d+/g) || []).some((one) => Math.abs(one) > 24) ? path : null;
  }
  return { read };
})();
if (typeof module === "object") module.exports = Paste;
