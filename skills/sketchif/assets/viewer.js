/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The page around a drawing. Everything is read from the JSON inside the page.
 * A run is a small simulation: switch a part off, and the page shows what still works.
 */
(function (root) {
  "use strict";

  const TIMES = { ms: 1, s: 1e3, min: 6e4, h: 36e5, day: 864e5, week: 6048e5, month: 2592e6 };
  const SHORTEST = 2;

  const entry = (value) => (typeof value === "string" ? { name: value } : value || {});

  /** Milliseconds for "40 ms" or "2 days", or null when nobody knows. */
  function timeOf(text) {
    const found = /^(\d+(?:\.\d+)?)\s*(ms|s|min|h|day|week|month)s?$/.exec(String(text ?? "").trim());
    return found ? Number(found[1]) * TIMES[found[2]] : null;
  }

  /** A short text for a time in milliseconds. */
  function sayTime(ms) {
    const [unit, size] = Object.entries(TIMES).reverse().find(([, size]) => ms >= size) || ["ms", 1];
    const count = Number((ms / size).toFixed(ms / size < 10 ? 1 : 0));
    return `${count} ${unit}${size >= TIMES.day && count !== 1 ? "s" : ""}`;
  }

  /** The full form of the drawing that the page needs. */
  function open(data) {
    const parts = new Map(), links = new Map(), runs = new Map();
    for (const [id, value] of Object.entries(data.parts || {})) parts.set(id, { id, name: id, ...entry(value) });
    for (const [key, value] of Object.entries(data.links || {})) {
      const [start, end] = key.split(" #")[0].split(" > ");
      links.set(key, { key, start, end, name: "", ...entry(value) });
    }
    for (const [id, value] of Object.entries(data.runs || {})) {
      runs.set(id, { id, name: id, ...value, steps: value.steps.map((step) => openStep(step)) });
    }
    return { parts, links, runs };
  }

  function openStep(raw) {
    const found = /^(\S+) ([<>]) (\S+?)( #\S+)?$/.exec(raw.on);
    const step = { ...raw, ms: timeOf(raw.takes), without: raw.without || {} };
    if (!found) return { ...step, part: raw.on, needs: [raw.on] };
    const [, a, way, b, extra = ""] = found;
    return { ...step, link: `${a} > ${b}${extra}`, back: way === "<", needs: way === "<" ? [b, a] : [a, b] };
  }

  /** Follow a run while some parts are off. It says "not known" instead of guessing. */
  function walk(run, off) {
    const skipped = new Map(), leftOut = new Set();
    for (const [index, step] of run.steps.entries()) {
      const broken = step.needs.filter((id) => off.has(id));
      if (!broken.length) continue;
      if (!index && off.has(step.needs[0]) && !(step.needs[0] in step.without)) {
        return { result: "stops", skipped, end: index, say: "nothing begins it" };
      }
      const [doer] = step.needs;
      if (off.has(doer) && leftOut.has(doer) && !(doer in step.without)) {
        skipped.set(index, "");
        continue;
      }
      const missing = broken.find((id) => !(id in step.without));
      if (missing) return { result: "not known", skipped, end: index, missing };
      const answers = broken.map((id) => /^(stop|go on)(?::\s*([\s\S]+))?$/.exec(step.without[id]));
      const stop = answers.find((answer) => answer[1] === "stop");
      if (stop) return { result: "stops", skipped, end: index, say: stop[2] || "" };
      skipped.set(index, answers[0][2] || "");
      broken.forEach((id) => leftOut.add(id));
    }
    return { result: skipped.size ? "works differently" : "works", skipped, end: null };
  }

  /**
   * Seconds on the screen for each step. Fixed steps keep their time. With a total, the
   * other steps share the rest, and a step that is slow in real life stays longer.
   */
  function share(steps, total) {
    const reading = steps.map((step) => Math.max(SHORTEST, 1.5 + step.say.split(/\s+/).length / 3));
    if (!total) return steps.map((step, i) => step.seconds || reading[i]);
    const loose = steps.map((step, i) => i).filter((i) => !steps[i].seconds);
    const fixed = steps.reduce((sum, step) => sum + (step.seconds || 0), 0);
    const spare = Math.max(0, total - fixed - loose.length * SHORTEST);
    const real = loose.reduce((sum, i) => sum + (steps[i].ms || 0), 0);
    const words = loose.reduce((sum, i) => sum + reading[i], 0);
    return steps.map((step, i) =>
      step.seconds || SHORTEST + spare * (real ? (step.ms || 0) / real : reading[i] / words));
  }

  /** Every part that can be reached by following the arrows one way. */
  function chain(links, id, way) {
    const found = new Set([id]), waiting = [id];
    const [from, to] = way === "out" ? ["start", "end"] : ["end", "start"];
    while (waiting.length) {
      const here = waiting.pop();
      for (const link of links.values()) {
        if (link[from] === here && !found.has(link[to])) { found.add(link[to]); waiting.push(link[to]); }
      }
    }
    return found;
  }

  function start(page) {
    const $ = (id) => page.getElementById(id);
    const source = JSON.parse($("drawing").textContent);
    const { parts, links, runs } = open(source);
    const svg = page.querySelector("#stage svg");
    const sheets = [...page.querySelectorAll("#stage > [data-view]")];
    const heads = sheets.slice(1).flatMap((sheet) => [...sheet.querySelectorAll("[data-part]")]);
    const all = (selector) => [...svg.querySelectorAll(selector)];
    const shapes = new Map(all("[data-part]").map((g) => [g.dataset.part, g]));
    const lines = new Map(all(".link").map((g) => [g.dataset.link, g]));
    const words = new Map(all(".label").map((g) => [g.dataset.link, g]));
    const bridges = all(".bridge");
    const small = root.matchMedia ? root.matchMedia("(max-width: 900px)") : { matches: false };
    const calm = root.matchMedia ? root.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
    const off = new Set();
    let view = "map";
    let chosen = null, run = null, clock = 0, index = -1, playing = false, last = 0, seconds = [], walked = null;

    const make = (tag, props = {}, ...children) => {
      const node = Object.assign(page.createElement(tag), props);
      node.append(...children.filter((child) => child !== null && child !== undefined));
      return node;
    };
    const press = (text, action, props = {}) => make("button", { type: "button", textContent: text, onclick: action, ...props });

    function light(partIds, linkKeys) {
      svg.classList.toggle("quiet", Boolean(partIds));
      for (const [id, g] of shapes) g.classList.toggle("lit", Boolean(partIds?.has(id)));
      for (const table of [lines, words]) {
        for (const [key, g] of table) g.classList.toggle("lit", Boolean(linkKeys?.has(key)));
      }
      follows();
    }

    /** A bridge is a small piece of its arrow, so it always looks the same. */
    function follows() {
      for (const g of bridges) g.setAttribute("class", lines.get(g.dataset.link).getAttribute("class").replace("link", "bridge"));
    }

    /** Finding the words in a file is less than a proof, so the page never says "true". */
    function origin(from, text) {
      const line = source.checked?.[`${from}\n${text}`];
      if (line === undefined) return `from ${from}`;
      const file = from.replace(/:\d+(-\d+)?$/, "");
      return line ? `found in ${file}, line ${line}` : `from ${from}, but not in these words`;
    }

    function facts(table) {
      const rows = Object.entries(table || {});
      if (!rows.length) return null;
      return make("dl", {}, ...rows.flatMap(([name, value]) => {
        const [text, from] = Array.isArray(value) ? value : [value];
        const known = text !== null && text !== undefined && text !== "";
        return [
          make("dt", { textContent: name }),
          make("dd", { className: known ? "" : "unknown" }, known ? String(text) : "not known",
            known && from ? make("small", { textContent: origin(String(from), String(text)) }) : null),
        ];
      }));
    }

    function iconNote(part) {
      const icon = source.look?.icons?.[part.icon];
      if (!icon?.copy) return null;
      return make("p", { className: "note", textContent: `Icon from ${icon.from}. ${icon.rule}${icon.read ? `, read ${icon.read}` : ""}.` });
    }

    function touching(id) {
      const out = [...links.values()].filter((link) => link.start === id);
      const into = [...links.values()].filter((link) => link.end === id);
      const list = (title, found, side) => found.length ? [
        make("h3", { textContent: title }),
        make("ul", {}, ...found.map((link) => make("li", {},
          press(parts.get(link[side]).name, () => choose(link[side])),
          link.name ? press(link.name, () => choose(link.key), { className: "words" }) : null))),
      ] : [];
      return [...list("Goes to", out, "end"), ...list("Comes from", into, "start")];
    }

    function follow(way) {
      const found = chain(links, chosen, way);
      light(found, new Set([...links.values()].filter((l) => found.has(l.start) && found.has(l.end)).map((l) => l.key)));
    }

    function choose(id, quietly) {
      chosen = id;
      if (id === null) {
        if (!run || index < 0) light(null);
        if (!quietly) mark("");
        return panel();
      }
      halt();
      const link = links.get(id);
      const near = link ? [link] : [...links.values()].filter((l) => l.start === id || l.end === id);
      light(new Set([...(link ? [] : [id]), ...near.flatMap((l) => [l.start, l.end])]), new Set(near.map((l) => l.key)));
      if (!quietly) mark(id);
      panel();
      uncover(link ? link.start : id);
    }

    /** On a phone the facts slide up from below. Closing them also switches everything on again. */
    function close() {
      if (off.size && chosen === null) { off.clear(); refresh(); } else choose(null);
      page.body.classList.remove("open");
    }

    /** On a phone the facts cover the lower half, so the pressed part moves above them. */
    function uncover(id) {
      const at = shapes.get(id)?.getBoundingClientRect();
      if (small.matches && at && view === "map") root.scrollBy?.({ top: at.top - root.innerHeight * 0.2, behavior: calm.matches ? "auto" : "smooth" });
    }

    function mark(id) {
      try { root.history.replaceState(null, "", id ? `#${encodeURIComponent(id)}` : root.location.pathname + root.location.search); }
      catch { /* a page opened from a file or a frame may refuse this */ }
    }

    function panel() {
      const box = $("panel");
      page.body.classList.toggle("open", chosen !== null || off.size > 0);
      box.replaceChildren(press("Close", close, { className: "close" }));
      if (off.size) box.append(outage());
      const part = parts.get(chosen), link = links.get(chosen);
      if (part) {
        const isOff = off.has(part.id);
        box.append(make("section", {}, ...[
          make("h2", { textContent: part.name }),
          part.kind || part.outside ? make("p", { className: "kind", textContent: [part.kind, part.outside && "outside our control"].filter(Boolean).join(", ") }) : null,
          facts(part.facts),
          iconNote(part),
          ...touching(part.id),
          make("div", { className: "row" },
            press("Follow forwards", () => follow("out")), press("Follow back", () => follow("in"))),
          runs.size ? press(isOff ? "Switch it on again" : "What if this stops?", () => toggle(part.id), { className: "main" }) : null,
        ].filter(Boolean)));
      } else if (link) {
        box.append(make("section", {}, ...[
          make("h2", { textContent: `${parts.get(link.start).name} to ${parts.get(link.end).name}` }),
          link.name ? make("p", { className: "kind", textContent: link.name }) : null,
          link.waits === false ? make("p", { textContent: "It sends this and doesn't wait for an answer." }) : null,
          facts(link.facts),
          make("div", { className: "row" }, press(parts.get(link.start).name, () => choose(link.start)),
            press(parts.get(link.end).name, () => choose(link.end))),
        ].filter(Boolean)));
      } else if (!off.size) {
        box.append(make("section", {}, make("h2", { textContent: "Press a box or an arrow" }),
          make("p", { textContent: runs.size
            ? "You see its facts and its neighbours. Then ask: what if this stops?"
            : "You see its facts and its neighbours." })));
      }
    }

    function sentence(one, outcome) {
      if (outcome.result === "works") return "Still works.";
      if (outcome.result === "works differently") return `Works differently: ${[...outcome.skipped.values()].filter(Boolean).join("; ") || "a step is left out"}.`;
      if (outcome.result === "stops") return `Stops at step ${outcome.end + 1}${outcome.say ? `: ${outcome.say}` : ""}.`;
      return `Not known. Nobody said what step ${outcome.end + 1} does without ${parts.get(outcome.missing).name}.`;
    }

    function outage() {
      const names = [...off].map((id) => parts.get(id).name).join(" and ");
      return make("section", { className: "outage" }, make("h2", { textContent: `Without ${names}` }),
        make("ul", {}, ...[...runs.values()].map((one) => {
          const outcome = walk(one, off);
          return make("li", { className: outcome.result.replaceAll(" ", "-") },
            press(one.name, () => { pick(one.id); play(); }), make("span", { textContent: sentence(one, outcome) }));
        })),
        press("Switch everything on", () => { off.clear(); refresh(); }));
    }

    function toggle(id) {
      if (!off.delete(id)) off.add(id);
      refresh();
    }

    function refresh() {
      for (const [id, g] of shapes) {
        g.classList.toggle("off", off.has(id));
        g.querySelector(".badge")?.remove();
        if (off.has(id)) g.append(badge(g.querySelector(".box")));
        name(id, g);
      }
      for (const g of heads) g.classList.toggle("off", off.has(g.dataset.part));
      if (run) pick(run.id);
      panel();
    }

    function badge(box) {
      const at = (name) => Number(box.getAttribute(name));
      const g = page.createElementNS(svg.namespaceURI, "g");
      const add = (tag, attributes, text) => {
        const node = page.createElementNS(svg.namespaceURI, tag);
        for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
        if (text) node.textContent = text;
        g.append(node);
      };
      g.setAttribute("class", "badge");
      add("rect", { x: at("x") + at("width") - 42, y: at("y") - 10, width: 34, height: 20, rx: 10 });
      add("text", { x: at("x") + at("width") - 25, y: at("y") + 4, "text-anchor": "middle", "font-size": 12, "font-weight": 700 }, "off");
      return g;
    }

    function name(id, g) {
      const part = parts.get(id);
      g.setAttribute("aria-label", [part.name, part.kind, off.has(id) && "switched off"].filter(Boolean).join(", "));
    }

    /* ---------- views ---------- */

    const shown = () => sheets.find((sheet) => !sheet.hidden).querySelector("svg");
    const rows = () => [...shown().querySelectorAll("[data-step]")];

    /** The map, or the chosen run in another view. The Play button works in all of them. */
    function see(name) {
      view = name;
      for (const sheet of sheets) {
        sheet.hidden = sheet.dataset.view !== view || Boolean(sheet.dataset.run) && sheet.dataset.run !== run?.id;
      }
      page.querySelectorAll("#views button").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.view === view)));
      $("dot")?.remove();
      trace(false);
    }

    function trace(scroll) {
      for (const row of rows()) {
        const n = Number(row.dataset.step), dead = n > lastStep();
        row.classList.toggle("now", n === index);
        row.classList.toggle("dead", dead);
        row.classList.toggle("skipped", walked.skipped.has(n));
        row.classList.toggle("broken", n === walked.end);
        if (n === index && scroll) row.scrollIntoView?.({ block: "nearest", behavior: calm.matches ? "auto" : "smooth" });
      }
    }

    /* ---------- runs ---------- */

    function pick(id) {
      halt();
      run = runs.get(id);
      svg.classList.toggle("other", id !== runs.keys().next().value);
      walked = walk(run, off);
      clock = 0; index = -1;
      $("runs").value = id;
      $("whole").value = run.seconds || "";
      $("again").checked = Boolean(run.repeat);
      retime();
      strip();
      see(view);
      show(-1);
    }

    function retime() {
      seconds = share(run.steps, run.seconds);
      const used = seconds.reduce((sum, s) => sum + s, 0);
      $("whole").placeholder = used.toFixed(0);
      $("longer").textContent = run.seconds && used > run.seconds + 0.05 ? `Your steps need ${used.toFixed(0)} seconds.` : "";
    }

    const lastStep = () => walked.end ?? run.steps.length - 1;
    const startOf = (i) => seconds.slice(0, i).reduce((sum, s) => sum + s, 0);

    function strip() {
      const slowest = Math.max(...run.steps.map((step) => step.ms || 0));
      $("strip").replaceChildren(...run.steps.map((step, i) => {
        const dead = i > lastStep(), skipped = walked.skipped.has(i);
        const button = press("", () => { halt(); jump(i); }, { disabled: dead, title: step.say });
        button.append(make("b", { textContent: i + 1 }), make("span", { textContent: step.ms ? sayTime(step.ms) : "not known" }));
        button.style.flexGrow = seconds[i];
        button.classList.toggle("slowest", run.steps.length > 1 && slowest > 0 && step.ms === slowest);
        button.classList.toggle("skipped", skipped);
        button.classList.toggle("broken", i === walked.end);
        button.setAttribute("aria-label", `Step ${i + 1}: ${step.say}${skipped ? " Skipped." : ""}`);
        return button;
      }));
    }

    function show(i) {
      const step = run.steps[i];
      index = i;
      $("dot")?.remove();
      trace(playing);
      for (const table of [lines, words, shapes]) for (const g of table.values()) g.classList.remove("now", "been");
      for (const [n, button] of [...$("strip").children].entries()) {
        button.classList.toggle("now", n === i);
        if (n === i) button.setAttribute("aria-current", "step"); else button.removeAttribute("aria-current");
      }
      $("one").disabled = !step;
      $("one").value = step?.seconds || "";
      $("one").placeholder = step ? seconds[i].toFixed(1) : "";
      if (!step) {
        light(null);
        $("say").textContent = run.name;
        $("real").textContent = "Press Run to follow it. The numbers show how long each step really takes.";
        return;
      }
      const seen = new Set(), used = new Set();
      run.steps.slice(0, i + 1).forEach((old, n) => {
        if (walked.skipped.has(n)) return;
        old.needs.forEach((id) => seen.add(id));
        if (old.link) { used.add(old.link); lines.get(old.link)?.classList.add(n === i ? "now" : "been"); }
        if (n === i) old.needs.forEach((id) => shapes.get(id)?.classList.add("now"));
      });
      step.needs.forEach((id) => seen.add(id));
      if (step.link) used.add(step.link);
      light(seen, used);
      follows();
      $("say").textContent = told(step, i);
      $("real").textContent = pace(step, i);
    }

    function told(step, i) {
      if (walked.skipped.has(i)) return `Left out: ${walked.skipped.get(i) || step.say}`;
      if (i !== walked.end) return step.say;
      if (walked.result === "stops") return `It stops here${walked.say ? `: ${walked.say}` : ""}.`;
      return `Not known: what happens here without ${parts.get(walked.missing).name}? Ask its owner.`;
    }

    function pace(step, i) {
      if (i === walked.end) return "";
      const past = run.steps.slice(0, i + 1).filter((_, n) => !walked.skipped.has(n));
      const sum = past.reduce((all, one) => all + (one.ms || 0), 0);
      const open = past.some((one) => one.ms === null);
      const real = sum ? `Real time so far: ${open ? "at least " : ""}${sayTime(sum)}.` : "Real time: not known.";
      if (!step.ms || walked.skipped.has(i)) return real;
      const ratio = (seconds[i] * 1000) / step.ms;
      const speed = ratio >= 1.05 ? `${round(ratio)} times slower` : ratio <= 0.95 ? `${round(1 / ratio)} times faster` : "at real speed";
      return `${real} This step is shown ${speed}.`;
    }

    const round = (n) => (n < 10 ? n.toFixed(1) : Math.round(n).toLocaleString("en"));

    function move(i, part) {
      const step = run.steps[i], here = shown();
      const path = view === "map" ? step.link && lines.get(step.link)?.querySelector(".line")
        : here.querySelector(`[data-step="${i}"] .line`);
      if (calm.matches || !path?.getPointAtLength || i === walked.end || walked.skipped.has(i)) return;
      let dot = $("dot");
      if (!dot) {
        dot = page.createElementNS(svg.namespaceURI, "circle");
        dot.id = "dot";
        dot.setAttribute("r", 7);
        here.append(dot);
      }
      const way = Math.min(1, part * 1.25), long = path.getTotalLength();
      const point = path.getPointAtLength(long * (step.back && view === "map" ? 1 - way : way));
      dot.setAttribute("cx", point.x);
      dot.setAttribute("cy", point.y);
    }

    function jump(i) {
      if (i < 0 || i > lastStep()) return;
      chosen = null;
      clock = startOf(i);
      show(i);
      panel();
    }

    function play() {
      if (!run) return;
      if (index < 0 || clock >= startOf(lastStep() + 1) - 0.01) { clock = 0; chosen = null; panel(); show(0); }
      playing = true;
      last = 0;
      $("play").textContent = "Pause";
      root.requestAnimationFrame(tick);
    }

    function halt() {
      playing = false;
      if ($("play")) $("play").textContent = "Run";
    }

    function tick(now) {
      if (!playing) return;
      if (last) clock += Math.min(0.25, (now - last) / 1000);
      last = now;
      if (clock >= startOf(lastStep() + 1)) {
        if (!$("again").checked) return halt();
        clock = 0;
      }
      let i = 0;
      while (i < lastStep() && clock >= startOf(i + 1)) i += 1;
      if (i !== index) show(i);
      move(i, (clock - startOf(i)) / seconds[i]);
      root.requestAnimationFrame(tick);
    }

    /* ---------- page ---------- */

    function step(way) {
      if (!run) return;
      halt();
      if (index + way < 0) { clock = 0; show(-1); } else jump(index + way);
    }

    function nearest(id, dx, dy) {
      const box = (key) => {
        const rect = shapes.get(key).querySelector(".box"), at = (name) => Number(rect.getAttribute(name));
        return [at("x") + at("width") / 2, at("y") + at("height") / 2];
      };
      const [x, y] = box(id);
      let best = null, least = Infinity;
      for (const key of shapes.keys()) {
        const [a, b] = box(key), ahead = (a - x) * dx + (b - y) * dy, aside = Math.abs((a - x) * dy) + Math.abs((b - y) * dx);
        if (key !== id && ahead > 0 && ahead + 2 * aside < least) { best = key; least = ahead + 2 * aside; }
      }
      return best;
    }

    function save(kind) {
      const file = (page.title || "drawing").replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "").toLowerCase();
      const give = (blob, ending, about = "") => {
        const link = make("a", { href: URL.createObjectURL(blob), download: `${file}${about}.${ending}` });
        link.click();
        root.setTimeout(() => URL.revokeObjectURL(link.href), 5000);
      };
      if (kind === "drawio" || kind === "mmd") return give(new Blob([JSON.parse($(`as-${kind}`).textContent)]), kind);
      if (kind === "json") return give(new Blob([JSON.stringify(source, null, 2)]), kind);
      const about = view === "map" ? "" : `-${run.id}-${view}`;
      const picture = new Blob([still()], { type: "image/svg+xml" });
      if (kind === "svg") return give(picture, kind, about);
      const image = new Image(), url = URL.createObjectURL(picture);
      const draw = () => {
        const paper = make("canvas", { width: image.width * 2, height: image.height * 2 });
        paper.getContext("2d").drawImage(image, 0, 0, paper.width, paper.height);
        paper.toBlob((blob) => give(blob, "png", about));
        URL.revokeObjectURL(url);
      };
      // Safari says "loaded" before the icons inside the picture are there.
      image.onload = () => (shown().querySelector("image") ? root.setTimeout(draw, 300) : draw());
      image.src = url;
    }

    function still() {
      const copy = shown().cloneNode(true), style = root.getComputedStyle(page.documentElement);
      copy.removeAttribute("class");
      const [, , wide, high] = copy.dataset.full.split(" ");
      copy.setAttribute("viewBox", copy.dataset.full);
      copy.setAttribute("width", wide);
      copy.setAttribute("height", high);
      copy.querySelector(".title").removeAttribute("display");
      copy.querySelectorAll(".badge, #dot").forEach((node) => node.remove());
      copy.querySelectorAll("*").forEach((node) => ["tabindex", "role", "aria-label"].forEach((a) => node.removeAttribute(a)));
      const text = new XMLSerializer().serializeToString(copy);
      return text.replace(/var\((--[\w-]+)\)/g, (_, key) => style.getPropertyValue(key).trim());
    }

    for (const [id, g] of shapes) {
      g.setAttribute("tabindex", "0");
      g.setAttribute("role", "button");
      name(id, g);
      g.addEventListener("click", (event) => { event.stopPropagation(); choose(chosen === id ? null : id); });
      g.addEventListener("keydown", (event) => {
        const way = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] }[event.key];
        if (event.key === "Enter" || event.key === " ") choose(chosen === id ? null : id);
        else if (way) { const next = nearest(id, ...way); if (next) shapes.get(next).focus(); }
        else return;
        event.preventDefault();
        event.stopPropagation();
      });
    }
    for (const table of [lines, words]) {
      for (const [key, g] of table) g.addEventListener("click", (event) => { event.stopPropagation(); choose(chosen === key ? null : key); });
    }
    svg.addEventListener("click", () => choose(null));
    for (const g of heads) g.addEventListener("click", () => choose(chosen === g.dataset.part ? null : g.dataset.part));
    for (const row of sheets.slice(1).flatMap((sheet) => [...sheet.querySelectorAll("[data-step]")])) {
      row.addEventListener("click", () => { halt(); jump(Number(row.dataset.step)); });
    }
    page.querySelectorAll("#views button").forEach((button) => button.addEventListener("click", () => see(button.dataset.view)));
    page.addEventListener("keydown", (event) => {
      if (event.key === "Escape") choose(null);
      if (event.target.closest?.("input, select, button, summary")) return;
      if (event.key === "/") { event.preventDefault(); $("find").focus(); }
      if (event.key === " " && run) { event.preventDefault(); playing ? halt() : play(); }
    });
    $("names").append(...[...parts.values()].map((part) => make("option", { value: part.name })));
    $("find").addEventListener("input", () => {
      const text = $("find").value.trim().toLowerCase();
      const found = text && [...parts.values()].find((part) => part.name.toLowerCase() === text)
        || text.length > 2 && [...parts.values()].filter((part) => `${part.name} ${part.kind || ""}`.toLowerCase().includes(text));
      if (Array.isArray(found) ? found.length === 1 : found) {
        const id = (Array.isArray(found) ? found[0] : found).id;
        see("map");
        choose(id);
        shapes.get(id).scrollIntoView?.({ block: "center", inline: "center" });
      }
    });
    $("size").addEventListener("click", () => {
      const big = page.body.classList.toggle("big");
      $("size").textContent = big ? "Fit" : "Bigger";
      $("size").setAttribute("aria-pressed", String(big));
    });
    $("light").addEventListener("click", () => {
      const night = page.documentElement.dataset.time !== "night";
      page.documentElement.dataset.time = night ? "night" : "day";
      $("light").textContent = night ? "Day" : "Night";
    });
    page.querySelectorAll("[data-save]").forEach((button) => button.addEventListener("click", () => {
      save(button.dataset.save);
      button.closest("details").open = false;
    }));

    if (runs.size) {
      $("run").hidden = false;
      $("runs").append(...[...runs.values()].map((one) => make("option", { value: one.id, textContent: one.name })));
      $("runs").addEventListener("change", () => pick($("runs").value));
      $("play").addEventListener("click", () => (playing ? halt() : play()));
      $("back").addEventListener("click", () => step(-1));
      $("next").addEventListener("click", () => step(1));
      const time = (input, set) => input.addEventListener("change", () => {
        const value = Number(input.value);
        set(input.value !== "" && value > 0 ? Math.min(value, 3600) : undefined);
        const here = index;
        retime(); strip();
        clock = here < 0 ? 0 : startOf(here);
        show(here);
      });
      time($("whole"), (value) => { run.seconds = value; });
      time($("one"), (value) => { if (index >= 0) run.steps[index].seconds = value; });
      pick(([...runs.values()].find((one) => one.start === "auto") || runs.values().next().value).id);
    }
    let asked = "";
    try { asked = decodeURIComponent(root.location.hash.slice(1)); } catch { /* a broken link opens the whole drawing */ }
    if (parts.has(asked) || links.has(asked)) choose(asked, true);
    else {
      panel();
      if (run?.start === "auto" && !calm.matches) play();
    }
  }

  const api = { timeOf, sayTime, open, walk, share, chain };
  if (typeof module === "object" && module.exports) module.exports = api;
  else start(root.document);
})(typeof window === "object" ? window : globalThis);
