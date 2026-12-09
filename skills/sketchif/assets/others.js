/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Files for other tools, in the look that people see. The script writes the same ones
 * (`worn.py`, `mermaid.py`), and a test compares
 * them letter by letter. `scene.py` puts what a map shows into the page, once and without colours. */
const Others = (() => {
  "use strict";
  const { g } = Shapes;
  const line = (text) => String(text ?? "").trim().split(/\s+/u).join(" ");
  /** The data as the script reads it: every part, group and link in its full form, by id. */
  function opened({ id, source, scene }) {
    const { links, runs } = Runs.open(source), groups = new Map(Object.entries(source.groups || {}).map(([key, one]) => [key, { name: key, ...(typeof one === "string" ? { name: one } : one) }]));
    const parts = new Map(Object.keys(source.parts).map((key) => [key, { ...Wear.whole(source, key), inside: source.parts[key].inside }]));
    return { id, source, scene, links, runs, groups, parts, title: source.title || "Untitled", order: { parts: [...parts.keys()], groups: [...groups.keys()] } };
  }
  /** All drawings of a page, the big one first. A smaller one without a title has the name of the box that holds it. */
  function all(levels) {
    const out = levels.map(opened);
    for (const one of out.slice(1)) one.title = one.source.title || out.flatMap(({ parts }) => [...parts.values()]).find((part) => part.inside === one.id)?.name || one.id;
    return out;
  }

  /* ---------- a look on the boxes ---------- */
  /** The colours of one map. The shapes of a box are the ones of the page, taken apart: its fill and its
   *  edge become a shape of the other tool, and what lies over it a small picture. */
  function worn(one, look, c) {
    const ground = (id) => {
      let depth = 0;
      for (let up = id ?? null; up !== null; up = one.groups.get(up).in ?? null) depth += 1;
      return look.ground !== "fill" || !(depth % 2) ? c.page : c[`zone${one.order.groups.indexOf(id)}`] || c.zone;
    };
    const title = (id) => (look.zones.length ? Skin.wordsOn(ground(id), c) : c.ink);
    function part(id, box = { x: 0, y: 0, w: 168, h: 72 }) {
      const about = one.parts.get(id), own = Shapes.dressed(about, look, c, one.order), n = one.order.groups.indexOf(about.group);
      const [, behind, form, pen, over] = /^(.*?)<(?:rect|path) ([^>]*)class="box" ([^>]*)\/>(.*)$/s.exec(Shapes.body(about, n < 0 ? null : n, box, look, own, ground(about.group)));
      const said = Object.fromEntries([...`${form}${pen}`.matchAll(/([\w-]+)="([^"]*)"/g)].map(([, name, value]) => [name, value])), dark = Shapes.filled(about, look);
      const LOGO = /<image x="([^"]*)" y="([^"]*)"[^>]*\/>/, LETTERS = /<text x="([^"]*)" y="([^"]*)" font-size="([^"]*)" [^>]*fill="([^"]*)"[^>]*>([^<]*)<\/text>/;
      return {
        fill: said.fill, edge: said.stroke, line: Number(said["stroke-width"]), round: Number(said.rx || 0), dash: about.outside, behind, over: over.replace(LOGO, "").replace(LETTERS, ""),
        ink: dark ? c.page : own.ink, quiet: dark ? c.pale : own.quiet, alarm: dark ? c.page : own.alarm, strong: own.edge || c.ink,
        logo: LOGO.exec(over)?.slice(1, 3).map(Number), letters: LETTERS.exec(over)?.slice(1).map((value, i) => (i < 3 ? Number(value) : value)), icon: look.icons[about.icon],
      };
    }
    return { ground, title, part };
  }
  /** The step numbers of the main run in front of the name of an arrow, like "1, 5: HTTPS". */
  const label = ({ steps = [], words }) => [steps.join(", "), words].filter(Boolean).join(": ");

  /* ---------- Mermaid ---------- */
  const SHAPES = { work: ['["', '"]'], screen: ['[/"', '"/]'], door: ['{{"', '"}}'], queue: ['[["', '"]]'], store: ['[("', '")]'], person: ['(["', '"])'], question: ['{"', '"}'] };
  const KEPT = /^(end|graph|flowchart|subgraph|style|linkstyle|classdef|class|click|call|href|direction|default|interpolate|accdescr|acctitle)\b/i;
  const safe = (text) => [...line(text)].map((char) => ({ "#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;" }[char] || char)).join("");
  function flowchart(one, look, c) {
    const names = new Map(), taken = new Set(), name = (id) => names.get(id), wear = worn(one, look, c), full = new Set(), out = [];
    for (const key of [...one.order.parts, ...one.order.groups.map((id) => `group ${id}`)]) {
      let now = key.replace(/^group /, "").replace(/-(?=-|$)/g, "_").replace(/[^A-Za-z0-9_-]/g, "_");
      if (KEPT.test(now)) now = `the_${now}`;
      while (taken.has(now)) now += "_";
      taken.add(now); names.set(key, now);
    }
    for (const part of one.parts.values()) for (let up = part.group; up !== null; up = one.groups.get(up).in ?? null) full.add(up);
    const words = (part) => {
      const { fact = [], tally, why = [], sign } = one.scene.parts[part.id], [kind, much = ""] = sign || [], [n, m] = much.split("/");
      return [part.name, part.kind, ...fact, tally?.[0], ...why.map((row) => row.filter(Boolean).join(" ")), sign && say(`draw_needs_${kind}`, { n, m })].filter(Boolean).map(safe).join("<br>");
    };
    const scope = (group, pad) => {
      for (const part of one.parts.values()) if (part.group === group) out.push(`${pad}${name(part.id)}${SHAPES[part.mark][0]}${words(part)}${SHAPES[part.mark][1]}`);
      for (const [id, about] of one.groups) if ((about.in ?? null) === group && full.has(id)) { out.push(`${pad}subgraph ${name(`group ${id}`)}["${safe(about.name)}"]`); scope(id, `${pad}  `); out.push(`${pad}end`); }
    };
    scope(null, "  ");
    const keys = [...one.links.keys()], shown = one.scene.links;
    for (const link of one.links.values()) {
      const said = label(shown[link.key]), arrow = `${shown[link.key].back ? "<" : ""}${link.waits === false ? "-.->" : "-->"}`;
      out.push(`  ${name(link.start)} ${arrow}${said ? `|"${safe(said)}"|` : ""} ${name(link.end)}`);
    }
    for (const id of one.order.parts) {
      const own = wear.part(id), edge = ["none", "shadow"].includes(look.edge) && !own.dash ? "none" : own.strong;
      out.push(`  style ${name(id)} fill:${own.fill},color:${own.ink},stroke:${edge},stroke-width:${g(Math.max(1, own.line))}px${own.dash ? ",stroke-dasharray:6 4" : ""}`);
    }
    for (const id of one.order.groups) if (full.has(id)) out.push(`  style ${name(`group ${id}`)} fill:${wear.ground(id)},color:${wear.title(id)},stroke:${["line", "dash"].includes(look.ground) ? c.rim : "none"}`);
    const main = keys.map((key, n) => (shown[key].steps ? n : null)).filter((n) => n !== null);
    if (main.length) out.push(`  linkStyle ${main.join(",")} stroke:${c.tip},stroke-width:${g(Math.max(1, look.line) * 1.75)}px`);
    const colours = { background: c.page, primaryColor: c.box, primaryTextColor: c.ink, primaryBorderColor: c.ink, lineColor: c.line, clusterBkg: c.zone, clusterBorder: c.rim, edgeLabelBackground: c.page, titleColor: c.ink, fontFamily: look.font.text };
    const theme = ["---", "config:", "  theme: base", "  flowchart:", "    curve: linear", "  themeVariables:", ...Object.entries(colours).map(([key, value]) => `    ${key}: "${value}"`), "---"];
    return `${[...theme, "flowchart LR", ...out].join("\n")}\n`;
  }
  /** One drawing is plain Mermaid. With smaller ones inside, it's a text for a README, with a block for each. */
  function mermaid(levels, look, c) {
    const [first, ...rest] = all(levels), block = (one) => `\`\`\`mermaid\n${flowchart(one, look, c)}\`\`\``;
    if (!rest.length) return flowchart(first, look, c);
    return `${[`## ${line(first.title)}`, "", block(first), ...rest.flatMap((one) => ["", `### ${line(one.title)}`, "", block(one)])].join("\n")}\n`;
  }

  return { mermaid };
})();
if (typeof module === "object") module.exports = Others;
