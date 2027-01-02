/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What the script and the page both have to know, once. `rules.py` reads the same object, so it
 * must stay plain JSON. The words in "says" are what both of them tell people. */
const Rules =
{
  "colours": ["page", "zone", "box", "ink", "quiet", "line", "rim", "signal"],
  "contrast": [
    ["ink", "page", 4.5], ["ink", "box", 4.5], ["quiet", "page", 4.5], ["quiet", "box", 4.5],
    ["ink", "zone", 4.5], ["quiet", "zone", 4.5], ["line", "page", 3]
  ],
  "choices": {
    "colour": ["role", "group", "part", "own"],
    "shape": ["round", "cut", "leaf", "scoop", "pill"],
    "edge": ["line", "double", "block", "none", "shadow", "corners", "hand", "offset", "under"],
    "side": ["solid", "soft", "open", "badge", "plain", "none"],
    "ground": ["fill", "line", "dash", "none"],
    "run": ["line", "rail"],
    "number": ["round", "square"],
    "logos": ["real", "none"],
    "bar": ["page", "ink"]
  },
  "strips": ["solid", "soft", "open"],
  "ranges": { "corner": [0, 28], "line": [0, 4], "pace": [200, 1500], "bend": [0, 24], "head": [0.6, 1.2] },
  "font": { "size": [20, 60], "weight": [300, 900], "names": ["text", "title"] },
  "paper": { "size": [8, 200], "wide": [0.3, 8], "strong": [0.02, 0.2] },
  "pen": [1, 4],
  "dot": "M4 12a8 8 0 1 0 16 0a8 8 0 1 0 -16 0z",
  "plain": {
    "corner": 8, "line": 1.25, "shape": "round", "edge": "line", "side": "plain", "ground": "fill", "run": "line",
    "number": "round", "bend": 10, "head": 0.8, "fills": [], "zones": [], "bar": "page", "paper": null, "sign": [],
    "rider": { "name": "Dot", "path": "M4 12a8 8 0 1 0 16 0a8 8 0 1 0 -16 0z", "turn": false }, "riders": [],
    "pace": 750, "colour": "role", "logos": "real", "why": "", "groups": []
  },
  "noFont": "system-ui, 'Segoe UI', Arial, sans-serif",
  "grids": { "sign": 48, "rider": 24, "paper": 400, "icon": 24 },
  "longest": 1500,
  "longestIcon": 1200, "longestShape": 6000,
  "mostPlaces": 1000,
  "mostShapes": 6,
  "mostRiders": 8,
  "mostFills": 6,
  "bigger": { "wide": [72, 0], "large": [72, 48] },
  "balanced": 0.9,
  "told": ["person", "screen", "door", "queue", "store", "question"],
  "roles": ["work", "screen", "door", "store", "queue", "person", "question"],
  "glyphs": {
    "work": "M12 5.8a6.2 6.2 0 1 0 0 12.4a6.2 6.2 0 1 0 0-12.4z M12 9.6a2.4 2.4 0 1 0 0 4.8a2.4 2.4 0 1 0 0-4.8z M12 5.8V3.4 M12 18.2v2.4 M5.8 12H3.4 M18.2 12h2.4 M7.6 7.6L5.9 5.9 M16.4 16.4l1.7 1.7 M7.6 16.4l-1.7 1.7 M16.4 7.6l1.7-1.7",
    "screen": "M3 5h18v13H3z M3 9h18 M9 21h6",
    "door": "M4 20V4h16v16 M8 12h8 M13 9l3 3l-3 3",
    "queue": "M4 6v12 M9 6v12 M14 6v12 M18 9l3 3l-3 3",
    "store": "M4 6c0-3.4 16-3.4 16 0s-16 3.4-16 0z M4 6v12c0 3.4 16 3.4 16 0V6 M4 12c0 3.4 16 3.4 16 0",
    "person": "M12 3.5a4 4 0 1 0 0 8a4 4 0 1 0 0-8z M4 20.5c0-8 16-8 16 0",
    "question": "M7 8.4a5 5 0 1 1 7.6 4.3c-1.7 1-2.6 1.9-2.6 3.7 M12 20.6v0.01"
  },
  "dash": { "outside": "6 4", "wait": "7 5" },
  "eyes": {
    "every": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
    "grey": [[0.2126, 0.7152, 0.0722], [0.2126, 0.7152, 0.0722], [0.2126, 0.7152, 0.0722]]
  },
  "clear": 20,
  "strong": { "page": 18, "poster": 40, "box": 30, "grey": 2.5 },
  "bauhaus": {
    "fonts": ["futura", "jost", "century gothic", "avant garde", "avantgarde", "kabel", "josefin sans", "bauhaus"],
    "words": ["a font like Futura", "one pure red", "thick black lines"]
  },
  "everywhere": [
    "inter", "roboto", "poppins", "montserrat", "space grotesk", "outfit", "sora", "manrope", "dm sans",
    "plus jakarta sans", "geist", "fraunces", "instrument serif", "playfair display"
  ],
  "common": [
    "arial", "helvetica", "helvetica neue", "georgia", "times new roman", "times", "verdana", "tahoma", "trebuchet ms",
    "courier new", "courier", "segoe ui", "system-ui", "gill sans", "sans-serif", "serif", "monospace", "cursive"
  ],
  "times": { "ms": 1, "s": 1000, "min": 60000, "h": 3600000, "day": 86400000, "week": 604800000, "month": 2592000000, "year": 31536000000 },
  "breaks": {
    "east": "\\u3000-\\u30ff\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\u9fff\\uf900-\\ufaff\\uff01-\\uff9f",
    "closes": "、。，．・：；？！ー々ゝゞヽヾ〜～」』）】〉》〕］｝…‥”’,.!?:;)}%ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ",
    "opens": "「『（【〈《〔［｛“‘({"
  },
  "slow": 0.4,
  "speeds": { "slow": 0.6, "medium": 1, "fast": 1.5, "faster": 2.2, "fastest": 3.5 },
  "iconKb": 40,
  "iconShapes": [
    "svg", "g", "defs", "symbol", "use", "title", "desc", "metadata", "style", "path", "rect", "circle", "ellipse",
    "line", "polyline", "polygon", "linearGradient", "radialGradient", "stop", "clipPath", "mask"
  ],
  "says": {
    "l_none": "This drawing has no look yet. Make one from its own context, as references/look.md says: three real things from this business, and the colours, the font, the sign and the running icons that come from them. It also says when to ask the user.",
    "l_few": "The look has no {x} by {t}. The other colours follow from page, ink and signal, but these three come from the context.",
    "l_colour": "{t} colour \"{x}\" must look like #1A2B3C.",
    "l_weak": "{t}: {a} on {b} has contrast {n}. It needs {m}.",
    "l_size": "The \"size\" of the title must be a number from {a} to {b}.",
    "l_weight": "The \"weight\" of the font must be a number from {a} to {b}.",
    "l_names": "\"names\" of the font is \"text\" or \"title\".",
    "l_font": "The font may only hold names, commas and single quotes.",
    "l_why": "\"why\" is one short sentence: the reason to recommend this look.",
    "l_name": "\"name\" is one short text, and \"from\" is a list of short texts.",
    "l_range": "\"{x}\" must be a number from {a} to {b}.",
    "l_choice": "\"{x}\" is {y}.",
    "l_side": "A \"shape\" needs \"side\": \"badge\", \"plain\" or \"none\".",
    "l_list": "Every colour in \"{x}\" must look like #1A2B3C.",
    "l_sign": "\"sign\" has up to {n} shapes, like [[\"ink\", \"M4 4h40v40H4z\"]].",
    "l_sign_one": "Every shape of \"sign\" is [colour, path], or [colour, path, 2] for a drawn line. Colours: {x}.",
    "l_sign_pen": "The width of a line in \"sign\" must be a number from {a} to {b}.",
    "l_rider": "{x} is {\"name\": \"Boat\", \"path\": \"M...\", \"turn\": true or false}.",
    "l_riders": "\"riders\" is a list of up to {n} more running icons, each one like \"rider\".",
    "l_rider_copy": "The picture in {x} is no safe SVG and no PNG.",
    "l_paper": "\"paper\" is {\"size\": 48, \"path\": \"M...\", \"wide\": 1, \"strong\": 0.08}.",
    "l_paper_n": "\"{x}\" of the paper must be a number from {a} to {b}.",
    "l_path": "{x} must be one plain SVG path that begins with M.",
    "l_path_long": "{x} is too detailed. Keep it under {n} characters.",
    "l_path_out": "{x} goes outside its {n} by {n} grid.",
    "a_from": "\"from\" names no real things from this context. Then it could be anybody's.",
    "a_bare": "the look has no {x} of its own. Take it from its things.",
    "a_violet": "violet is the usual pick without an idea. What is violet in this business?",
    "a_cream": "cream paper and a clay colour: many AI pages look like this.",
    "a_neon": "nearly black with one neon colour: the usual \"tech\" look.",
    "a_font": "{x} is a font that is everywhere.",
    "a_teal": "teal on a quiet page is the next usual pick. What is teal in this business?",
    "a_poster": "thick lines and a hard edge: the usual poster look. One of the two is enough.",
    "a_bauhaus": "{x}: together that is a Bauhaus poster, and it looks the same in every business. Take these from your things.",
    "a_under": "a line on one side only looks like a web card. Use a whole line, or none.",
    "a_badge": "every box has its icon in a small dark shape, and many AI drawings look like this. The icon can stand alone, with \"side\": \"plain\".",
    "a_grey": "everything is grey with one accent. Give the page a tint from this context.",
    "a_turns": "the running icon {x} turns with its arrow, but only {n}% is the same above and below its middle. Make both sides the same.",
    "a_stays": "the running icon {x} doesn't turn, and only {n}% is the same from all four sides. Take an even shape, or let one that points to the right turn.",
    "a_page": "by {t}, the whole page is a strong colour. A tint of it is enough.",
    "a_all": "by {t}, the page, the boxes and the main run are strong together.",
    "a_boxes": "{n} strong box colours. Keep one or two that mean something.",
    "a_groups": "{n} groups have a strong colour. Tints are enough to tell them apart."
  }
};
if (typeof module === "object") module.exports = Rules;
