/* SPDX-License-Identifier: GPL-3.0-only */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id), all = (what, where = document) => [...where.querySelectorAll(what)];
  const calm = matchMedia("(prefers-reduced-motion: reduce)");

  /* light or dark */
  const theme = document.querySelector(".theme-btn"), root = document.documentElement;
  const press = () => theme.setAttribute("aria-pressed", root.dataset.theme === "dark");
  press();
  theme.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("sketchif-theme", root.dataset.theme); } catch { /* only for this visit */ }
    press();
  });

  /* the menu on a phone */
  const menu = document.querySelector(".menu-btn"), nav = $("site-nav");
  const open = (yes) => { menu.setAttribute("aria-expanded", yes); nav.classList.toggle("open", yes); };
  menu.addEventListener("click", () => open(menu.getAttribute("aria-expanded") !== "true"));
  nav.addEventListener("click", (event) => { if (event.target.closest("a")) open(false); });
  addEventListener("keydown", (event) => { if (event.key === "Escape" && nav.classList.contains("open")) { open(false); menu.focus(); } });

  /* copy */
  for (const button of all(".copy")) button.addEventListener("click", async () => {
    const words = button.previousElementSibling.textContent;
    try { await navigator.clipboard.writeText(words); button.textContent = "Copied"; } catch {
      getSelection().selectAllChildren(button.previousElementSibling); button.textContent = "Press Ctrl+C";
    }
    setTimeout(() => { button.textContent = "Copy"; }, 1800);
  });

  /* tabs */
  for (const list of all("[role=tablist]")) {
    const tabs = all("[role=tab]", list);
    const choose = (tab) => {
      for (const one of tabs) { const on = one === tab; one.setAttribute("aria-selected", on); one.tabIndex = on ? 0 : -1; $(one.getAttribute("aria-controls")).hidden = !on; }
    };
    list.addEventListener("click", (event) => { const tab = event.target.closest("[role=tab]"); if (tab) choose(tab); });
    list.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!step) return;
      const next = tabs[(tabs.indexOf(document.activeElement) + step + tabs.length) % tabs.length];
      choose(next); next.focus(); event.preventDefault();
    });
    if (/Win/.test(navigator.platform) && $("t-win")) choose($("t-win"));
  }
  const way = document.querySelector(".way");
  if (!way) return;

  /* one line through the page: it meets the plates where --in and --out say, and a blue point runs on it */
  const SVG = "http://www.w3.org/2000/svg", track = document.createElementNS(SVG, "svg"), point = document.createElement("i");
  track.setAttribute("class", "track"); track.setAttribute("aria-hidden", "true"); point.className = "point";
  way.append(track, point);
  const ROW = 0.3;  // how far down a card its line is
  let walk = [], long = [], at = 0, frame = 0;

  const word = (style, name) => style.getPropertyValue(name).trim();
  /* where the line leaves or meets a side: a share of its length, or "rail", the place of the buttons on a phone */
  const share = (value, box, style) => value === "rail" ? box.x + box.w - parseFloat(getComputedStyle(way).getPropertyValue("--press") || 104) / 2 - 14 : box.x + box.w * parseFloat(value || 0.5);

  /* corners between two places, always straight or square */
  const corners = (from, to, side) => {
    if (Math.abs(from.x - to.x) < 2) return [{ x: from.x, y: from.y }, { x: from.x, y: to.y }];
    if (side === "turn") return [from, { x: to.x, y: from.y }, to];
    if (from.side) return side === "top" ? [from, { x: to.x, y: from.y }, to] : [from, { x: (from.x + to.x) / 2, y: from.y }, { x: (from.x + to.x) / 2, y: to.y }, to];
    if (side === "left" || side === "right") return [from, { x: from.x, y: to.y }, to];
    const middle = (from.y + to.y) / 2;
    return [from, { x: from.x, y: middle }, { x: to.x, y: middle }, to];
  };
  /* the same corners, round, as many short steps */
  const rounded = (list, bend) => {
    const clean = list.filter((p, i) => !i || Math.hypot(p.x - list[i - 1].x, p.y - list[i - 1].y) > 0.5)
      .filter((p, i, all) => { const a = all[i - 1], b = all[i + 1]; return !a || !b || Math.abs((p.x - a.x) * (b.y - p.y) - (p.y - a.y) * (b.x - p.x)) > 0.5; });
    const out = [clean[0]];
    for (let i = 1; i < clean.length - 1; i++) {
      const [a, p, b] = [clean[i - 1], clean[i], clean[i + 1]], la = Math.hypot(p.x - a.x, p.y - a.y), lb = Math.hypot(b.x - p.x, b.y - p.y);
      const r = Math.min(bend, i === 1 ? la : la / 2, i === clean.length - 2 ? lb : lb / 2);
      const u = { x: (a.x - p.x) / la, y: (a.y - p.y) / la }, v = { x: (b.x - p.x) / lb, y: (b.y - p.y) / lb };
      const c = { x: p.x + (u.x + v.x) * r, y: p.y + (u.y + v.y) * r };
      for (let k = 0; k <= 24; k++) { const t = k / 24 * Math.PI / 2; out.push({ x: c.x - v.x * r * Math.cos(t) - u.x * r * Math.sin(t), y: c.y - v.y * r * Math.cos(t) - u.y * r * Math.sin(t) }); }
    }
    out.push(clean.at(-1));
    return out;
  };
  /* along the edge of a plate, the shorter way round */
  const around = (box, a, b) => {
    const { x, y, w, h } = box, ring = 2 * (w + h);
    const place = (p) => Math.abs(p.y - y) < 1.5 ? p.x - x : Math.abs(p.x - x - w) < 1.5 ? w + p.y - y : Math.abs(p.y - y - h) < 1.5 ? w + h + x + w - p.x : 2 * w + h + y + h - p.y;
    const spot = (s) => { s = (s % ring + ring) % ring; return s < w ? { x: x + s, y } : s < w + h ? { x: x + w, y: y + s - w } : s < 2 * w + h ? { x: x + w - (s - w - h), y: y + h } : { x, y: y + h - (s - 2 * w - h) }; };
    let s = place(a), go = place(b) - s;
    if (Math.abs(go) > ring / 2) go -= Math.sign(go) * ring;
    const list = [a], edges = [0, w, w + h, 2 * w + h].flatMap((e) => [e - ring, e, e + ring]).filter((e) => (e - s) * (e - s - go) < 0).sort((p, q) => (p - q) * Math.sign(go));
    for (const e of edges) list.push(spot(e));
    return rounded([...list, b], Math.min(box.r, w / 2, h / 2));
  };

  const lay = () => {
    const home = way.getBoundingClientRect(), root = getComputedStyle(document.documentElement), bend = parseFloat(getComputedStyle(probe).width);
    const cards = all(".card", way).filter((card) => card.offsetParent), beside = (a, b) => a && b && Math.abs(a.offsetTop - b.offsetTop) < 4;
    const lines = []; let now = null, piece = [], last = null;
    walk = [];
    /* a small step to the side looks like a mistake, so the line leaves the plate right above the next place */
    const leave = (to, side) => {
      if (!last) return;
      const { box, from } = last;
      if (!now.side && side === "top" && Math.abs(now.x - to.x) < bend * 1.6 && to.x > box.x + box.r && to.x < box.x + box.w - box.r) now.x = to.x;
      walk.push(...around(box, from, now)); last = null;
    };
    const finish = () => { if (piece.length > 1) { const round = rounded(piece, bend); lines.push(round); walk.push(...round); } piece = []; };
    for (const thing of way.querySelectorAll("[data-way]")) {
      const style = getComputedStyle(thing);
      if (style.display === "none") continue;
      const rect = thing.getBoundingClientRect(), box = { x: rect.left - home.left, y: rect.top - home.top, w: rect.width, h: rect.height, r: parseFloat(style.borderTopLeftRadius) || parseFloat(style.borderTopRightRadius) || 0 };
      let [side, down] = (word(style, "--in") || "top").split(" ");  // "left 0.3": from the left, this far down
      if (thing.classList.contains("via")) {
        const to = { x: box.x, y: box.y };
        leave(to, side);
        piece.push(...(now ? corners(now, to, side) : [to])); now = to;
        continue;
      }
      const run = thing.querySelector(".run"), on = thing.parentElement.classList.contains("on");
      let to = { x: share(word(style, "--in-x"), box), y: box.y };
      if (run && down && !on) to = { x: side === "left" ? box.x : box.x + box.w, y: box.y + box.h * parseFloat(down) };
      else if (run) {
        const r = run.getBoundingClientRect(), x = r.left - home.left + r.width / 2, y = r.top - home.top + r.height / 2;
        if (on) side = "top";
        if (side === "left" && now.x > box.x || side === "right" && now.x < box.x + box.w) side = "top";  // it comes from above
        to = side === "top" ? { x: on || x > box.x + 4 ? x : Math.min(now.x, box.x + box.w - box.r), y: box.y } : { x: side === "left" ? box.x : box.x + box.w, y };
        if (on) to = { x, y };
      }
      const card = cards.indexOf(thing);  // in the showcase, a row goes from card to card
      if (beside(cards[card - 1], thing)) { side = "left"; to = { x: box.x, y: box.y + box.h * ROW }; }
      leave(to, side);
      piece.push(...corners(now, to, side));
      if (on) { to = { x: to.x, y: box.y }; piece.push(to); }
      finish();
      if (thing.classList.contains("end")) break;
      const [door, value] = card >= 0 && beside(thing, cards[card + 1]) ? ["right", ROW] : word(style, "--out").split(" ");
      now = door === "right" && !on ? { x: box.x + box.w, y: box.y + box.h * parseFloat(value), side: true } : { x: door === "right" ? box.x + box.w * 0.8 : share(value, box), y: box.y + box.h };
      last = { box, from: to }; piece = [];
    }
    track.replaceChildren(...lines.map((list) => {
      const path = document.createElementNS(SVG, "path");
      path.setAttribute("d", "M" + list.map((p) => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join("L"));
      return path;
    }));
    long = [0];
    for (let i = 1; i < walk.length; i++) long.push(long[i - 1] + Math.hypot(walk[i].x - walk[i - 1].x, walk[i].y - walk[i - 1].y));
    if (calm.matches) at = 0;
    put(); wake();
  };
  const probe = document.createElement("i");  // the size of a bend, in pixels
  probe.style.cssText = "position:absolute;visibility:hidden;width:var(--bend)"; way.append(probe);

  const put = () => {
    if (!walk.length) return;
    let low = 0, high = long.length - 1;
    while (low < high) { const middle = low + high + 1 >> 1; if (long[middle] <= at) low = middle; else high = middle - 1; }
    const a = walk[low], b = walk[Math.min(low + 1, walk.length - 1)], step = Math.hypot(b.x - a.x, b.y - a.y) || 1, t = Math.min(1, (at - long[low]) / step);
    point.style.transform = `translate(${(a.x + (b.x - a.x) * t).toFixed(1)}px, ${(a.y + (b.y - a.y) * t).toFixed(1)}px)`;
  };
  /* the point follows the reader. It never jumps: it runs until it is there. */
  const goal = () => {
    const down = scrollY, height = innerHeight, first = walk[0].y, part = Math.min(1, down / (height * 0.6));
    if (down < 4) return 0;
    const y = down - (way.offsetTop) + (first + way.offsetTop) * (1 - part) + height * 0.55 * part;
    const i = walk.findIndex((p) => p.y >= y);
    return i < 0 ? long.at(-1) : long[i];
  };
  let before = 0;
  const move = (time) => {
    const left = goal() - at, gone = Math.min(50, time - before || 16), step = 1 - Math.exp(-gone / 150);
    const most = (2.6 + Math.max(0, Math.abs(left) - 1500) / 500) * gone;  // pixels: only a far way is quicker
    before = time;
    if (Math.abs(left) < 0.6) { at += left; frame = 0; put(); return; }
    at += Math.sign(left) * Math.min(Math.abs(left * step), most);
    put(); frame = requestAnimationFrame(move);
  };
  const wake = () => { if (!frame && walk.length && !calm.matches) { before = performance.now(); frame = requestAnimationFrame(move); } };
  addEventListener("scroll", wake, { passive: true });
  calm.addEventListener?.("change", lay);
  new ResizeObserver(lay).observe(way);
  lay(); document.fonts?.ready.then(lay);

  /* the showcase: the style sheet hides the cards, so it works without this too. Here the numbers, the line and the address follow. */
  const sift = document.querySelector(".sift");
  if (sift) {
    const about = new URLSearchParams(location.search), cards = all(".card[data-set]"), asks = ["set", "levels"];
    const fits = (card, name, value) => value === "all" || card.dataset[name] === value;
    const count = () => {
      const now = Object.fromEntries(asks.map((name) => [name, sift.elements[name].value]));
      for (const name of asks) for (const one of sift.elements[name]) {
        const other = asks.find((n) => n !== name);
        one.nextElementSibling.querySelector("i").textContent = cards.filter((card) => fits(card, name, one.value) && fits(card, other, now[other])).length;
      }
      const left = cards.filter((card) => asks.every((name) => fits(card, name, now[name]))).length;
      const found = document.querySelector(".found");
      found.hidden = false; found.innerHTML = `<b>${left}</b> ${left === 1 ? "drawing" : "drawings"}`;
      const ask = new URLSearchParams(asks.filter((name) => now[name] !== "all").map((name) => [name, now[name]])).toString();
      history.replaceState(null, "", location.pathname + (ask && `?${ask}`) + location.hash);
      lay(); at = Math.min(at, long.at(-1));
    };
    for (const name of asks) { const wish = [...sift.elements[name]].find((one) => one.value === about.get(name)); if (wish) wish.checked = true; }
    sift.addEventListener("change", count);
    sift.addEventListener("submit", (event) => event.preventDefault());
    count();
  }

  /* a drawing runs in its plate. The way back stands under the bar, and Pause is on the screen */
  let place = 0;
  const go = (top) => scrollTo({ top, behavior: "instant" });
  const show = (plate) => go(scrollY + plate.getBoundingClientRect().top - document.querySelector(".bar").offsetHeight - 76);
  const halt = (stop) => {
    if (!stop) return;
    stop.querySelector("iframe").remove(); stop.classList.remove("on");
  };
  for (const run of all(".run")) run.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;  // a new tab opens the page itself
    event.preventDefault();
    const stop = run.closest(".stop"), plate = stop.querySelector(".plate"), on = stop.classList.contains("on"), other = document.querySelector(".stop.on");
    halt(other);
    if (on) { lay(); run.focus({ preventScroll: true }); go(place); return; }
    if (other) lay();
    place = other ? scrollY + stop.getBoundingClientRect().top - 120 : scrollY;
    const page = document.createElement("iframe");
    page.title = `${run.dataset.title}, live`; page.src = run.href;
    page.addEventListener("load", () => {
      try { page.focus({ preventScroll: true }); if (!calm.matches) page.contentWindow.sketchif.drawing.play(); } catch { /* people press Run in the page */ }
    });
    plate.append(page); stop.classList.add("on");
    lay(); show(plate); requestAnimationFrame(() => show(plate));
  });

  /* one plate, several pictures: the buttons above it, or the marked box in the picture, which goes one level down */
  for (const choose of all(".choose")) {
    const buttons = all("button", choose), sheets = all(".layer", $(choose.dataset.layers)), now = choose.parentElement.querySelector(".now");
    let at = 0;
    const turn = (to) => {
      if (to === at) return;
      const from = sheets[at], next = sheets[to], door = sheets[Math.min(at, to)].querySelector(".into");
      from.hidden = true; next.hidden = false;
      buttons.forEach((button, i) => button.setAttribute("aria-pressed", i === to));
      now.textContent = buttons[to].dataset.now;
      if (!calm.matches && next.animate) {  // going in, the new sheet grows out of its box. Going out, it comes back from close
        if (door) next.style.transformOrigin = `calc(${door.style.getPropertyValue("--x")} + ${door.style.getPropertyValue("--wide")} / 2) calc(${door.style.getPropertyValue("--y")} + ${door.style.getPropertyValue("--high")} / 2)`;
        next.animate([{ opacity: 0, transform: door ? `scale(${to > at ? 0.5 : 1.3})` : "none" }, { opacity: 1, transform: "none" }], { duration: door ? 300 : 150, easing: "cubic-bezier(0.2, 0, 0, 1)" });
      }
      at = to;
    };
    buttons.forEach((button, i) => button.addEventListener("click", () => turn(i)));
    for (const sheet of sheets) sheet.querySelector(".into")?.addEventListener("click", (event) => {
      const to = Number(event.currentTarget.dataset.to);
      turn(to); (sheets[to].querySelector(".into") || buttons[to]).focus({ preventScroll: true });
    });
  }
})();
