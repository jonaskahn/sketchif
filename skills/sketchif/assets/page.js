/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The frame around a drawing. It is the same for every drawing and every look: it joins the
 * drawing, the camera, the look and the cards. */
{
  "use strict";
  // The page as it was made, before anything changes in it. A saved copy begins with this text.
  const whole = `<!doctype html>\n${document.documentElement.outerHTML}\n`;
  const $ = (id) => document.getElementById(id), root = document.documentElement, body = document.body;
  const read = (id) => JSON.parse($(id).textContent);
  const stage = $("stage"), narrow = matchMedia("(max-width: 820px)");
  /** What people see now. It's the same object for everybody, also after an edit. */
  const data = read("drawing"), about = read("looks"), levels = new Map();
  // The pictures in the file can be older than its data. What people changed is drawn again at the end.
  const { first: drawn } = Keep.read(whole), filed = structuredClone(data), draws = Boolean($("editor")), memory = Keep.recall(data, draws), newest = memory?.data || filed;
  for (const key of Object.keys(data)) delete data[key];
  Object.assign(data, structuredClone(draws ? drawn : newest));
  // Without the editor, people can only choose icons here, and those need no new drawing.
  if (!draws && data.look?.rider) about.looks = about.looks.map(({ id, look }, n) => ({ id, look: { ...look, rider: data.look.rider, ...(n ? {} : { riders: data.look.riders }) } }));
  Wear.use(data.look);
  // Every drawing has its sheets. Only the one that people see stands on the stage, and the others wait.
  const level = (id, source, box, divs = [...box.children].filter((node) => node.dataset.view)) => { const one = { id, source, divs, svgs: divs.map((div) => div.querySelector("svg")), box, worn: 0 }; levels.set(id, one); return one; };
  /** Every group needs a colour, and a look has at least three. */
  const countOf = (one) => Math.max(3, ...[one, ...Object.values(one.inner || {})].map((each) => Object.keys(each.groups || {}).length));
  level(null, data, stage);
  for (const box of $("levels")?.children || []) level(box.dataset.drawing, Object.assign(data.inner[box.dataset.drawing], {}), box);
  let { source: own, svgs: sheets } = levels.get(null), look1 = 1;
  const sourceOf = (id) => (id === null ? data : { ...data.inner[id], look: { icons: data.look?.icons }, times: data.times });
  const frame = Wear.frame, on = (id, name, action) => $(id).addEventListener(name, action);

  Buttons.dress();

  /** What the cards beside the drawing share. */
  const app = {
    $, narrow, say, sheets, name: about.file,
    looks: about.looks, fonts: {}, edited: {},
    state: { theme: about.looks[0].id, time: "day", ...about.audience },
    source: own, first: structuredClone(own.parts), count: countOf(data), newest: data,
    data, levels, at: "",
    look: null, suited: null, view: null, seen: null, camera: null, drawing: null,
    side: 0, running: false, following: true,
    /** The chosen look as it was made, before it fits a place. */
    get raw() { const id = app.state.theme; return app.edited[id] || app.looks.find((one) => one.id === id).look; },
    // People who only decide, or who are new, and people far from a screen get the names alone.
    get names() { return app.state.who !== "makers" || app.suited.big > 1.2 ? 1.2 : 0.8; },
    colours: (time) => Skin.colours(app.look, time, app.count),
  };

  /* ---------- fonts travel inside the page ---------- */
  for (const look of [own.look, ...Object.values(own.looks || {})]) {
    for (const [name, font] of Object.entries(look?.fonts || {})) {
      app.fonts[name] = font.files.filter((one) => one.copy).map((one) => [one.weight || "400", one.copy, one.range]);
    }
  }
  const faces = Object.entries(app.fonts).flatMap(([name, files]) => files.map(([weight, file, range]) => new FontFace(name, `url(${file}) format("woff2")`, { weight, ...(range ? { unicodeRange: range } : {}) })));
  faces.forEach((face) => document.fonts.add(face));

  /* ---------- the look ---------- */
  /** The colours and the lines of the frame. */
  app.wear = () => {
    const { state } = app;
    app.suited = Skin.suit(app.raw, state.where);
    const look = app.look = app.suited.look, c = app.colours(state.time), set = (name, value) => root.style.setProperty(`--${name}`, value);
    for (const [name, value] of Object.entries(c)) set(name, value || "none");
    set("dot", c.case || c.page);
    set("font", look.font.text); set("title", look.font.title); set("round", `${look.corner}px`); set("large", app.suited.big);
    set("bar", c.ink); set("bar-words", c.page); set("bar-quiet", c.pale);
    Object.assign(root.dataset, { time: state.time, edge: look.edge, bar: look.bar, where: state.where });
    root.style.colorScheme = state.time === "night" ? "dark" : "light";
    const broad = Wear.logoWidth(look, 48);
    $("sign").style.display = broad ? "" : "none";
    $("sign").setAttribute("viewBox", `0 0 ${broad} 48`); $("sign").style.setProperty("--broad", broad / 48);
    $("sign").replaceChildren(...Wear.sign(look, look.bar === "ink" ? { ink: "page", page: "ink" } : {}, undefined, broad));
    if (app.camera) app.camera.pace = look.pace;
    const other = say(state.time === "night" ? "day" : "night");
    Buttons.set($("light"), other, state.time === "night" ? "day" : "night");
    app.worn?.();
    app.edit?.wear();
  };
  /** The same look on the drawing itself. */
  app.dress = () => {
    look1 += 1;
    if (app.edit?.on) return;   // it gets dressed when people come back from the editor
    const id = app.places ? app.places.get(app.at).id : null;
    app.wearLevel(id);
    if (app.drawing) signs();
    stage.querySelectorAll(".dot .rider").forEach((g) => g.replaceChildren(...Rider.nodes(app.look.rider)));
    app.camera?.draw();
  };
  /** The drawings that wait put the look on when somebody wants to see them. */
  app.wearLevel = (id) => {
    const one = levels.get(id);
    if (one.worn === look1) return;
    one.worn = look1;
    for (const svg of one.svgs) { Wear.wear(svg, app.look, app.places?.get(app.at).id === id ? app.source : sourceOf(id), { unknown: say("unknown") }); app.dressed?.(svg, id); }
  };
  app.light = (time) => { app.state.time = time; app.wear(); };
  on("light", "click", () => app.light(app.state.time === "night" ? "day" : "night"));

  /* ---------- heads that stay in sight ---------- */
  function stickOne(svg) {
    Mirror.within(svg, () => {
      const own = Views.of(svg.parentNode.dataset.view).heads?.(svg);
      if (!own) return;
      const heads = Wear.make("g", { class: "heads" });
      heads.append(...own.nodes); heads.dataset.top = own.top; heads.dataset.high = own.high;
      if (own.left !== undefined) heads.dataset.left = own.left;
      svg.append(heads);
    });
  }
  /** How far heads at the side have to move, so that they stay where people begin to read. */
  function sideways(first) {
    const [x, , wide] = app.view.dataset.full.split(" ").map(Number);
    return say.rtl ? Math.min(0, app.seen.x + app.seen.w - (2 * x + wide - first)) : Math.max(0, app.seen.x - first);
  }
  function stick() {
    const heads = app.view.querySelector(".heads");
    if (!heads) return;
    const down = Math.max(0, app.seen.y - Number(heads.dataset.top)), aside = heads.dataset.left ? sideways(Number(heads.dataset.left)) : 0;
    heads.setAttribute("transform", `translate(${aside} ${down})`);
    for (const ground of [...heads.querySelectorAll(".stuck")].slice(0, heads.dataset.left ? undefined : 1)) ground.setAttribute("opacity", down || aside ? 1 : 0);
  }

  /* ---------- the camera ---------- */
  const join = (all) => {
    const x = Math.min(...all.map((b) => b.x)), y = Math.min(...all.map((b) => b.y));
    return { x, y, w: Math.max(...all.map((b) => b.x + b.w)) - x, h: Math.max(...all.map((b) => b.y + b.h)) - y };
  };
  const boxOf = (ids) => join(ids.map((id) => app.view.querySelector(`[data-part="${id}"] .box`)).filter(Boolean).map(frame));
  const wayOf = (key) => {
    const line = key && [...app.view.querySelectorAll(".link")].find((g) => g.dataset.link === key)?.querySelector(".line");
    if (!line) return [];
    const b = line.getBBox();
    return [{ x: b.x, y: b.y, w: b.width, h: b.height }];
  };
  /** How much of the stage the cards cover. They stand at the end of a line. */
  const END = say.rtl ? "left" : "right";
  /** A frame with `--over: 1` lays its bar and its dock over the drawing. Then the drawing keeps clear of them, and
   *  what floats over it learns how high they are. */
  function floats() {
    const none = { head: 0, dock: 0 };
    if (narrow.matches || body.classList.contains("present") || getComputedStyle(body).getPropertyValue("--over").trim() !== "1") return none;
    const at = stage.getBoundingClientRect(), dock = $("run");
    const now = { head: Math.max(0, $("head").getBoundingClientRect().bottom - at.top), dock: dock.hidden ? 0 : Math.max(0, at.bottom - dock.getBoundingClientRect().top) };
    body.style.setProperty("--head", `${now.head}px`);
    body.style.setProperty("--dock", `${now.dock}px`);
    return now;
  }
  const bars = new ResizeObserver(floats);
  bars.observe($("head"));
  bars.observe($("run"));
  function covered() {
    const over = floats(), top = over.head + ($("trail").hidden ? 0 : 46);
    if (body.classList.contains("present")) return { top };
    const bottom = over.dock + (app.view?.parentNode.dataset.view === "map" ? 60 : 0), low = $("panel").getBoundingClientRect();
    if (body.classList.contains("open")) return narrow.matches ? { top, bottom: Math.max(0, stage.getBoundingClientRect().bottom - low.top) } : { top, [END]: 324, bottom };
    if (narrow.matches) return { top, bottom: $("timing").open ? $("timing").querySelector(".menu").offsetHeight : bottom };
    return { top, [END]: app.side, bottom };
  }
  const camera = app.camera = Camera.create(stage, {
    inset: covered, rtl: say.rtl,
    twice,
    names: () => app.names,
    resized() { if (!app.goal || !mayFollow()) return false; go(); return true; },
    changed(now) {
      app.seen = now.seen;
      $("much").textContent = say("zoom_now", { n: Math.round(now.k * 100) });
      if (app.view) { stick(); small(); }
    },
  });
  /** True when people see the whole drawing. */
  app.whole = () => {
    const { home } = camera, s = app.seen;
    return s.x <= home.x + 30 && s.y <= home.y + 30 && s.x + s.w >= home.x + home.w - 30 && s.y + s.h >= home.y + home.h - 60;
  };
  /** Do something that changes the free room. Who saw everything before sees everything after. */
  app.keeping = (action) => { const all = app.whole(); action(); openSigns(); if (all && !camera.taken) camera.fit(); };

  /** Double-click: a part comes close, and the paper beside it shows everything again. */
  function twice(target) {
    const part = target.closest("[data-part]"), row = target.closest("[data-step]"), link = target.closest("[data-link]"), group = target.closest(".group");
    const near = (box, most) => { camera.byHand(); camera.see(box, { lazy: false, least: 1.6, most, air: narrow.matches ? 8 : 40 }); };
    // Outside of everything: first the whole drawing, and then the drawing around it.
    const out = () => { if (app.at && app.whole() && !part) return app.leave(); camera.byHand(); camera.fit(); };
    const now = camera.now, inside = (b) => now.x > b.x && now.x < b.x + b.w && now.y > b.y && now.y < b.y + b.h;
    if (part && (app.drawing.about().view === "map" || part.querySelector(".holds[data-into]")) && app.places.has(Nest.under(app.at, part.dataset.part))) return app.enter(Nest.under(app.at, part.dataset.part));
    if (part) {
      const box = frame(part.querySelector(".box"));
      if (now.k > 1.55 && inside(box) && !camera.moving) return out();
      app.drawing.choose(part.dataset.part);
      if (app.drawing.about().view === "map") return near(box, 2.2);
      const down = /,?\s*([\d.]+)\)/.exec(app.view.querySelector(".heads")?.getAttribute("transform") || "")?.[1];
      return near({ ...box, y: box.y + (Number(down) || 0) }, 1.6);
    }
    if (link) {
      app.drawing.choose(link.dataset.link);
      const ends = link.dataset.link.split(" #")[0].split(" > ");
      return near(join([boxOf(ends), ...wayOf(link.dataset.link)]), 1.6);
    }
    if (row) return near(frame(row.querySelector(".press")), 1.6);
    // Everything is in sight already, so a group is the next thing to go to.
    if (group && app.whole()) return near(frame(group.querySelector("rect")), 1.6);
    out();
  }

  /* ---------- what the drawing asks from its frame ---------- */
  /** What the running step wants to show. The page and the film both ask for it. */
  app.goal = null;
  const go = app.showStep = (more) => { if (!app.goal) return; const { box, how } = app.goal(narrow.matches); camera.see(box, { ...how, ...more }); };
  const mayFollow = () => app.running && app.following && $("follow").checked;
  let left = null;  // what the open view does when people leave it
  const hooks = app.hooks = {
    timing: () => null,
    changed: () => false,
    timed() {},
    /** The view that people see, the ones that this drawing has, and what the view can show. */
    views(name, there, items, item) {
      if (!$("views")) return;
      for (const button of $("views").children) { button.hidden = !there.has(button.dataset.view); button.setAttribute("aria-pressed", String(button.dataset.view === name)); }
      $("views").hidden = there.size < 2;
      if (!which) return;
      $("items").replaceChildren(...items.map((one) => new Option(one.name, one.id, false, one.id === item)));
      which.sync(); $("items").nextElementSibling.hidden = items.length < 2;
    },
    picked() { runs.sync(); if (app.view) { signs(); openSigns(); } },
    stopped() { app.byHand?.(); app.running = false; app.following = true; $("again-follow").hidden = true; camera.fit(); },
    seen(svg, name) {
      const other = svg !== app.view || !left;
      if (other) left?.();
      app.view = svg;
      const [, y, , h] = svg.dataset.full.split(" ").map(Number), lines = [...svg.querySelectorAll(".links .line, .label rect:first-child")].map((node) => { const b = node.getBBox(); return { x: b.x, y: b.y, w: b.width, h: b.height }; }).filter((b) => b.w || b.h);  // a hidden label has no size
      const all = join([...[...svg.querySelectorAll(".part .box, .group rect:first-child, .row .press, .door rect")].map(frame), ...lines, ...(Views.of(name).whole?.(svg) || [])]);
      // The page has the title and the signs already, so the view leaves them out.
      const bottom = name === "map" ? all.y + all.h + 20 : y + h - 20, top = Views.of(name).top?.(all) ?? all.y - 20;
      const home = { x: all.x - 28, y: top, w: all.w + 56, h: bottom - top };
      $("signs").hidden = name !== "map" || !$("signs").querySelector("li");
      openSigns();
      camera.use(svg, home);
      map(home);
      camera.draw();
      if (app.running) go();
      if (other) left = Views.of(name).open?.(svg, app) || (() => {});
    },
    pressed({ parts, link }) {
      camera.see(join([boxOf(parts), ...wayOf(link)]), { least: 0.85, most: 1.25, air: narrow.matches ? 24 : 90 });
    },
    step({ parts, links }) {
      app.goal = (tight) => ({ box: join([boxOf(parts), ...links.flatMap(wayOf)]), how: { least: 0.85, most: 1.35, air: tight ? 18 : 70 } });
      if (mayFollow()) go();
    },
    row(rows, name, legs = []) {
      if (!rows.length) return;
      app.goal = () => {
        const press = join(rows.map((row) => frame(row.querySelector(".press")))), heads = app.view.querySelector(".heads");
        // The answer can go further back than the arrow of this row, so the view holds the whole way.
        const ends = Views.of(name).columns ? legs.flatMap((leg) => [leg.from, leg.to]).map((id) => app.view.querySelector(`[data-part="${id}"] .box`)).filter(Boolean).map(frame).map((b) => b.x + b.w / 2) : [];
        const box = ends.length ? { x: Math.min(...ends) - 60, w: Math.max(...ends) - Math.min(...ends) + 120, y: press.y, h: press.h } : press;
        return { box, how: { least: 0.72, most: 1.15, air: 30, sticky: Number(heads?.dataset.high || 0) } };
      };
      if (mayFollow()) go();
    },
    /** A step opened by hand keeps the zoom. The view only moves when the step is out of sight. */
    peek() { const { k } = camera.now; go({ least: Math.min(k, 1) * 0.999, most: k, air: 12 }); },
    began() { app.running = true; app.following = true; $("again-follow").hidden = true; app.drawing?.walk(); },
    over() { if (app.ended?.()) return; app.running = false; $("again-follow").hidden = true; if (app.following && $("follow").checked) camera.fit(); },
    hand() {
      app.running = false; app.byHand?.();
      stage.querySelector("#dots")?.remove();
      stage.querySelectorAll(".now").forEach((node) => node.classList.remove("now"));
      $("again-follow").hidden = true;
    },
    rider: () => app.look.rider,
    edge: (part) => Wear.outline(part),
    /** Ways that go at the same time can also be shown one by one. */
    splits(there, alone) {
      $("turns").hidden = !there;
      for (const button of $("turns").children) button.setAttribute("aria-pressed", String((button.dataset.turns === "alone") === alone));
    },
    icons: (id) => app.icons?.(id),
    /** The numbers of another run wear the look too. */
    numbered: (svg) => Wear.stamps(svg, app.look),
  };
  stage.addEventListener("taken", () => { if (app.running && app.following) { app.following = false; $("again-follow").hidden = !$("follow").checked; } });
  on("again-follow", "click", () => { app.following = true; $("again-follow").hidden = true; go(); });

  /* ---------- the small map ---------- */
  function map(home) {
    const rect = (r, more) => { const b = frame(r); return Wear.make("rect", { x: b.x, y: b.y, width: b.w, height: b.h, ...more }); };
    const groups = [...app.view.querySelectorAll(".group rect:first-child")].map((r) => rect(r, { fill: r.getAttribute("fill") }));
    const parts = [...app.view.querySelectorAll(".part .box, .row > .press")].map((r) => rect(r, { fill: r.closest(".row") ? "var(--rim)" : "var(--quiet)", rx: 10 }));
    $("small").setAttribute("viewBox", `${home.x} ${home.y} ${home.w} ${home.h}`);
    $("small").style.aspectRatio = `${home.w} / ${home.h}`;
    $("small").replaceChildren(...groups, ...parts, Wear.make("rect", { id: "here", fill: "var(--signal)", "fill-opacity": 0.14, stroke: "var(--signal)", "stroke-width": home.w / 70 }));
  }
  function small() {
    const here = $("here"), { seen } = app;
    if (!here || !camera.home) return;
    for (const [name, value] of Object.entries({ x: seen.x, y: seen.y, width: seen.w, height: seen.h })) here.setAttribute(name, value);
    $("small").classList.toggle("on", !app.whole());
  }
  const jump = (event) => {
    const at = new DOMPoint(event.clientX, event.clientY).matrixTransform($("small").getScreenCTM().inverse());
    camera.center(at.x, at.y);
  };
  on("small", "pointerdown", (event) => { $("small").setPointerCapture(event.pointerId); jump(event); });
  on("small", "pointermove", (event) => { if ($("small").hasPointerCapture(event.pointerId)) jump(event); });

  /* ---------- the signs: a part of the frame, so they are always big enough to read ---------- */
  function signs() {
    const parts = Object.values(own.parts), links = Object.values(own.links || {}), all = Object.values(own.runs || {}), steps = all.flatMap((one) => Runs.flat(one.steps).map((step) => step.raw));
    const run = own.runs?.[app.drawing?.about().run] || all[0], marked = (end) => sheets[0].querySelector(`.fate.${end}`);
    const line = (d, more) => Wear.make("path", { d, fill: "none", stroke: "var(--ink)", "stroke-width": 1.75, ...more }), solid = (d) => Wear.make("path", { d, fill: "var(--ink)" });
    const list = [
      [run, () => [line("M1 11h28", { stroke: "var(--signal)", "stroke-width": 3.5 })], run?.name || say("run")],
      [run?.steps.some((one) => one.together), () => [0, 1].flatMap((n) => [Wear.make("circle", { cx: 11 + 22 * n, cy: 11, r: 10, fill: "var(--signal)" }), Wear.make("text", { x: 11 + 22 * n, y: 15.3, "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: "var(--on)" }, n ? "2b" : "2a")]), say("s_pair"), 44],
      [links.some((one) => one.answer) || steps.some((one) => one.on.includes(" < ")), () => [line("M8 11h18", { "stroke-width": 2 }), solid("M39 11l-14-7.5v15zM1 11l8-4.6v9.2z")], say("s_two"), 40],
      [links.some((one) => one.waits === false), () => [line("M1 11h28", { "stroke-dasharray": "5 4" })], say("s_wait")],
      [parts.some((one) => one.inside), () => [Wear.make("g", { transform: "translate(15 11)" }, undefined)].map((g) => { g.append(...app.sign()); return g; }), say("holds")],
      [parts.some((one) => one.outside), () => [line("M2 3h26v16h-26z", { "stroke-dasharray": "5 4" })], say("s_not")],
      [marked("stops"), () => [Wear.make("circle", { cx: 15, cy: 11, r: 10.5, fill: "var(--signal)" }), Wear.make("rect", { x: 11, y: 7, width: 8, height: 8, fill: "var(--on)" })], say("s_stop")],
      [marked("works-differently"), () => [Wear.make("circle", { cx: 15, cy: 11, r: 9.5, fill: "none", stroke: "var(--ink)", "stroke-width": 2 }), solid("M12 6.5l8 4.5-8 4.5z")], say("s_go")],
      [marked("not-known"), () => [Wear.make("circle", { cx: 15, cy: 11, r: 9.5, fill: "none", stroke: "var(--signal)", "stroke-width": 2 }), Wear.make("text", { x: 15, y: 15.8, "text-anchor": "middle", "font-size": 13, "font-weight": 700, fill: "var(--signal)" }, say("unknown_sign"))], say("s_ask")],
      ...Causes.signs(Causes.open(own), say).map(([kind, short, words]) => [true, () => { const g = Wear.make("g", { transform: "translate(15 0.5) scale(.72)" }); g.append(...Wear.nodes(Shapes.gate(kind, short, 0, 0, app.look, { ink: "var(--ink)", box: "var(--box)" }))); return [g]; }, words]),
    ];
    $("signs").querySelector("ul").replaceChildren(...list.filter(([there]) => there).map(([, draw, words, wide = 30]) => {
      const li = document.createElement("li"), svg = Wear.make("svg", { viewBox: `0 0 ${wide} 22`, "aria-hidden": "true" });
      svg.style.width = `${wide}px`;
      svg.append(...draw()); li.append(svg, words);
      if (say.rtl) for (const one of svg.childNodes) Mirror.turn(one, wide);
      return li;
    }));
    const credit = Wear.credits(app.look, own);
    if (credit) $("signs").querySelector("ul").append(Object.assign(document.createElement("li"), { className: "credit", textContent: credit }));
    const whose = Credits.entry(app);
    if (whose) $("signs").querySelector("ul").append(whose);
  }
  /** The signs stand in one row when there is room for it. Or else they wait behind a button. */
  let inOneRow = false;
  function openSigns() {
    const box = $("signs");
    box.classList.remove("tight"); box.open = true;
    const free = stage.clientWidth - $("zoom").offsetWidth - 40 - (narrow.matches ? 0 : app.side);
    inOneRow = stage.clientHeight > 560 && innerWidth > 900 && box.querySelector("ul").scrollWidth <= free;
    box.classList.toggle("tight", !inOneRow); box.open = inOneRow;
  }
  new ResizeObserver(openSigns).observe(stage);
  addEventListener("pointerdown", (event) => { const box = $("signs"); if (!inOneRow && box.open && !box.contains(event.target)) box.open = false; }, true);

  /* ---------- buttons and keys ---------- */
  const zoom = (times) => { camera.byHand(); camera.zoom(times); };
  on("in", "click", () => zoom(1.4));
  on("out", "click", () => zoom(1 / 1.4));
  on("fit", "click", () => { camera.byHand(); camera.fit(); });
  addEventListener("keydown", (event) => {
    if (event.target.closest?.("input, select, textarea, dialog") || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "+" || event.key === "=") zoom(1.4);
    else if (event.key === "-" || event.key === "−") zoom(1 / 1.4);
    else if (event.key === "0") $("fit").click();
    else if (event.target === stage && event.key.startsWith("Arrow") && !body.classList.contains("present")) {
      const [dx, dy] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key], now = camera.now;
      camera.byHand(); camera.go({ x: now.x + (dx * 120) / now.k, y: now.y + (dy * 120) / now.k, k: now.k });
    } else return;
    event.preventDefault();
  });
  // A part that gets the keyboard comes into sight.
  stage.addEventListener("focusin", (event) => {
    const id = event.target.dataset?.part;
    if (id && event.target.matches(":focus-visible")) camera.see(boxOf([id]), { least: 0.3, most: 1.2 });
  });
  // On paper people get the whole drawing, not the place where they were.
  addEventListener("beforeprint", () => camera.fit(true));
  document.querySelectorAll("#views button").forEach((button) => button.addEventListener("click", () => app.drawing.see(button.dataset.view)));
  document.querySelectorAll("#turns button").forEach((button) => button.addEventListener("click", () => app.drawing.single(button.dataset.turns === "alone")));
  const runs = Controls.select($("runs"), say("what_run"), "route");
  // Only a drawing with several plans or processes has this one.
  const which = $("items") && Controls.select($("items"), say("what_item"), "map");
  if (which) on("items", "change", () => app.drawing.item($("items").value));
  Controls.search($("find"), {
    label: say("parts"), none: () => say("no_part"), all: () => [...app.places.values()].flatMap((place) => [...place.parts.values()].map((one) => ({ value: Nest.under(place.path, one.id), name: one.name, more: say.list([one.kind, place.path && say("in_there", { x: place.name })].filter(Boolean)) }))),
    async choose(path) {
      const id = path.split("/").at(-1);
      await app.visit(path.split("/").slice(0, -1).join("/"));
      app.drawing.see("map"); app.drawing.choose(id); camera.see(boxOf([id]), { least: 0.85, most: 1.25, air: 90 });
    },
  });

  /* ---------- present ---------- */
  async function present(yes) {
    body.classList.toggle("present", yes);
    $("leave").hidden = !yes;
    if (yes) {
      app.closeCard();
      $("timing").open = false;
      if (Views.of(app.drawing.about().view).runs === false) app.drawing.see("map");  // a run needs a view that shows it
      try { await root.requestFullscreen?.(); } catch { /* the frame around may refuse */ }
      app.drawing.play();
    } else {
      if (document.fullscreenElement) document.exitFullscreen();
      $("show").focus();
    }
  }
  $("show")?.addEventListener("click", () => present(true));
  on("leave", "click", () => present(false));
  addEventListener("keydown", (event) => { if (event.key === "Escape" && body.classList.contains("present")) present(false); });
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && body.classList.contains("present")) present(false); });

  /* ---------- begin ---------- */
  /** Start the drawing, or start it again with other times. */
  /** Put another drawing on the stage. `ghost` is a sheet that stays for the flight. */
  app.take = (next, path = "") => {
    const before = { ...data }, inner = (one) => Object.keys(one.inner || {}), mine = (one, id) => (id === null ? { ...one, inner: 0, look: 0, looks: 0 } : one.inner?.[id]), icons = Change.same(before.look?.icons, next.look?.icons);
    app.drawing.end();
    if (app.at) app.level("", null);
    for (const key of Object.keys(data)) delete data[key];
    Object.assign(data, structuredClone(next));
    const fresh = new Set([null, ...inner(data)].filter((id) => !icons || !levels.has(id) || !Change.same(mine(before, id), mine(data, id)))), held = (id) => Object.values(Change.holds(id === null ? data : data.inner[id]));
    // A drawing shows how its smaller ones end, and a smaller one shows the names around it.
    for (let more = true; more;) { more = false; for (const id of [null, ...inner(data)]) if (!fresh.has(id) && held(id).some((one) => fresh.has(one))) { fresh.add(id); more = true; } }
    for (const id of [null, ...inner(data)]) if (fresh.has(id)) held(id).forEach((one) => fresh.add(one));
    const shelf = $("levels") || body.appendChild(Object.assign(document.createElement("div"), { id: "levels", hidden: true }));
    for (const [id, one] of levels) if (id !== null && !(id in (data.inner || {}))) { one.box.remove(); levels.delete(id); }
    const scenes = JSON.parse($("scenes").textContent);
    for (const id of fresh) {
      const old = levels.get(id), { sheets: now, scene } = Redraw.level(data, id, old ? Redraw.planned(old.divs) : new Map()), divs = Redraw.divs(now);
      const home = old?.box || shelf.appendChild(Object.assign(document.createElement("div"), { className: "level" }));
      home.dataset.drawing = id ?? "";
      for (const div of old?.divs || []) div.remove();
      if (id === null) stage.prepend(...divs); else home.append(...divs);
      const { svgs } = level(id, null, home, divs);
      svgs.forEach(stickOne);
      scenes[id ?? ""] = scene;
    }
    for (const id of Object.keys(scenes)) if (id && !levels.has(id)) delete scenes[id];
    $("scenes").textContent = JSON.stringify(scenes);
    for (const [id, one] of levels) one.source = id === null ? data : data.inner[id];
    ({ source: own, svgs: sheets } = levels.get(null));
    for (const one of app.off || []) if (!Nest.open(data).has(one.split("/").slice(0, -1).join("/"))) app.off.delete(one);
    app.places = Nest.open(data); app.at = ""; app.newest = data;
    app.count = countOf(data); app.restyle(data); Wear.use(data.look);
    document.title = data.title || ""; document.querySelector("#head h1").textContent = data.title || "";
    if ($("show")) $("show").hidden = !Object.keys(data.runs || {}).length;
    app.wear(); app.dress();
    app.show(app.places.has(path) ? path : "", { view: "map" }); app.here();
    camera.fit(true);
  };
  /** The looks as people can choose them, from data that may be newer than the page. */
  app.restyle = (from) => { app.looks = Redraw.looks(from); app.edited = {}; if (!app.looks.some((one) => one.id === app.state.theme)) app.state.theme = app.looks[0].id; };
  /** Another running icon. It goes with every look of the drawing. */
  app.ride = (rider, without) => {
    Keep.ride(data, rider, [], without);
    app.looks = app.looks.map(({ id, look }, n) => ({ id, look: { ...look, rider, ...(n ? {} : { riders: data.look.riders }) } }));
    for (const id of Object.keys(app.edited)) app.edited[id] = { ...app.edited[id], rider };
    app.newest = data; app.changed(); app.wear(); app.dress();
  };
  app.level = (path, ghost) => {
    const next = levels.get(app.places.get(path).id), was = levels.get(app.places.get(app.at).id);
    if (next !== was) {
      for (const div of was.divs) if (div !== ghost) was.box === stage ? $("levels").append(div) : was.box.append(div);
      stage.prepend(...next.divs);
    }
    app.at = path; own = next.source; sheets = next.svgs;
    app.source = sourceOf(next.id); app.first = structuredClone(own.parts);
    app.wearLevel(next.id); app.timingOf?.(next.id);
  };
  app.sourceOf = sourceOf;
  app.boxOf = (id) => boxOf([id]);
  app.open = (source = app.source, old = null) => {
    app.drawing?.end();
    app.source = source; app.view = null; app.running = false; app.drawing = null;
    $("again-follow").hidden = true; body.classList.remove("open");
    signs();
    app.drawing = Drawing.start(document, hooks, { source, say, first: old?.view });
    if (old) app.drawing.back(old);
    signs(); openSigns();
  };
  if (matchMedia("(prefers-color-scheme: dark)").matches) app.state.time = "night";
  app.state.time = Skin.PLACES[app.state.where].time || app.state.time;
  app.places = Nest.open(data);
  Tips.start();
  Dock.start(say("dock_size"));
  Inside.prepare(app); Keep.start(app, whole, filed, memory);
  app.wear(); app.dress(); [...levels.values()].flatMap((one) => one.svgs).forEach(stickOne);
  Card.start(app); Timing.start(app); Export.start(app);
  Inside.start(app);
  Credits.start(app);
  if ($("editor")) Edit.start(app);
  app.open();
  if (draws && !Change.same(newest, data)) app.take(newest);
  if (draws) { const box = app.kept(); box.id = "unsaved"; box.hidden = Change.same(newest, filed); document.querySelector("main").append(box); }
  if (!app.running) camera.fit(true);
  // Words get their real width when the fonts are there.
  const settle = () => { app.dress(); openSigns(); };
  Promise.all(faces.map((face) => face.load())).then(settle, settle);
  // Tests and curious people can ask the page.
  self.sketchif = app;
}
