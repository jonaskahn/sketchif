/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Timing: while it is open, every line shows its time, and people can change it there. */
const Timing = (() => {
  "use strict";
  /** The data with the reader's own times on top. `undefined` takes a time away. */
  function withTimes(source, changes) {
    const next = structuredClone(source);
    for (const [id, steps] of Object.entries(changes)) {
      const flat = Runs.flat(next.runs[id].steps);
      for (const [i, one] of Object.entries(steps)) {
        const at = i === "whole" ? next.runs[id] : flat[i].raw;
        for (const [key, value] of Object.entries(one)) { if (value === undefined) delete at[key]; else at[key] = value; }
      }
    }
    return next;
  }

  function start(app) {
    const { $, say, hooks } = app, box = $("timing"), buttons = [...$("kinds").children], kept = new Map();
    let own = null, changes = {}, id0 = null, kind = "real";
    // Every drawing keeps its own changes.
    app.timingOf = (id) => {
      if (!kept.has(id)) kept.set(id, { own: structuredClone(app.source), changes: {} });
      ({ own, changes } = kept.get(id)); id0 = id;
    };
    app.timingOf(null);
    const whole = Controls.number($("whole"));
    whole.call(say("less"), say("more"), say("whole"));

    const origin = !own.times ? "" : own.times.trim().toLowerCase() === "made up" ? say("times_made") : say("times_from", { x: own.times });
    function show() {
      for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.kind === kind));
      $("kind-why").textContent = kind === "real" ? `${say("d_real")} ${origin}`.trim() : say("d_motion");
      $("put-back").hidden = !Object.keys(changes).length;
    }
    for (const button of buttons) button.addEventListener("click", () => { kind = button.dataset.kind; show(); app.drawing.times(kind); });
    box.addEventListener("toggle", () => app.keeping(() => {
      if (box.open) app.closeCard?.();
      app.side = box.open ? 292 : 0;
      show();
      app.drawing.times(hooks.timing());
      // On a phone the whole map is too small for its times, so people begin close to one step.
      if (box.open && app.narrow.matches && app.camera.now.k < 0.6) {
        if (app.drawing.about().index < 0) app.drawing.go(0);
        app.camera.byHand();
        app.showStep();
      }
    }));
    addEventListener("keydown", (event) => { if (event.key === "Escape" && $("pen").hidden && !document.querySelector("dialog[open]")) box.open = false; });

    hooks.timing = () => (box.open ? kind : null);
    hooks.changed = () => Object.keys(changes).length > 0;
    hooks.timed = (id, i, one) => {
      const steps = (changes[id] ??= {});
      steps[i] = { ...steps[i], ...one };
      app.source.runs = withTimes(own, changes).runs;
      app.retimed?.(id0, app.source.runs);
      show();
    };
    $("put-back").addEventListener("click", () => {
      changes = kept.get(id0).changes = {};
      const old = app.drawing.about(), all = app.whole(), at = app.camera.now;
      app.source.runs = structuredClone(own.runs); app.retimed?.(id0, app.source.runs);
      app.open(app.source, old);
      if (all) app.camera.fit(true); else { app.camera.byHand(); app.camera.go(at, true); }
      show();
      buttons.find((button) => button.dataset.kind === kind).focus();
    });
    show();
  }

  return { start, withTimes };
})();
if (typeof module === "object") module.exports = Timing;
