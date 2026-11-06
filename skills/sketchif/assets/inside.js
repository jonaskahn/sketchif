/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Drawings inside drawings, on the page: the sign on a box, the flight into it and out again, the
 * question during a run, and the way back. What a stop inside means is in `nest.js`. */
const Inside = (() => {
  "use strict";
  const { under } = Nest;
  const make = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children.filter(Boolean)); return node; };
  const press = (text, icon, action, props = {}) => Buttons.set(make("button", { type: "button", onclick: action, ...props }), text, icon);
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const soon = () => new Promise((done) => { requestAnimationFrame(() => requestAnimationFrame(done)); });
  const later = (ms) => new Promise((done) => { setTimeout(done, ms); });

  /** The rules of the flight, without any page. `box` is where the small drawing stands in the big
   *  one, and `home` is all of the small one. Both views then show the same thing at every moment. */
  function lens(box, home) {
    const r = Math.min(box.w / home.w, box.h / home.h), a = { x: box.x + box.w / 2, y: box.y + box.h / 2 }, b = { x: home.x + home.w / 2, y: home.y + home.h / 2 };
    return {
      outer: (view) => ({ x: a.x + (view.x - b.x) * r, y: a.y + (view.y - b.y) * r, k: view.k / r }),
      inner: (view) => ({ x: b.x + (view.x - a.x) / r, y: b.y + (view.y - a.y) / r, k: view.k * r }),
    };
  }

  /** The sign: a small drawing in a drawing. It stands on the corner under the mark for a stop. */
  const sign = () => [
    Wear.make("rect", { x: -11, y: -11, width: 22, height: 22, rx: 5, fill: "var(--ink)", stroke: "var(--page)", "stroke-width": 3, "paint-order": "stroke" }),
    Wear.make("rect", { x: -6.5, y: -6.5, width: 13, height: 13, rx: 2, fill: "none", stroke: "var(--page)", "stroke-width": 1.6 }),
    Wear.make("rect", { x: -2.6, y: -2.6, width: 5.2, height: 5.2, rx: 1, fill: "var(--page)" }),
  ];

  /** Things that the page needs before the first drawing opens. */
  function prepare(app) {
    app.off = new Set();
    app.sign = sign;
    app.extra = (name) => { const { id } = app.places.get(app.at); return (id === null ? app.$(name) : app.levels.get(id).box.querySelector(`[data-as="${name}"]`)).textContent; };
    // The look draws the boxes again, and the signs come after it.
    app.dressed = (svg, id) => {
      const parts = Nest.open(app.data).values(), place = [...parts].find((one) => one.id === id), view = svg.parentNode.dataset.view;
      const put = (g, x, y, part) => { const node = Wear.make("g", { class: "extra holds", "data-into": part, transform: `translate(${x} ${y})` }); node.append(...sign()); g.append(node); };
      if (view === "map") {
        for (const g of svg.querySelectorAll(".part")) if (place.parts.get(g.dataset.part).inside) { const b = Wear.frame(g.querySelector(".box")); put(g, b.x + b.w - 5, b.y + b.h - 4, g.dataset.part); }
        return;
      }
      const run = place.runs.get(svg.parentNode.dataset.run);
      for (const row of svg.querySelectorAll(".row[data-step]")) {
        const step = run.steps[row.dataset.step];
        if (!step.small) continue;
        const b = Wear.frame(row.querySelector(".press"));
        if (view === "lanes") { put(row, b.x + b.w - 6, b.y + b.h - 6, step.part); continue; }
        const head = Wear.frame(svg.querySelector(`.part[data-part="${step.part}"] .box`));   // beside the number, under its part
        put(row, head.x + head.w / 2 + 30, b.y + b.h / 2, step.part);
      }
    };
  }

  function start(app) {
    const { $, say, hooks, camera } = app, main = $("stage").parentNode, trail = $("trail"), box = $("into");
    const saved = new Map(), trips = [];
    let flying = false, asked = false, asking = null;
    // What a run does at a box: one choice for all of them, and a box can have a setting of its own,
    // which comes first. Manual asks once for each box and keeps the answer as its setting.
    const given = app.data.inside ?? "ask", { "*": all0 = "manual", ...own0 } = typeof given === "object" ? given : { "*": given }, answers = new Map(Object.entries(own0));
    let dive = all0;
    const decide = (path) => answers.get(path) || { always: "go", pass: "pass" }[dive] || null;
    const here = () => app.places.get(app.at), local = (id) => under(app.at, id), present = () => document.body.classList.contains("present");
    const sizes = (place, run) => { const steps = place.runs.get(run) || place.runs.values().next().value, ends = steps && Runs.clock(steps), n = { p: place.parts.size, s: steps?.steps.length || 0 };
      return ends?.at(-1)?.sure && ends.total ? say("how_big", { ...n, t: Runs.sayTime(ends.total) }) : say("how_big_open", n); };
    /** Two boxes can have the same name. Then the group tells them apart. */
    const nameOf = ({ up, part: id }) => { const { parts, source } = app.places.get(up), part = parts.get(id), twins = [...parts.values()].filter((one) => one.name === part.name).length > 1;
      return twins ? `${part.name} (${source.groups?.[source.parts[id].in] || part.kind})` : part.name; };

    /* ---------- what is off, in every drawing ---------- */
    Object.assign(hooks, {
      open: () => { const { parts, links, runs } = here(); return { parts, links, runs }; },
      off: () => [...app.off].filter((path) => path.startsWith(app.at ? `${app.at}/` : "") && !path.slice(app.at ? app.at.length + 1 : 0).includes("/")).map((path) => path.split("/").at(-1)),
      offs: () => [...app.off].map((path) => { const up = path.split("/").slice(0, -1).join("/"), place = app.places.get(up), { name } = place.parts.get(path.split("/").at(-1)); return up === app.at || !up ? name : say("part_in", { x: name, y: nameOf(place) }); }),
      switched(id, off) { if (off) app.off.add(local(id)); else app.off.delete(local(id)); crumbs(); },
      allOn() { app.off.clear(); crumbs(); },
      within: (id) => [...app.off].filter((path) => path.startsWith(`${local(id)}/`)).length,
      walk(run) {
        if (Nest.asleep(app.places, app.at, app.off)) return { result: "stops", skipped: new Map(), end: 0, say: null, lost: run.splits.map(() => new Set()), late: new Set() };
        return Nest.walk(app.places, app.at, run, app.off);
      },
      sleeps() {
        const off = Nest.asleep(app.places, app.at, app.off);
        return off && make("p", { className: "sleeps", textContent: say("sleeps", { x: off.name }) });
      },
      around: () => Nest.trail(app.places, app.at).slice(0, -1).reverse().map((place) => ({
        name: place.name, parts: place.parts, open: () => app.visit(place.path),
        runs: [...place.runs.values()].map((run) => [run, Nest.walk(app.places, place.path, run, app.off)]),
      })),
      address: (id) => (id ? local(id) : app.at && `${app.at}/`),
      asked(path) {
        // A saved link can lead into an inner drawing. That one opens after this one. Later the page
        // moves by itself, so only the first look at the address counts.
        const parts = path.split("/"), up = parts.slice(0, -1).join("/"), id = parts.at(-1), first = !asked;
        asked = true;
        if (first && up && app.places.has(up)) later(0).then(() => app.visit(up)).then(() => { if (id) app.drawing.choose(id, true); });
        return first && !up ? id : "";
      },
      escape(chosen) { if (asking) { pass(); return true; } if (chosen === null && app.at && !present()) { app.leave(); return true; } return false; },
      holds(id) {
        const place = app.places.get(local(id));
        return place && make("div", { className: "holds-it" }, make("p", { textContent: `${say("holds")[0].toUpperCase()}${say("holds").slice(1)}: ${sizes(place)}.` }), press(say("go_in"), "enter", () => app.enter(place.path)), ...own(place.path));
      },
    });
    app.retimed = (id, runs) => { if (id === null) app.data.runs = runs; else app.data.inner[id].runs = runs; app.places = Nest.open(app.data); };

    /* ---------- where you are ---------- */
    function crumbs() {
      const way = Nest.trail(app.places, app.at);
      trail.hidden = way.length < 2;
      trail.replaceChildren(make("ol", {}, ...way.map((place, n) => {
        const last = n === way.length - 1, off = place.path && app.off.has(place.path), words = `${place.path ? nameOf(place) : place.name}${off ? `, ${say("off")}` : ""}`;
        return make("li", {}, last ? make("span", { textContent: words, ariaCurrent: "location" }) : press(words, place.path ? "inside" : "map", () => { stopTrips(); app.visit(place.path); }, { ariaLabel: say("up_to", { x: place.name }) }));
      })));
      const ask = document.querySelector("#head p");
      if (ask) ask.textContent = here().source.question || "";
    }

    /** The arrows of the drawing around come in here and go out there. */
    function doors(svg) {
      svg.querySelectorAll(".doors").forEach((node) => node.remove());
      const place = here();
      if (!place.path) return;
      const up = app.places.get(place.up), run = place.runs.values().next().value, first = run?.steps[0].needs[0], last = run?.steps.at(-1).needs.at(-1), found = new Map();
      for (const link of up.links.values()) {
        const into = link.end === place.part;
        if (!into && link.start !== place.part) continue;
        const door = (into ? link.enters : link.leaves) || (into ? first : last), other = up.parts.get(into ? link.start : link.end).name;
        if (place.parts.has(door)) found.set(`${door} ${other}`, { door, other, in: found.get(`${door} ${other}`)?.in || into || Boolean(link.answer), out: found.get(`${door} ${other}`)?.out || !into || Boolean(link.answer) });
      }
      const layer = Wear.make("g", { class: "doors" }), busy = [...svg.querySelectorAll(".part .box, .label rect, .fate, .holds, .group > text")].map((node) => node.matches(".fate, .holds") ? around(node) : node.localName === "text" ? { x: Number(node.getAttribute("x")) - 28, y: Number(node.getAttribute("y")) - 21, w: node.textContent.length * 11 + 60, h: 30 } : Wear.frame(node));
      const lines = [...svg.querySelectorAll(".link")].flatMap((g) => { const at = g.dataset.way.split(" ").map((one) => one.split(",").map(Number)); return at.slice(1).map((b, n) => ({ x: Math.min(at[n][0], b[0]) - 3, y: Math.min(at[n][1], b[1]) - 3, w: Math.abs(b[0] - at[n][0]) + 6, h: Math.abs(b[1] - at[n][1]) + 6 })); });
      const zones = [...svg.querySelectorAll(".group > rect:first-child")].map(Wear.frame);
      const hit = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
      for (const one of found.values()) {
        const b = Wear.frame(svg.querySelector(`.part[data-part="${one.door}"] .box`)), words = say(one.in && one.out ? "door_both" : one.in ? "door_in" : "door_out", { x: one.other }), w = 26 + words.length * 6.4, h = 22;
        const spots = [[b.x, b.y + b.h + 7], [b.x + b.w - w, b.y + b.h + 7], [b.x, b.y - h - 7], [b.x + b.w - w, b.y - h - 11], [b.x - w - 8, b.y + b.h / 2 - 11], [b.x + b.w + 8, b.y + b.h / 2 - 11], [b.x, b.y + b.h + 33], [b.x - w - 8, b.y + b.h - 24]]
          .map(([x, y], n) => ({ x, y, w, h, cost: n + busy.reduce((sum, r) => sum + hit({ x, y, w, h }, r), 0) + lines.reduce((sum, r) => sum + hit({ x, y, w, h }, r), 0)
            // Half in a group and half out of it looks wrong.
            + zones.filter((r) => { const both = hit({ x, y, w, h }, r); return both > 0 && both < w * h - 1; }).length * 300 }));
        const at = spots.reduce((best, spot) => (spot.cost < best.cost ? spot : best));
        busy.push(at);
        const g = Wear.make("g", { class: "door", transform: `translate(${at.x} ${at.y})` });
        g.append(Wear.make("rect", { x: 0, y: 0, width: w, height: h, rx: 11, fill: "var(--page)", stroke: "var(--line)", "stroke-width": 1.25, "stroke-dasharray": "4 3", "data-at": JSON.stringify(at) }),
          Wear.make("path", { d: one.in && one.out ? "M7 11h10M10 7.5L6.500 11l3.500 3.500M14 7.5l3.500 3.500-3.500 3.500" : "M7 11h10M13 7l4 4-4 4", fill: "none", stroke: "var(--ink)", "stroke-width": 1.5, "stroke-linecap": "round", "stroke-linejoin": "round" }),
          Wear.make("text", { x: 22, y: 15.2, "font-size": 11.5, "font-weight": 600, fill: "var(--ink)" }, words));
        layer.append(g);
      }
      svg.querySelector(".parts").before(layer);
    }
    const around = (g) => { const [, x, y] = /translate\(([-\d.]+)[ ,]([-\d.]+)\)/.exec(g.getAttribute("transform") || "") || [], c = g.querySelector("circle"); return x !== undefined ? { x: x - 13, y: y - 13, w: 26, h: 26 } : { x: Number(c?.getAttribute("cx")) - 13, y: Number(c?.getAttribute("cy")) - 13, w: 26, h: 26 }; };

    /* ---------- in and out ---------- */
    const keep = () => { const all = app.whole(); saved.set(app.at, { ...app.drawing.about(), off: [], view: app.drawing.about().view, camera: camera.now, all }); };
    /** Where the box of a part is in the view that people see: its box on the map, or its step. */
    function spotOf(part) {
      const view = app.view.parentNode.dataset.view, row = view !== "map" && [...app.view.querySelectorAll(".holds")].find((node) => node.dataset.into === part)?.closest(".row");
      return row ? Wear.frame(row.querySelector(".press")) : app.boxOf(part);
    }
    async function fly(ghost, over, from, to, pair, part) {
      const stage = $("stage"), live = app.view;
      if (calm.matches || document.hidden) return;
      stage.classList.add("flying");
      const lid = (over ? live : ghost).querySelector(`.part[data-part="${part}"]`);
      lid?.classList.add("opens");
      const way = Camera.fly(from, to, camera.room.w, 950), start = performance.now(), long = Math.max(620, way.long), mix = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
      const set = (svg, now) => { const p = camera.part(now); svg.setAttribute("viewBox", `${p.x} ${p.y} ${p.w} ${p.h}`); svg.style.setProperty("--k", now.k); };
      await new Promise((done) => {
        const tick = (time) => {
          const t = Math.min(1, Math.max(0, (time - start) / long)), now = way.where(t * (way.long || 1)), [big, small] = over ? [live, ghost] : [ghost, live];
          const depth = over ? 1 - t : t;   // how far inside we are
          set(big, now); set(small, pair.inner(now));
          lid?.style.setProperty("--lid", 1 - mix(depth, 0.12, 0.36));
          big.parentNode.style.opacity = 1 - mix(depth, 0.5, 0.92); small.parentNode.style.opacity = mix(depth, 0.3, 0.75);
          if (t < 1) requestAnimationFrame(tick); else done();
        };
        requestAnimationFrame(tick);
      });
      stage.classList.remove("flying"); lid?.classList.remove("opens");
      live.parentNode.style.opacity = "";
    }
    /** The trail comes or goes, so the free middle of the stage moves. This is the same view in the new one. */
    const still = (view, before) => { const now = camera.part(view); return { ...view, x: view.x + before.x - now.x, y: view.y + before.y - now.y }; };
    const drop = (ghost) => { ghost.parentNode.style.opacity = ""; ghost.parentNode.classList.remove("ghost"); };

    /** Go into the drawing of this place. `run` is the run that the big one wants to see there. */
    app.enter = async (path, { run = null } = {}) => {
      if (flying || !app.places.has(path)) return;
      flying = true; close();
      const place = app.places.get(path), box = spotOf(place.part), from = camera.now, seen = camera.part(from), ghost = app.view, { view } = app.drawing.about();
      keep(); ghost.querySelector("#dots")?.remove();
      await move(path, ghost, { ...(run ? {} : saved.get(path)), view, off: [], ...(run ? { run, index: -1 } : {}) });
      const pair = lens(box, camera.home), goal = camera.now;
      await fly(ghost, false, still(from, seen), pair.outer(goal), pair, place.part);
      settle(ghost, place, () => camera.go(goal, true));
    };
    /** Come out to the drawing around this one, to the same place and the same step as before. */
    app.leave = async () => {
      if (flying || !app.at) return;
      flying = true; close();
      const place = here(), ghost = app.view, from = camera.now, seen = camera.part(from), home = camera.home, old = { ...saved.get(place.up), off: [] }, { view } = app.drawing.about();
      if (old.view !== view) { old.view = view; old.camera = null; }   // the view stays, and an old place in another view says nothing
      keep(); ghost.querySelector("#dots")?.remove();
      await move(place.up, ghost, old);
      const goal = old.camera && !old.all ? old.camera : camera.now, pair = lens(spotOf(place.part), home);
      await fly(ghost, true, pair.outer(still(from, seen)), goal, pair, place.part);
      settle(ghost, place, () => { if (old.camera && !old.all) camera.go(goal, true); else camera.fit(true); });
    };
    async function move(path, ghost, old) {
      const sheet = ghost.parentNode;
      // The bar below keeps its height, or else the paper jumps when a small drawing needs fewer buttons.
      $("run").style.minHeight = `${$("run").offsetHeight}px`;
      app.drawing.end();
      sheet.classList.add("ghost");
      app.level(path, sheet);
      app.open(app.source, { index: -1, chosen: null, ...old });
      app.drawing.mark(); crumbs(); choice(); doors(app.levels.get(here().id).svgs[0]);
      hooks.seen(app.view, app.drawing.about().view);
      app.view.parentNode.style.opacity = calm.matches ? "" : 0;
      await soon();
    }
    function settle(ghost, place, view) {
      const live = app.view, sheet = ghost.parentNode, { id } = place.path === app.at ? app.places.get(place.up) : place;
      drop(ghost); live.parentNode.style.opacity = "";
      if (sheet.parentNode === $("stage") && !app.levels.get(here().id).divs.includes(sheet)) (id === null ? $("levels") : app.levels.get(id).box).append(sheet);
      else if (sheet !== live.parentNode) sheet.hidden = true;
      view(); flying = false;
    }
    /** Go to any place, over the drawing that holds both. */
    app.visit = async (path) => {
      if (flying || !app.places.has(path)) return;
      while (app.at !== path && !path.startsWith(app.at ? `${app.at}/` : "")) await app.leave();
      while (app.at !== path) await app.enter(path.split("/").slice(0, app.at ? app.at.split("/").length + 1 : 1).join("/"));
    };

    /* ---------- during a run ---------- */
    /** The setting of one box: its own one, or the choice for all of them. */
    function own(path) {
      const ways = [["", "follow_all", "globe"], ["go", "run_in", "enter"], ["pass", "pass_by", "pass"]];
      const all = ways.map(([value, word, icon]) => press(say(word), icon, () => { if (value) answers.set(path, value); else answers.delete(path); mark(); choice(); }));
      const mark = () => all.forEach((button, n) => button.setAttribute("aria-pressed", String((answers.get(path) || "") === ways[n][0]))), row = make("div", { className: "choose" }, ...all);
      row.setAttribute("role", "group"); row.setAttribute("aria-label", say("in_a_run")); mark();
      return [make("p", { className: "asks", textContent: say("in_a_run") }), row, make("p", { className: "global", textContent: say("global_now", { x: say(`g_${dive}`) }) })];
    }

    const stopTrips = () => { trips.length = 0; close(); };
    app.byHand = stopTrips;
    /** The run of this drawing comes to parts that hold one. True: it waits here. */
    hooks.arrive = (m, steps) => {
      const list = steps.map((step) => ({ path: local(step.part), run: step.small, step }));
      const known = list.filter((each) => decide(each.path) === "go"), open = present() ? [] : list.filter((each) => !decide(each.path));
      if (open.length) ask(m, open, list);
      else if (known.length) later(500).then(() => go(m, known));
      return open.length + known.length > 0;
    };
    function go(m, list) { trips.push({ at: app.at, m, left: [...list] }); next(); }
    async function next() {
      const trip = trips.at(-1), one = trip?.left.shift();
      if (!trip || trip.at !== app.at) return;
      if (one) { await app.enter(one.path, { run: one.run }); if (trips.includes(trip)) app.drawing.play(); return; }
      trips.pop();
      app.drawing.goOn(trip.m, true);
    }
    /** A run is over. When a bigger one waits for it, we come out and it goes on. */
    app.ended = () => {
      const trip = trips.at(-1);
      if (!trip || trip.at === app.at) return false;
      app.running = false;
      later(app.drawing.walked.end === null ? 700 : 2400).then(async () => { if (trips.at(-1) !== trip) return; await app.leave(); next(); });
      return true;
    };

    /** The question. It stands beside the box, and the run waits as long as people want. */
    function ask(m, list, all) {
      const one = list.length === 1, chosen = new Set(list), places = list.map((each) => app.places.get(each.path)), kinds = [...new Set(places.map((place) => place.id))];
      const ticks = one ? null : make("fieldset", {}, make("legend", { textContent: say("which") }), ...list.map((each, n) => {
        const input = make("input", { type: "checkbox", checked: true, onchange: () => { if (input.checked) chosen.add(each); else chosen.delete(each); yes.disabled = !chosen.size; } });
        return make("label", { className: "tick" }, input, ` ${nameOf(places[n])}`);
      }));
      // Manual keeps the answer for each box. A tick in the question is the short way to it.
      const again = make("input", { type: "checkbox" }), tell = (some) => {
        const way = all.filter((each) => (list.includes(each) ? some.includes(each) : decide(each.path) === "go"));
        if (dive === "manual" || again.checked) for (const each of list) answers.set(each.path, some.includes(each) ? "go" : "pass");
        choice(); close();
        if (way.length) go(m, way); else app.drawing.goOn(m, false);
      };
      const yes = press(say("go_in"), "enter", () => tell(list.filter((each) => chosen.has(each))), { className: "main" });
      const no = press(say(one ? "pass_by" : "pass_all"), "pass", () => tell([]));
      asking = { m, all, pass: () => tell([]) };
      box.replaceChildren(make("h2", { id: "into-t", textContent: one ? say("holds_one", { x: nameOf(places[0]) }) : say("holds_many", { n: list.length }) }),
        ...kinds.map((id) => look(id)), make("p", { textContent: [...new Set(places.map((place, n) => sizes(place, list[n].run)))].join("; ") }), ...(ticks ? [ticks] : []),
        make("div", { className: "row" }, yes, no), dive === "manual" ? make("p", { className: "small", textContent: say("remembers") }) : make("label", { className: "tick" }, again, ` ${say("remember")}`));
      const put = () => { if (!asking) return; box.hidden = false; beside(list.map((each) => app.boxOf(each.path.split("/").at(-1)))); yes.focus({ preventScroll: true }); };
      const wait = () => { if (camera.moving) requestAnimationFrame(wait); else put(); };
      later(60).then(wait);
    }
    const pass = () => asking.pass();
    function close() { asking = null; box.hidden = true; box.replaceChildren(); }

    /** A small picture of the drawing that waits inside. */
    function look(id) {
      app.wearLevel(id);
      const svg = app.levels.get(id).svgs[0], copy = svg.cloneNode(true), all = [...svg.querySelectorAll(".part .box, .group rect:first-child")].map(Wear.frame);
      const x = Math.min(...all.map((b) => b.x)) - 14, y = Math.min(...all.map((b) => b.y)) - 14, w = Math.max(...all.map((b) => b.x + b.w)) + 14 - x, h = Math.max(...all.map((b) => b.y + b.h)) + 14 - y;
      copy.querySelectorAll(".title, .legend, .credit, .doors, .badge, .page, .paper, title, desc").forEach((node) => node.remove());
      copy.querySelectorAll("[id], [tabindex], [role]").forEach((node) => ["id", "tabindex", "role", "aria-label"].forEach((name) => node.removeAttribute(name)));
      copy.setAttribute("class", "mid"); copy.setAttribute("viewBox", `${x} ${y} ${w} ${h}`); copy.setAttribute("aria-hidden", "true");
      ["width", "height", "role", "aria-labelledby"].forEach((name) => copy.removeAttribute(name));
      return make("div", { className: "look" }, copy);
    }

    /** Beside these boxes, where there is most room. A phone shows it at the bottom instead. */
    function beside(boxes) {
      box.style.left = box.style.top = "";
      if (app.narrow.matches) return;
      const home = main.getBoundingClientRect(), to = app.view.getScreenCTM(), point = (x, y) => ({ x: x * to.a + to.e - home.left, y: y * to.d + to.f - home.top });
      const all = boxes.map((b) => ({ ...point(b.x, b.y), ...((end) => ({ r: end.x, b: end.y }))(point(b.x + b.w, b.y + b.h)) })), l = Math.min(...all.map((b) => b.x)), t = Math.min(...all.map((b) => b.y)), r = Math.max(...all.map((b) => b.r)), b = Math.max(...all.map((one) => one.b));
      const w = box.offsetWidth, h = box.offsetHeight, quiet = app.view.classList.contains("quiet"), lit = quiet ? ".lit" : "";
      const onPage = (node) => { const f = Wear.frame(node), one = point(f.x, f.y), two = point(f.x + f.w, f.y + f.h); return { x: one.x, y: one.y, r: two.x, b: two.y }; };
      const over = (x, y, one, air = 0) => Math.max(0, Math.min(x + w, one.r + air) - Math.max(x, one.x - air)) * Math.max(0, Math.min(y + h, one.b + air) - Math.max(y, one.y - air));
      const bright = [...app.view.querySelectorAll(`.part${lit} .box, .label${lit} rect`)].map(onPage), frameOf = (id) => { const f = $(id).getBoundingClientRect(); return { x: f.left - home.left, y: f.top - home.top, r: f.right - home.left, b: f.bottom - home.top }; };
      bright.push(...["trail", "zoom", "signs"].filter((id) => !$(id).hidden).map(frameOf));
      const faint = quiet ? [...app.view.querySelectorAll(".part:not(.lit) .box")].map(onPage) : [];
      // Try the whole stage. A bright box that it hides costs most, then the way back to the box that asks.
      let best = null;
      for (let x = 12; x <= home.width - w - 12; x += 16) for (let y = 12; y <= home.height - h - 12; y += 16) {
        if (all.some((one) => over(x, y, one, 14) > 0)) continue;
        const far = Math.min(...all.map((one) => Math.hypot(Math.max(0, one.x - x - w, x - one.r), Math.max(0, one.y - y - h, y - one.b)))), middle = Math.abs(y + h / 2 - (t + b) / 2) + Math.abs(x + w / 2 - (l + r) / 2);
        const cost = bright.reduce((sum, one) => sum + over(x, y, one), 0) + faint.reduce((sum, one) => sum + over(x, y, one), 0) / 8 + far * 22 + middle * 2;
        if (!best || cost < best.cost) best = { x, y, cost };
      }
      const { x, y } = best || { x: home.width - w - 12, y: 12 };
      box.style.left = `${x}px`; box.style.top = `${y}px`;
    }

    /* ---------- the choice before a run ---------- */
    const control = Controls.select($("dive"), say("dive"), "inside");
    function choice() {
      const reset = $("dive").querySelector('[value="reset"]');
      reset.hidden = !answers.size; reset.dataset.more = say("dive_reset", { n: answers.size });
      for (const one of $("dive").options) if (one !== reset) one.dataset.short = say(answers.size && dive !== "manual" ? "dive_own" : "dive_all", { x: say(`w_${one.value}`), n: answers.size });
      $("dive").value = dive; control.sync();
      $("dive").nextElementSibling.hidden = ![...here().parts.values()].some((part) => part.inside);
    }
    $("dive").addEventListener("change", () => {
      if ($("dive").value === "reset") answers.clear(); else dive = $("dive").value;
      choice(); app.drawing.panel();
      if (!asking) return;
      // The question is open, so the new choice counts for it at once.
      const { m, all } = asking;
      close();
      if (!hooks.arrive(m, all.map((each) => each.step))) app.drawing.goOn(m, false);
    });
    /** Another drawing at once, without a flight. Only the film does this, and nobody sees it. */
    app.show = (path, old) => {
      app.level(path, null);
      app.open(app.source, old);
      doors(app.levels.get(here().id).svgs[0]);
      hooks.seen(app.view, app.drawing.about().view);
    };
    app.spotOf = spotOf; app.nameOf = nameOf;
    /** The boxes that a film goes into in one moment of the open run. */
    app.insides = (m) => app.arrivals().filter((one) => one.answer === "go" && under(app.at, one.part) === one.path && app.drawing.momentOf(one.i) === m);
    /** What a saved file and a video take over from here. */
    app.dives = () => (dive !== "manual" && !answers.size ? dive : { ...(dive === "manual" ? {} : { "*": dive }), ...Object.fromEntries(answers) });
    /** The boxes that this run comes to, with the answer for each. */
    app.arrivals = (path = app.at, id = app.drawing.run?.id) => {
      const place = app.places.get(path), run = place.runs.get(id), walked = Nest.walk(app.places, path, run, app.off), all = [];
      run.steps.forEach((step, i) => {
        if (!step.small || (walked.skipped.has(i) && !walked.inside.has(i)) || walked.late.has(i) || (walked.end !== null && i > walked.end)) return;
        const at = under(path, step.part), answer = decide(at);
        if (app.off.has(at)) return;
        all.push({ path: at, part: step.part, i, run: step.small, answer }, ...(answer === "go" ? app.arrivals(at, step.small) : []));
      });
      return all;
    };

    // A press on the sign goes inside, also in the steps and the lanes.
    $("stage").addEventListener("click", (event) => { const into = event.target.closest?.(".holds")?.dataset.into; if (into && !event.defaultPrevented) { event.stopPropagation(); stopTrips(); app.enter(local(into)); } }, true);
    addEventListener("keydown", (event) => {
      if (event.target.closest?.("input, select, textarea, dialog") || event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.key === "Backspace" && app.at) { event.preventDefault(); stopTrips(); app.leave(); }
      if (!present() || !["ArrowDown", "ArrowUp"].includes(event.key)) return;
      event.preventDefault();
      if (event.key === "ArrowUp") { stopTrips(); app.leave(); return; }
      const { index } = app.drawing.about(), step = app.drawing.trip()[index] && app.drawing.run.steps.find((one, i) => one.small && app.drawing.momentOf(i) === index);
      if (step) { app.drawing.halt(); go(index, [{ path: local(step.part), run: step.small }]); }
    });
    new ResizeObserver(() => { if (asking && !box.hidden) beside(app.drawing.run.steps.filter((one, i) => one.small && app.drawing.momentOf(i) === asking.m).map((one) => app.boxOf(one.part))); }).observe(main);
    addEventListener("resize", () => { $("run").style.minHeight = ""; });
    // On a phone a tap would leave the tooltip open.
    if (matchMedia("(hover: hover)").matches) $("dive").nextElementSibling.dataset.hint = say("dive_hint");
    crumbs(); choice();
    app.inside = { get trips() { return trips; }, get asking() { return asking; }, get flying() { return flying; }, set dive(how) { dive = how; choice(); }, answers, decide, get dive() { return dive; } };
  }

  return { start, prepare, lens, sign };
})();
if (typeof module === "object") module.exports = Inside;
