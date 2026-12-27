/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The run as one thin line. Steps that go at the same time stand above each other, and the line parts and
 * meets again. People press arrows to add steps, and a step to change it. */
const Rail = (() => {
  "use strict";
  /** Where each step stands: its column, its lane, and how many lanes stand there. `steps` are from `Runs`. */
  function plan(steps) {
    const out = [];
    let at = 0;
    for (const split of groups(steps)) {
      if (split.length === 1) { at += 1; out.push({ step: split[0], col: at, lane: 0, of: 1 }); continue; }
      const ways = [...new Set(split.map((one) => one.way))], long = Math.max(...ways.map((way) => split.filter((one) => one.way === way).length));
      ways.forEach((way, lane) => split.filter((one) => one.way === way).forEach((step, n) => out.push({ step, col: at + n + 1, lane, of: ways.length })));
      at += long;
    }
    const order = new Map(steps.map((one, n) => [one, n]));
    return { spots: out.sort((a, b) => order.get(a.step) - order.get(b.step)), cols: at, lanes: Math.max(1, ...out.map((one) => one.of)) };
  }
  /** Steps of one split together, and every other step alone. */
  function groups(steps) {
    const out = [];
    for (const step of steps) { const before = out.at(-1); if (step.split !== null && step.split !== undefined && before?.[0].split === step.split) before.push(step); else out.push([step]); }
    return out;
  }
  /** The line through the steps, in columns and lanes. */
  function way({ spots, cols }, x, y, end) {
    let d = "";
    for (let col = 1; col < cols; col += 1) for (const a of spots.filter((one) => one.col === col)) for (const b of spots.filter((one) => one.col === col + 1)) {
      if (a.of > 1 && b.of > 1 && a.lane !== b.lane) continue;
      const [ax, ay, bx, by] = [x(a), y(a), x(b), y(b)], m = (ax + bx) / 2;
      d += ay === by ? `M${ax} ${ay}H${bx}` : `M${ax} ${ay}C${m} ${ay} ${m} ${by} ${bx} ${by}`;
    }
    for (const a of spots.filter((one) => one.col === cols)) { const m = (x(a) + end[0]) / 2; d += y(a) === end[1] ? `M${x(a)} ${y(a)}H${end[0]}` : `M${x(a)} ${y(a)}C${m} ${y(a)} ${m} ${end[1]} ${end[0]} ${end[1]}`; }
    return d;
  }

  function start(ed) {
    const { app, make, press, box } = ed, { say } = app, rail = make("section", { id: "edit-rail", attributes: { "aria-label": say("edit_steps") } });
    box.append(rail);
    /** A step as the data has it, and where it stands there. */
    const place = (n = ed.step) => ({ run: ed.runId, at: n });
    ed.rawStep = () => Runs.flat(ed.source.runs[ed.runId].steps)[ed.step].raw;
    const act = (name, more, n) => ed.do(name, more, { picked: { steps: [place(n)] }, keep: true });
    ed.stepping = { set: (fields) => act("step set", fields) };
    ed.dropStep = () => { const n = ed.step; ed.step = null; ed.opened = false; ed.do("remove", {}, { picked: { steps: [place(n)] } }); };
    ed.moveStep = (by) => {
      const raw = ed.rawStep(), out = Acts.run("step move", ed.data, ed.path, { steps: [place()] }, { by });
      if (act("step move", { by }) && out.picked.steps[0] && raw) { ed.step = out.picked.steps[0].at; show(); }
    };
    /** The next run of this level. After the last one comes an empty line, for a run that isn't there yet. */
    ed.nextRun = () => {
      const all = [...Object.keys(ed.source.runs || {}), ""];
      Object.assign(ed, { chosenRun: all[(all.indexOf(ed.runId || "") + 1) % all.length], step: null, opened: false, recording: false });
      ed.wear(); ed.reveal();
    };
    function show() { ed.draw(); ed.reveal(); }
    ed.goStep = (n) => { ed.step = n; if (n === null) ed.opened = false; ed.pick(); ed.tell(null); show(); };
    ed.walk = (by) => { const { steps, step } = ed; if (!steps.length) return; ed.goStep(step === null ? (by > 0 ? 0 : null) : step + by < 0 ? null : Math.min(steps.length - 1, step + by)); };
    /** A press on the drawing while the steps are open: add a step there, or find the one that is there. */
    ed.onStep = ({ id, link }, again) => {
      if (again && id && ed.part(id).inside) return ed.go([...ed.path, id]);
      const on = link || id;
      if (!on) return undefined;
      if (ed.recording) {
        const more = { run: ed.runId, after: ed.step === null ? undefined : ed.step, on, name: ed.runId ? undefined : say("edit_run", { n: Object.keys(ed.source.runs || {}).length + 1 }) }, out = Acts.run("step", ed.data, ed.path, {}, more);
        if (ed.do("step", more, { keep: true, picked: {} })) { ed.step = out.picked.steps[0].at; ed.chosenRun = out.picked.steps[0].run; }
        ed.wear();
        return ed.reveal();
      }
      const hits = ed.steps.map((one, n) => [one, n]).filter(([one]) => (link ? one.link === link : !one.link && one.needs.includes(id))).map(([, n]) => n);
      return hits.length ? ed.goStep(hits.find((n) => n > (ed.step ?? -1)) ?? hits[0]) : undefined;
    };

    ed.panes.push(() => {
      const open = ed.tool === "steps" && !(ed.mode.thin && ed.opened);
      rail.hidden = !open;
      if (!open) return;
      const { big, W, thin } = ed.mode, { steps, step } = ed, all = plan(steps), gap = big ? 46 : Math.max(26, Math.min(36, (Math.min(W - 320, 760) - 128) / (all.cols + 1))), apart = big ? 42 : 26, r = big ? 14 : 10, wide = (all.cols + 1) * gap, high = (all.lanes - 1) * apart + 2 * r + 12;
      const turn = (x) => (say.rtl ? wide - x : x), x = (one) => turn((one.col - 0.5) * gap), y = (one) => high / 2 + (one.of > 1 ? (one.lane - (one.of - 1) / 2) * apart : 0), end = [turn((all.cols + 0.5) * gap), high / 2];
      const at = (node, left, top) => { Object.assign(node.style, { left: `${left}px`, top: `${top}px` }); return node; };
      const track = make("div", { className: "track" }), svg = Wear.make("svg", { viewBox: `0 0 ${wide} ${high}`, width: wide, height: high, "aria-hidden": "true" });
      svg.append(Wear.make("path", { d: way(all, x, y, end), fill: "none", stroke: "var(--rim)", "stroke-width": 1.5 }));
      Object.assign(track.style, { width: `${wide}px`, height: `${high}px` });
      track.append(svg, ...all.spots.map((one, n) => at(press(`step-${n}`, one.step.number, null, () => ed.goStep(step === n ? null : n), { className: `stop${step === n ? " now" : ""}`, attributes: { "aria-label": say("step_n", { n: one.step.number, x: one.step.say || "" }), "aria-current": step === n ? "step" : undefined } }), x(one), y(one))),
        at(press("record", say("act_record"), ed.recording ? null : "more", () => { if (ed.recording) { ed.recording = false; return ed.draw(); } return ed.act("record"); }, { only: true, className: `stop add${ed.recording ? " live" : ""}`, pressed: ed.recording }), ...end));
      const one = step === null ? null : steps[step], name = ed.source.runs?.[ed.runId]?.name;
      const words = ed.recording ? [make("span", { className: "line", textContent: say("edit_hint_next") }), press("finish", say("edit_finish"), null, () => { ed.recording = false; ed.draw(); }, { className: "words" })]
        : one ? [press("say", one.say || say("edit_say"), null, () => { ed.opened = !ed.opened; ed.sheet = "low"; show(); }, { className: "line", attributes: { "aria-expanded": String(ed.opened) } }), one.takes && make("small", { textContent: ed.rawStep().takes || "" })]
          : [ed.runId ? ed.field("run", say("edit_run_name"), name || ed.runId, (now) => (now ? ed.do("run", { run: ed.runId, name: now }, { keep: true }) : ed.draw()), { className: "line strong" }) : make("span", { className: "line strong", textContent: say("edit_no_steps") }), steps.length ? make("small", { textContent: say("n_steps", { n: steps.length }) }) : null, Object.keys(ed.source.runs || {}).length ? press("next-run", say("edit_next_run"), "twice", ed.nextRun, { only: true }) : null];
      ed.put(rail, make("div", { className: "slide" }, track),
        make("div", { className: "foot" }, press("step-back", say("back_why"), "up", () => ed.walk(-1), { only: true, off: step === null }), make("div", { className: "said" }, ...words), press("step-on", say("next_why"), "ahead", () => ed.walk(1), { only: true, off: !steps.length || step === steps.length - 1 }), thin ? press("steps-close", say("close"), "close", () => ed.use("select"), { only: true }) : null));
      // The open step stays in sight, and so does the place for the next one.
      const slide = rail.querySelector(".slide"), stop = rail.querySelector(ed.recording ? ".add" : ".now");
      if (stop && slide.scrollWidth > slide.clientWidth) slide.scrollLeft = stop.offsetLeft - slide.clientWidth / 2;
    });
  }

  return { start, plan, way };
})();
if (typeof module === "object") module.exports = Rail;
