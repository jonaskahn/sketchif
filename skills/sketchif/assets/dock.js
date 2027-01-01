/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The dock at the bottom. People make its tiles smaller or larger with the handle at its end, by dragging
 * it up and down or with the arrow keys. A double press goes back to the middle size. The size is kept in
 * this browser. */
const Dock = (() => {
  "use strict";
  const SMALL = 36, MIDDLE = 48, LARGE = 68, SHELF = "sketchif dock";
  const fit = (n) => Math.max(SMALL, Math.min(LARGE, Math.round(Number(n)) || MIDDLE));
  let size = MIDDLE;

  function handle(label) {
    const node = Object.assign(document.createElement("div"), { className: "dock-size", tabIndex: 0 });
    for (const [name, value] of Object.entries({ role: "slider", "aria-label": label, "aria-orientation": "vertical", "aria-valuemin": SMALL, "aria-valuemax": LARGE, "aria-valuenow": size, "data-hint": label })) node.setAttribute(name, value);
    return node;
  }

  function set(n, keep = true) {
    size = fit(n);
    document.documentElement.style.setProperty("--dock-tile", `${size}px`);
    for (const node of document.querySelectorAll(".dock-size")) node.setAttribute("aria-valuenow", size);
    if (keep) try { localStorage.setItem(SHELF, String(size)); } catch { /* then it stays until the page closes */ }
  }

  function start(label) {
    let kept = MIDDLE;
    try { kept = localStorage.getItem(SHELF) || MIDDLE; } catch { /* the middle size */ }
    set(kept, false);
    const bar = document.getElementById("run"), line = bar?.querySelector(".line-one");
    if (line) {
      line.querySelector(".dock-size")?.remove();
      line.append(handle(label));
      // A tile shows no word, so each one keeps its name for the label above it.
      const names = () => { for (const button of line.querySelectorAll("button, summary")) button.dataset.name = button.querySelector(".word")?.textContent || ""; };
      names();
      new MutationObserver(names).observe(line, { childList: true, subtree: true });
    }
    const on = (event) => event.target.closest?.(".dock-size");
    addEventListener("pointerdown", (event) => {
      if (!on(event) || event.button) return;
      event.preventDefault(); event.stopPropagation();
      const from = size, y = event.clientY;
      const move = (now) => set(from + (y - now.clientY) / 2);
      const end = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", end); removeEventListener("pointercancel", end); };
      addEventListener("pointermove", move); addEventListener("pointerup", end); addEventListener("pointercancel", end);
    }, true);
    addEventListener("dblclick", (event) => { if (on(event)) set(MIDDLE); }, true);
    // Before the keys of the drawing and of the editor: an arrow on the handle only changes the size.
    addEventListener("keydown", (event) => {
      if (!on(event)) return;
      const to = { ArrowUp: size + 4, ArrowRight: size + 4, ArrowDown: size - 4, ArrowLeft: size - 4, Home: SMALL, End: LARGE }[event.key];
      if (to === undefined) return;
      event.preventDefault(); event.stopImmediatePropagation(); set(to);
    }, true);
  }

  return { start, handle, set, SMALL, MIDDLE, LARGE };
})();
if (typeof module === "object") module.exports = Dock;
