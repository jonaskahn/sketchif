/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The camera. It only changes what part of the drawing people see, never the drawing. */
const Camera = (() => {
  "use strict";
  const FAR = 0.38, MIDDLE = 0.8, NEAR = 1.55, LEAST = 0.12, MOST = 4;
  const clamp = (n, low, high) => Math.min(high, Math.max(low, n));

  /** The way from one view to another: it goes up, across and down again, as a map does.
   *  After J. van Wijk and W. Nuij, "Smooth and efficient zooming and panning", 2003. */
  function flight([x0, y0, w0], [x1, y1, w1]) {
    const bend = 1.3, dx = x1 - x0, dy = y1 - y0, far = Math.hypot(dx, dy);
    if (far < 1e-3 * w0) {
      const long = Math.abs(Math.log(w1 / w0)) / bend, way = w1 < w0 ? -1 : 1;
      return { long, at: (s) => [x0 + dx * s, y0 + dy * s, w0 * Math.exp(way * bend * s * long)] };
    }
    const b = (one, sign) => (w1 * w1 - w0 * w0 + sign * bend ** 4 * far * far) / (2 * one * bend * bend * far);
    const r = (value) => Math.log(Math.sqrt(value * value + 1) - value);
    const r0 = r(b(w0, 1)), r1 = r(b(w1, -1)), long = (r1 - r0) / bend;
    return {
      long,
      at: (part) => {
        const s = part * long, u = (w0 / (bend * bend * far)) * (Math.cosh(r0) * Math.tanh(bend * s + r0) - Math.sinh(r0));
        return [x0 + u * dx, y0 + u * dy, (w0 * Math.cosh(r0)) / Math.cosh(bend * s + r0)];
      },
    };
  }

  /** How big a box can get in this room. */
  const whole = (box, free, air = 0) => Math.min(free.w / (box.w + 2 * air), free.h / (box.h + 2 * air));
  const middle = (box) => ({ x: box.x + box.w / 2, y: box.y + box.h / 2 });

  /** Everything, in the middle. */
  const all = (home, free) => ({ ...middle(home), k: Math.min(whole(home, free), 1.5) });

  /** Where a film begins: everything, or for a long list its start in a size that people can read. */
  function first(home, free, kind) {
    const { clear } = Views.of(kind);
    if (!clear || whole(home, free) >= clear) return all(home, free);
    const read = clamp(free.w / home.w, clear, 1.1), x = Math.min(home.x + free.w / read / 2, home.x + home.w / 2 + Math.max(0, home.w - free.w / read) / 2);
    return { k: read, x, y: home.y + free.h / read / 2 };
  }

  /** Where to go for this box, or null when people can already read it where it is. */
  function aim(box, { least = 0.85, most = 1.3, air = 46, lazy = true, sticky = 0 }, now, free) {
    if (![box.x, box.y, box.w, box.h].every(Number.isFinite)) return null;  // not in this view
    const half = { w: free.w / now.k / 2, h: free.h / now.k / 2 };
    const inside = box.x >= now.x - half.w && box.x + box.w <= now.x + half.w && box.y >= now.y - half.h + sticky && box.y + box.h <= now.y + half.h;
    if (lazy && inside && now.k >= least && now.k <= most * 1.25) return null;
    return { ...middle(box), y: middle(box).y - sticky / 2, k: clamp(whole(box, free, air), Math.min(least, 0.5), most) };
  }

  /** The way from one view to another in time: `where(ms)` is the view at that moment. */
  function fly(from, to, wide, pace) {
    const way = flight([from.x, from.y, wide / from.k], [to.x, to.y, wide / to.k]);
    const long = way.long < 1e-4 ? 0 : clamp(pace * (0.55 + way.long * 0.35), 180, 1600);
    return { long, where(ms) {
      const t = long ? clamp(ms / long, 0, 1) : 1;
      if (t >= 1) return to;
      const [x, y, w] = way.at(t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2);
      return { x, y, k: wide / w };
    } };
  }

  const levelOf = (k, kind, names) => (kind !== "map" ? "" : k < FAR ? "far" : k < names ? "mid" : k < NEAR ? "" : "near");

  function create(stage, { inset, changed, twice, names = () => MIDDLE, resized = () => false }) {
    let svg = null, home = null, now = { x: 0, y: 0, k: 1 }, pace = 700, moving = 0, level = "", taken = false;
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    const size = () => ({ w: stage.clientWidth || 1, h: stage.clientHeight || 1 });

    /** The part of the stage that nothing covers. */
    function open() {
      const { w, h } = size(), { left = 0, right = 0, top = 0, bottom = 0 } = inset();
      return { w: Math.max(80, w - left - right), h: Math.max(80, h - top - bottom), x: (left - right) / 2, y: (top - bottom) / 2 };
    }

    /** The part of a drawing that this view shows. */
    function part(now) {
      const { w, h } = size(), free = open();
      return { x: now.x - (w / 2 + free.x) / now.k, y: now.y - (h / 2 + free.y) / now.k, w: w / now.k, h: h / now.k };
    }

    function draw() {
      if (!svg) return;
      const { w, h } = size(), { x, y } = part(now);
      svg.setAttribute("viewBox", `${x} ${y} ${w / now.k} ${h / now.k}`);
      const next = levelOf(now.k, svg.parentNode.dataset.view, names());
      if (next !== level) { for (const name of ["far", "mid", "near"]) svg.classList.toggle(name, name === next); level = next; }
      svg.style.setProperty("--k", now.k);
      changed({ ...now, level, seen: { x, y, w: w / now.k, h: h / now.k } });
    }

    function stop() { cancelAnimationFrame(moving); moving = 0; }

    /** People can always get far enough away to see everything. */
    const near = (k) => clamp(k, Math.min(LEAST, whole(home, open())), MOST);

    function set(next) {
      now = { ...now, ...next, k: near(next.k ?? now.k) };
      now.x = clamp(now.x, home.x, home.x + home.w);
      now.y = clamp(now.y, home.y, home.y + home.h);
      draw();
    }

    function go(next, quick) {
      stop();
      next = { x: next.x, y: next.y, k: near(next.k) };
      if (quick || calm.matches) return set(next);
      const way = fly(now, next, open().w, pace), start = performance.now();
      if (!way.long) return set(next);
      const tick = (time) => {
        if (time - start >= way.long) { moving = 0; return set(next); }
        now = way.where(Math.max(0, time - start));
        draw();
        moving = requestAnimationFrame(tick);
      };
      moving = requestAnimationFrame(tick);
    }

    const fit = (quick) => go(all(home, open()), quick);

    /** Show this box. When people can already read it where it is, nothing moves. */
    function see(box, how = {}) {
      const next = aim(box, how, now, open());
      if (next) go(next);
    }

    function zoom(times, at, quick) {
      const free = open(), { w, h } = size(), k = near(now.k * times);
      const px = at ? at.x - w / 2 - free.x : 0, py = at ? at.y - h / 2 - free.y : 0;
      const next = { x: now.x + px / now.k - px / k, y: now.y + py / now.k - py / k, k };
      if (quick) { stop(); set(next); } else go(next);
    }

    /* ---------- hands ---------- */

    const fingers = new Map();
    let pressed = null, dragged = false, click1 = null;
    const place = (event) => { const at = stage.getBoundingClientRect(); return { x: event.clientX - at.left, y: event.clientY - at.top }; };
    const byHand = () => { taken = true; stage.dispatchEvent(new CustomEvent("taken")); };

    stage.addEventListener("pointerdown", (event) => {
      if (event.button) return;
      fingers.set(event.pointerId, place(event));
      if (fingers.size === 1) { pressed = place(event); dragged = false; }
      stop();
    });
    addEventListener("pointermove", (event) => {
      const before = fingers.get(event.pointerId);
      if (!before) return;
      const here = place(event);
      if (!dragged && fingers.size === 1 && Math.hypot(here.x - pressed.x, here.y - pressed.y) < 5) return;
      if (!dragged) { dragged = true; stage.classList.add("held"); byHand(); }
      if (fingers.size === 2) {
        const [other] = [...fingers].filter(([id]) => id !== event.pointerId).map(([, at]) => at);
        const was = Math.hypot(before.x - other.x, before.y - other.y), is = Math.hypot(here.x - other.x, here.y - other.y);
        const mid = { x: (here.x + other.x) / 2, y: (here.y + other.y) / 2 };
        if (was > 0) zoom(is / was, mid, true);
        set({ x: now.x - (here.x - before.x) / 2 / now.k, y: now.y - (here.y - before.y) / 2 / now.k });
      } else set({ x: now.x - (here.x - before.x) / now.k, y: now.y - (here.y - before.y) / now.k });
      fingers.set(event.pointerId, here);
    });
    const release = (event) => { fingers.delete(event.pointerId); if (!fingers.size) stage.classList.remove("held"); };
    addEventListener("pointerup", release);
    addEventListener("pointercancel", release);
    // After a drag, the click at its end must not press a part.
    // Two clicks on one spot are a double-click. The first one may start a flight, so what lies
    // under the second one can be something else: the first target counts. On a phone the facts may
    // already cover that spot, so the whole page listens. It works for fingers too.
    addEventListener("click", (event) => {
      if (!stage.contains(event.target) && !(click1 && event.detail)) return;
      if (dragged) { dragged = false; click1 = null; event.stopPropagation(); event.preventDefault(); return; }
      const at = place(event), time = event.timeStamp;
      if (click1 && time - click1.time < 420 && Math.hypot(at.x - click1.at.x, at.y - click1.at.y) < 24) {
        const { target } = click1;
        click1 = null;
        event.stopPropagation(); event.preventDefault();
        twice(target);
      } else click1 = stage.contains(event.target) && { at, time, target: event.target };
    }, true);
    stage.addEventListener("wheel", (event) => {
      event.preventDefault();
      byHand();
      const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? 400 : 1;
      if (event.ctrlKey || event.metaKey) return zoom(Math.exp(-clamp(event.deltaY * unit, -60, 60) * 0.011), place(event), true);
      const [dx, dy] = event.shiftKey && !event.deltaX ? [event.deltaY, 0] : [event.deltaX, event.deltaY];
      stop();
      set({ x: now.x + (dx * unit) / now.k, y: now.y + (dy * unit) / now.k });
    }, { passive: false });

    // A run keeps its step in sight. Its bar can change the size of the stage while the camera is on its way.
    new ResizeObserver(() => { if (!svg) return; if (taken || resized()) draw(); else fit(true); }).observe(stage);

    return {
      use(next, box) { stop(); svg = next; home = box; level = null; taken = false; fit(true); },
      fit(quick) { taken = false; fit(quick); },
      see, zoom, go, draw, stop, byHand, part, get room() { return open(); },
      get now() { return { ...now }; }, get level() { return level; }, get home() { return home; }, get taken() { return taken; },
      set pace(ms) { pace = ms; }, get moving() { return Boolean(moving); },
      center(x, y) { stop(); byHand(); set({ x, y }); },
    };
  }

  return { create, flight, whole, all, first, aim, fly, level: levelOf };
})();
if (typeof module === "object") module.exports = Camera;
