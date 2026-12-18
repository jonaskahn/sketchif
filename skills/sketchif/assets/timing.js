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
    // One speed for the page, or the times that somebody gave to the steps. Steps without one of
    // their own then keep the last speed.
    const speeds = [...$("speeds").children], mine = (source) => Object.values(source.runs || {}).some((run) => run.seconds || Runs.flat(run.steps).some(({ raw }) => raw.seconds));
    const every = () => [app.data, ...Object.values(app.data.inner || {})];
    let speed = Runs.SPEEDS[app.data.speed] ? app.data.speed : "medium", manual = every().some(mine);
    hooks.speed = () => ({ own: manual, speed });
    function choose(next) {
      manual = next === "manual";
      if (!manual) speed = next;
      app.drawing.repace(); show();
    }
    for (const button of speeds) button.addEventListener("click", () => choose(button.dataset.speed));
    /** What a saved file needs to play as people see it now. */
    app.asPlayed = (data) => {
      const next = structuredClone(data);
      delete next.speed;
      if (speed !== "medium") next.speed = speed;
      delete next.inside;
      if (app.places.size > 1 && app.dives() !== "ask") next.inside = app.dives();
      if (!manual) for (const one of [next, ...Object.values(next.inner || {})]) for (const run of Object.values(one.runs || {})) { delete run.seconds; for (const { raw } of Runs.flat(run.steps)) delete raw.seconds; }
      return next;
    };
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
      $("kind-why").textContent = kind === "real" ? say.sentences([say("d_real"), origin]) : say("d_motion");
      for (const button of speeds) button.setAttribute("aria-pressed", String(button.dataset.speed === (manual ? "manual" : speed)));
      document.body.classList.toggle("manual", manual);
      const name = say(`sp_${speed}`);
      $("speed-why").textContent = manual ? say("sp_own", { x: name }) : every().some(mine) ? say("sp_wait") : "";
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
      if ("seconds" in one) manual = true;
      show();
    };
    $("put-back").addEventListener("click", () => {
      changes = kept.get(id0).changes = {};
      const old = app.drawing.about(), all = app.whole(), at = app.camera.now;
      app.source.runs = structuredClone(own.runs); app.retimed?.(id0, app.source.runs);
      if (!every().some(mine)) manual = false;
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
