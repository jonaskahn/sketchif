/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Every button of the frame has a sign and a word. The signs are lines on a 24 by 24 grid, all of
 * one weight, and they take the colour of their button. */
const Buttons = (() => {
  "use strict";
  const RING = "M12 4a8 8 0 1 0 0 16a8 8 0 0 0 0-16z";
  const SIGNS = {
    map: "M4 6l5-2 6 2 5-2v14l-5 2-6-2-5 2z M9 4v14 M15 6v14",
    steps: "M5 4v16 M19 4v16 M5 9h11 M13 6l3 3-3 3 M19 16h-11 M11 13l-3 3 3 3",
    lanes: "M3 5h18v14h-18z M3 12h18 M7 8.5h5 M12 15.5h5",
    process: "M2 12h3 M5 8.5h6v7h-6z M11 12h2.5 M17.5 8l4 4-4 4-4-4z M17.5 8v-3.5 M17.5 16v3.5",
    plan: "M4 4v16 M8 7h7 M11 12h6 M15 17h5",
    days: "M4 5h16v15h-16z M4 9.5h16 M12 14.7h.01", weeks: "M4 5h16v15h-16z M4 9.5h16 M7.5 14.7h9", months: "M4 5h16v15h-16z M4 9.5h16 M7.5 13h9 M7.5 16.5h9",
    day: "M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8z M12 2v2.5 M12 19.5v2.5 M2 12h2.5 M19.5 12h2.5 M5 5l1.7 1.7 M17.3 17.3l1.7 1.7 M19 5l-1.7 1.7 M6.7 17.3l-1.7 1.7",
    night: "M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10z",
    show: "M3 5h18v12h-18z M12 17v4 M8 21h8 M10.5 8.5v5l4-2.5z",
    theme: "M8 3a5 5 0 1 0 0 10a5 5 0 0 0 0-10z M12.5 12.5h8v8h-8z M16 4.5h4.5 M4 20.5l3.5-4.5",
    export: "M12 15V4 M7.5 8.5L12 4l4.5 4.5 M5 12v8h14v-8",
    close: "M6 6l12 12 M18 6l-12 12",
    play: "M8 5l11 7-11 7z", pause: "M8.5 5v14 M15.5 5v14", stop: "M6 6h12v12h-12z",
    back: "M18 6l-8 6 8 6z M6 6v12", next: "M6 6l8 6-8 6z M18 6v12",
    clock: `${RING} M12 8v4.5l3 2`,
    motion: "M3 16c5 0 4-9 9-9s4 6 8 6 M17 10l3 3-3 3",
    // A dial. The needle goes round from Slow to Fastest.
    slow: "M3.5 16.5a8.5 8.5 0 0 1 17 0 M12 16.5L5.2 14.8", medium: "M3.5 16.5a8.5 8.5 0 0 1 17 0 M12 16.5L7.7 11.0", fast: "M3.5 16.5a8.5 8.5 0 0 1 17 0 M12 16.5L12.0 9.5", faster: "M3.5 16.5a8.5 8.5 0 0 1 17 0 M12 16.5L16.3 11.0", fastest: "M3.5 16.5a8.5 8.5 0 0 1 17 0 M12 16.5L18.8 14.8",
    pencil: "M5 19l1-4.5L16 4.5l3.5 3.5L9.5 18z M13.5 7l3.5 3.5",
    together: "M4 8h14 M15 5l3 3-3 3 M4 16h14 M15 13l3 3-3 3", alone: "M3 7h7 M7.5 4.5L10 7 7.5 9.5 M13 17h7 M17.5 14.5L20 17l-2.5 2.5 M12 9.5v5",
    enter: "M11 4h9v16h-9 M3 12h11 M10.5 8.5L14 12l-3.5 3.5", leave: "M13 4h-9v16h9 M21 12h-11 M17.5 8.5L21 12l-3.5 3.5",
    pass: "M3 14a9 8 0 0 1 17 0 M20.5 9v5h-5 M9 15h5v5h-5z",
    globe: `${RING} M4 12h16 M12 4c3.5 3 3.5 13 0 16c-3.5-3-3.5-13 0-16`,
    power: "M12 3v9 M7 6.5a8 8 0 1 0 10 0", undo: "M5 4v5h5 M5.5 9a7.5 7.5 0 1 1-1 5", save: "M5 12.5l4.5 4.5L19 7",
    to: "M4 12h15 M13 6l6 6-6 6", from: "M20 12h-15 M11 6l-6 6 6 6", link: "M9 12h6 M10 8h-2a4 4 0 0 0 0 8h2 M14 8h2a4 4 0 0 1 0 8h-2",
    less: "M5 12h14", more: "M5 12h14 M12 5v14", fit: "M4 9v-5h5 M20 9v-5h-5 M4 15v5h5 M20 15v5h-5",
    aim: "M12 6a6 6 0 1 0 0 12a6 6 0 0 0 0-12z M12 2v4 M12 18v4 M2 12h4 M18 12h4",
    picture: "M4 5h16v14h-16z M4 16l5-5 4 4 3-3 4 4 M15.5 9h.01", vector: "M4 4h5v5h-5z M15 15h5v5h-5z M9 6.5h2.5a6 6 0 0 1 6 6v2.5",
    video: "M3 7h12v10h-12z M15 11l6-3.5v9l-6-3.5z", chart: "M9 3h6v5h-6z M3 16h6v5h-6z M15 16h6v5h-6z M12 8v4 M6 16v-4h12v4",
    data: "M9 4c-3 0-3 2-3 4s0 4-3 4c3 0 3 2 3 4s0 4 3 4 M15 4c3 0 3 2 3 4s0 4 3 4c-3 0-3 2-3 4s0 4-3 4", copy: "M9 9h11v11h-11z M15 9v-5h-11v11h5",
    info: `${RING} M12 11.5v4 M12 8.5h.01`, inside: "M4 4h16v16h-16z M9 9h6v6h-6z",
    route: "M4 18c6 0 3-12 9-12h7 M17 3l3 3-3 3", person: "M12 4a4 4 0 1 0 0 8a4 4 0 0 0 0-8z M4.5 20c.8-4 3.8-6 7.5-6s6.7 2 7.5 6", screen: "M3 5h18v12h-18z M12 17v4 M8 21h8", drop: "M12 4c3.5 4.5 6 7 6 10a6 6 0 0 1-12 0c0-3 2.5-5.5 6-10z", part: "M4 7h16v10h-16z M7.5 12h.01 M11 12h6",
  };
  /** These point to where people read on, so they turn with the language. */
  const AHEAD = ["steps", "process", "plan", "back", "next", "enter", "leave", "pass", "to", "from", "together", "alone", "route", "motion"];
  /** The sign alone. It says nothing to a screen reader, because the word does. */
  function sign(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS(svg.namespaceURI, "path");
    svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("class", AHEAD.includes(name) ? "sym ahead" : "sym"); svg.setAttribute("aria-hidden", "true");
    path.setAttribute("d", SIGNS[name]); svg.append(path);
    return svg;
  }
  /** Give a button its word and its sign. A second call changes them in place. */
  function set(button, words, name) {
    button.replaceChildren(sign(name), ...(words ? [Object.assign(document.createElement("span"), { className: "word", textContent: say.whole(words) })] : []));
    return button;
  }
  /** The buttons that the page was made with: `data-icon` has the name of the sign. */
  const dress = (root = document) => { for (const button of root.querySelectorAll(":is(button, summary)[data-icon]")) set(button, button.textContent.trim(), button.dataset.icon); };
  return { SIGNS, sign, set, dress };
})();
if (typeof module === "object") module.exports = Buttons;
