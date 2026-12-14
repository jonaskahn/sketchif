/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A run as a video file. The film is worked out frame by frame, so it never skips one, also on a
 * slow computer. Nothing leaves the browser. */
const Film = (() => {
  "use strict";
  const RATE = 30, FADE = 0.2, FIRST = 1.8, END = 2;
  /** `w` and `h` are the size of a screen on which the words look normal. */
  const SHAPES = { wide: { w: 1280, h: 720, sharp: 1.5 }, square: { w: 760, h: 760, sharp: 27 / 19 }, tall: { w: 540, h: 960, sharp: 2 } };

  /* ---------- an MP4 file: boxes inside boxes ---------- */
  const u8 = (...n) => n, u16 = (...n) => n.flatMap((v) => [(v >>> 8) & 255, v & 255]), u32 = (...n) => n.flatMap((v) => [(v >>> 24) & 255, (v >>> 16) & 255, (v >>> 8) & 255, v & 255]);
  const letters = (text) => [...text].map((one) => one.charCodeAt(0));
  const box = (name, ...inside) => { const all = inside.flat(); return [...u32(all.length + 8), ...letters(name), ...all]; };
  const FLAT = u32(0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000);

  /** `chunks` are H.264 pictures in the order in which they are decoded. */
  function mp4({ chunks, w, h, about, colours }) {
    const tick = 20, scale = RATE * tick, long = chunks.length * tick;
    // Some encoders send pictures in another order than people see them. Then each one says how far it moves.
    const early = Math.max(0, ...chunks.map((one, i) => i - one.frame)), moved = chunks.some((one, i) => one.frame !== i);
    const CODES = { bt709: 1, bt470bg: 5, smpte170m: 6, "iec61966-2-1": 13, rgb: 0 };
    const paint = colours?.matrix ? box("colr", letters("nclx"), u16(CODES[colours.primaries] ?? 2, CODES[colours.transfer] ?? 2, CODES[colours.matrix] ?? 2), u8(colours.fullRange ? 128 : 0)) : [];
    const head = box("ftyp", letters("isom"), u32(512), letters("isomiso2avc1mp41"));
    const moov = (start) => box("moov",
      box("mvhd", u32(0, 0, 0, scale, long, 0x10000), u16(0x100, 0), u32(0, 0), FLAT, u32(0, 0, 0, 0, 0, 0, 2)),
      box("trak",
        box("tkhd", u32(3, 0, 0, 1, 0, long, 0, 0, 0, 0), FLAT, u32(w * 65536, h * 65536)),
        moved ? box("edts", box("elst", u32(0, 1, long, early * tick, 0x10000))) : [],
        box("mdia", box("mdhd", u32(0, 0, 0, scale, long), u16(0x55c4, 0)), box("hdlr", u32(0, 0), letters("vide"), u32(0, 0, 0), letters("run"), u8(0)),
          box("minf", box("vmhd", u32(1, 0, 0)), box("dinf", box("dref", u32(0, 1), box("url ", u32(1)))),
            box("stbl",
              box("stsd", u32(0, 1), box("avc1", u32(0), u16(0, 1), u32(0, 0, 0, 0), u16(w, h), u32(0x480000, 0x480000, 0), u16(1), new Array(32).fill(0), u16(24, 0xffff), box("avcC", [...about]), paint)),
              box("stts", u32(0, 1, chunks.length, tick)),
              moved ? box("ctts", u32(0, chunks.length), chunks.flatMap((one, i) => u32(1, (one.frame - i + early) * tick))) : [],
              box("stss", u32(0, chunks.filter((one) => one.key).length), chunks.flatMap((one, i) => (one.key ? u32(i + 1) : []))),
              box("stsc", u32(0, 1, 1, chunks.length, 1)),
              box("stsz", u32(0, 0, chunks.length), chunks.flatMap((one) => u32(one.data.length))),
              box("stco", u32(0, 1, start)))))));
    const top = moov(moov(0).length + head.length + 8), size = chunks.reduce((sum, one) => sum + one.data.length, 8);
    return new Blob([new Uint8Array([...head, ...top, ...u32(size), ...letters("mdat")]), ...chunks.map((one) => one.data)], { type: "video/mp4" });
  }

  /* ---------- two ways to write a file ---------- */
  async function encoder(w, h) {
    if (typeof VideoEncoder === "undefined") return null;
    for (const codec of ["avc1.640028", "avc1.4d0028", "avc1.42002a"]) {
      const config = { codec, width: w, height: h, framerate: RATE, bitrate: 6e6, avc: { format: "avc" } };
      try { if ((await VideoEncoder.isConfigSupported(config)).supported) return config; } catch { /* ask for the next one */ }
    }
    return null;
  }
  // A message comes back at once, also when people look at another tab. A timer would wait there.
  const rest = () => new Promise((done) => { const { port1, port2 } = new MessageChannel(); port1.onmessage = () => { port1.close(); done(); }; port2.postMessage(0); });

  async function quick(config, canvas, count, draw, { signal, told }) {
    const chunks = [];
    let about = null, colours = null, wrong = null, since = performance.now();
    const writer = new VideoEncoder({
      output(chunk, more) {
        if (more?.decoderConfig?.description) { const from = more.decoderConfig.description; about = new Uint8Array(from.buffer ? from.buffer.slice(from.byteOffset, from.byteOffset + from.byteLength) : from.slice(0)); colours = more.decoderConfig.colorSpace; }
        const data = new Uint8Array(chunk.byteLength); chunk.copyTo(data);
        chunks.push({ data, key: chunk.type === "key", frame: Math.round((chunk.timestamp * RATE) / 1e6) });
      },
      error(error) { wrong = error; },
    });
    try {
      writer.configure(config);
      for (let n = 0; n < count; n += 1) {
        draw(n);
        const frame = new VideoFrame(canvas, { timestamp: Math.round((n * 1e6) / RATE), duration: Math.round(1e6 / RATE) });
        writer.encode(frame, { keyFrame: n % (RATE * 3) === 0 });
        frame.close();
        while (writer.encodeQueueSize > 6 && !wrong) await new Promise((done) => setTimeout(done, 4));
        if (performance.now() - since > 30) { told(n / count); await rest(); since = performance.now(); }
        signal.throwIfAborted();
        if (wrong) throw wrong;
      }
      await writer.flush();
      if (wrong) throw wrong;
    } finally { if (writer.state !== "closed") writer.close(); }
    if (!about || chunks.length !== count) throw new Error("no video");
    return { blob: mp4({ chunks, w: canvas.width, h: canvas.height, about, colours }), ending: "mp4" };
  }

  /** Older browsers only film what happens now, so this takes as long as the run. */
  async function slow(canvas, count, draw, { signal, told }) {
    const type = typeof MediaRecorder !== "undefined" && canvas.captureStream && ["video/mp4;codecs=avc1.640028", "video/mp4", "video/webm;codecs=vp9", "video/webm"].find((one) => MediaRecorder.isTypeSupported(one));
    if (!type) throw Object.assign(new Error("no video"), { code: "cant_film" });
    draw(0);
    const stream = canvas.captureStream(RATE), writer = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 6e6 }), parts = [];
    writer.ondataavailable = (event) => { if (event.data.size) parts.push(event.data); };
    const ended = new Promise((done, fail) => { writer.onstop = done; writer.onerror = (event) => fail(event.error || new Error("no video")); });
    writer.start(1000);
    try {
      const start = performance.now();
      for (let n = 0; n < count - 1;) {
        await new Promise((done) => setTimeout(done, 1000 / RATE / 2));
        signal.throwIfAborted();
        const next = Math.min(count - 1, Math.floor(((performance.now() - start) / 1000) * RATE));
        if (next !== n) { n = next; draw(n); told(n / count); }
      }
    } finally { if (writer.state !== "inactive") writer.stop(); stream.getTracks().forEach((track) => track.stop()); }
    await ended;
    return { blob: new Blob(parts, { type: type.split(";")[0] }), ending: type.includes("mp4") ? "mp4" : "webm" };
  }

  /* ---------- the plan: what each frame shows ---------- */
  const part = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));

  /** `stage` moves the drawing on the page. This happens in one go, so nobody sees it. A smaller
   *  drawing is a scene of its own: the film flies into its box, shows its run and comes out. */
  function plan({ stage, first, free, names, pace, follow, snap }) {
    const frames = [], marks = [];
    let clock = 0, top = -1;
    const span = (long, each) => { const from = clock; clock += long; for (let n = frames.length; n / RATE < clock - 1e-6; n += 1) each(n / RATE, n / RATE - from); };
    const near = (scene, more) => { const key = `${scene.id} ${Object.values(more).join(" ")}`; snap(key, scene, more); return key; };

    function play(scene, into) {
      const { home, kind, run } = scene, low = { x: home.x + home.w / 2, y: home.y + home.h / 2, k: Math.min(Camera.whole(home, free), 1.5) };
      let now = follow ? Camera.first(home, free, kind) : low, flight = null, picture = null, before = null, since = -1;
      const fly = (to, at) => { flight = to && { at, ...Camera.fly(now, to, free.w, pace) }; };
      const see = (state, more = {}) => {
        const level = Camera.level(now.k, kind, names);
        // Names of far parts keep one size on the screen, so they need a new picture for each zoom.
        const k = level === "far" ? Math.exp(Math.round(Math.log(now.k) / 0.06) * 0.06) : 1;
        return near(scene, { state, level, k: Number(k.toFixed(3)), ...more });
      };
      const add = (state, dots, at) => {
        if (flight) { now = flight.where((at - flight.at) * 1000); if ((at - flight.at) * 1000 >= flight.long) flight = null; }
        const key = see(state);
        if (key !== picture) { before = picture; picture = key; since = at; }
        const mix = before && at - since < FADE ? (at - since) / FADE : 1, sheets = [{ scene, key, now, alpha: 1 }];
        frames.push({ sheets: mix < 1 ? [{ scene, key: before, now, alpha: 1 }, { scene, key, now, alpha: mix }] : sheets, now, dots, mark: marks.length - 1, step: top });
      };
      /** In at the start, and out at the end. Both drawings are seen from one point, as on the page. */
      const cross = (way) => {
        const { outer, box, view, key, open } = into, pair = Inside.lens(box, home), goal = pair.outer(now), from = way === "in" ? view : goal, to = way === "in" ? goal : view;
        const flown = Camera.fly(from, to, free.w, 950), long = Math.max(0.62, flown.long / 1000), mine = see(way, { bare: true });
        span(long, (at, t) => {
          const seen = flown.where(flown.long * (t / long)), depth = way === "in" ? t / long : 1 - t / long;
          frames.push({ sheets: [{ scene: outer, key: open, now: seen, alpha: 1 - part(depth, 0.5, 0.92) }, ...(depth < 0.36 ? [{ scene: outer, key, now: seen, alpha: 1 - part(depth, 0.12, 0.36) }] : []), { scene, key: mine, now: pair.inner(seen), alpha: part(depth, 0.3, 0.75), bare: true }],
            now: seen, dots: [], mark: marks.length - 1, step: top });
        });
      };

      run.pose(-1); marks.push({ say: run.name, real: into ? "" : run.question });
      if (into) cross("in");
      span(into ? 0.7 : FIRST, (at) => add(-1, [], at));
      for (let i = 0; i <= run.last; i += 1) {
        if (!into) top = i;
        const goal = run.pose(i), long = run.seconds[i], inside = run.inside(i);
        if (follow && goal) fly(Camera.aim(goal.box, goal.how, now, free), clock);
        if (inside.length) {
          marks.push(run.words(i, true));
          // People read the step, and the view gets there, before the film flies on.
          span(Math.max(1.2, 0.5 + Runs.wordsIn(marks.at(-1).say) / 4.5, flight ? flight.long / 1000 : 0), (at) => add(i, [], at));
          if (flight) { now = flight.where(flight.long); flight = null; }
          const mark = marks.length - 1;
          for (const one of inside) {
            const box = run.box(one), key = see(i), open = see(i, { open: one.part }), small = stage.open(one);
            play(small, { outer: scene, box, view: now, key, open, mark });
            stage.back(scene); run.pose(i); picture = null;
            span(0.35, (at) => add(i, [], at));
          }
          if (!run.more(i)) { marks.push(run.words(i)); span(0.3, (at) => add(i, [], at)); continue; }
        }
        marks.push(run.words(i));
        span(long, (at, t) => {
          const found = run.where(i, t, long);
          run.pose(i, found?.state);
          add(`${i} ${found?.mark || 0}`, found?.dots || [], at);
        });
      }
      run.pose(run.last, null);
      if (into) { span(run.stops ? 2 : 0.6, (at) => add("end", [], at)); marks.push(marks[into.mark]); cross("out"); return; }
      const rested = (run.where(run.last, run.seconds[run.last], run.seconds[run.last])?.dots || []).map((dot) => ({ ...dot, ring: null }));
      if (follow) fly(low, clock + 0.25);
      const long = frames.length;
      span(END, (at) => add("end", rested, at));
      for (const frame of frames.slice(long)) frame.end = true;
    }
    play(first, null);
    // One piece for each step of the big run, as wide as the step is long, with everything inside it.
    const pieces = Array.from({ length: first.run.last + 1 }, () => 0);
    for (const frame of frames) if (frame.step >= 0 && !frame.end) { pieces[frame.step] += 1; frame.nth = pieces[frame.step]; }
    for (const frame of frames) frame.part = frame.end ? 1 : frame.step < 0 ? 0 : (frame.nth - 1) / pieces[frame.step];
    return { frames, marks, pieces };
  }

  /* ---------- drawing ---------- */
  /** Words in lines that fit. The last line ends with dots when there is no room left. */
  function lines(pen, text, room, most) {
    const out = [""];
    for (const [word, space] of Lines.pieces(text)) {
      const next = `${out.at(-1)}${space}${word}`.trim();
      if (pen.measureText(next).width <= room || !out.at(-1)) out[out.length - 1] = next;
      else if (out.length < most) out.push(word);
      else { out[out.length - 1] = `${out.at(-1)}…`; break; }
    }
    return out;
  }

  const load = (text) => new Promise((done, fail) => {
    const image = new Image(), url = URL.createObjectURL(new Blob([text], { type: "image/svg+xml" }));
    image.onload = () => done({ image, url }); image.onerror = () => { URL.revokeObjectURL(url); fail(new Error("no picture")); };
    image.src = url;
  });

  /** The owner's logo as a picture, or null when the drawing has a sign of its own. */
  async function signOf(logo) {
    if (!logo) return null;
    const own = Object.assign(new Image(), { src: logo });
    await own.decode();
    return own;
  }

  /**
   * Make the video. `stage` moves the drawing and opens the smaller ones, `snap` gives the
   * pictures, `c` are the colours and `look` is the theme. `canvas` shows the film while it is made.
   */
  async function make({ canvas, shape, follow, stage, size, names, pace, snap, look, c, title, logo, credit, bar, big, signal, told, slowly }) {
    const { w, h, sharp } = SHAPES[shape], tall = shape === "tall", top = 60, foot = tall ? 184 : 134;
    const free = { w: w - 24, h: h - top - foot - 24 }, pictures = new Map();
    canvas.width = Math.round((w * sharp) / 2) * 2; canvas.height = Math.round((h * sharp) / 2) * 2;
    let made;
    try { made = plan({ stage, first: stage.first(), free, names, pace, follow, snap: (key, scene, more) => { if (!pictures.has(key)) pictures.set(key, snap(scene, more)); } }); } finally { stage.done(); }
    // A tall film has no room for a name beside the title. It gets one under it when the place changes.
    const { frames, marks, pieces } = made, two = tall && frames.some(({ sheets }) => sheets.at(-1).scene.path !== frames[0].sheets[0].scene.path), total = pieces.reduce((sum, n) => sum + n, 0) || 1;
    const pen = canvas.getContext("2d", { alpha: false }), base = Object.assign(document.createElement("canvas"), { width: canvas.width, height: canvas.height }), under = base.getContext("2d", { alpha: false });
    const urls = [];
    try {
      await Promise.all([...pictures].map(async ([key, texts]) => {
        const all = await Promise.all(texts.map((text) => text && load(text)));
        all.forEach((one) => one && urls.push(one.url));
        pictures.set(key, all.map((one) => one?.image));
      }));
      // Fonts inside a picture need a moment, as for a PNG.
      await new Promise((done) => setTimeout(done, 200));
      signal.throwIfAborted();
      const own = await signOf(logo);
      const rider = await Rider.ready(look.rider);
      const band = bar ? { back: c.ink, ink: c.page, quiet: c.pale } : { back: c.page, ink: c.ink, quiet: c.quiet };
      const middle = { x: w / 2, y: top + 12 + free.h / 2 };
      let last = "";

      const sheet = ({ scene: { area, top: first }, key, now, alpha, bare }) => {
        if (alpha <= 0) return;
        const [body, heads] = pictures.get(key), at = (down = 0) => under.setTransform(sharp * now.k, 0, 0, sharp * now.k, sharp * (middle.x - now.x * now.k), sharp * (middle.y - (now.y - down) * now.k));
        under.globalAlpha = alpha;
        if (bare) { under.setTransform(sharp, 0, 0, sharp, 0, 0); under.fillStyle = c.page; under.fillRect(0, top, w, h - top - foot); }
        at(); under.drawImage(body, area.x, area.y, area.w, area.h);
        if (heads) { at(Math.max(0, now.y - (free.h / 2 + 12) / now.k - first)); under.drawImage(heads, area.x, area.y, area.w, area.h); }
        under.globalAlpha = 1;
      };
      // In a language from right to left, words begin at the right, and everything stands in the mirror.
      const START = say.rtl ? "right" : "left", END = say.rtl ? "left" : "right", at = (x, wide = 0) => (say.rtl ? w - x - wide : x);
      for (const one of [pen, under]) one.direction = say.rtl ? "rtl" : "ltr";
      const frame = (name) => {
        under.setTransform(sharp, 0, 0, sharp, 0, 0);
        under.fillStyle = band.back; under.fillRect(0, 0, w, top);
        under.fillStyle = c.page; under.fillRect(0, h - foot, w, foot);
        under.fillStyle = c.rim; if (!bar) under.fillRect(0, top - 1.5, w, 1.5); under.fillRect(0, h - foot, w, 1.5);
        const flip = bar ? { ink: "page", page: "ink" } : {};
        if (own) { const k = Math.min(38 / own.naturalWidth, 38 / own.naturalHeight); under.drawImage(own, at(39) - own.naturalWidth * k / 2, 30 - own.naturalHeight * k / 2, own.naturalWidth * k, own.naturalHeight * k); }
        else for (const [colour, d, wide] of look.sign) {
          under.save(); under.translate(at(20, 38), 11); under.scale(38 / 48, 38 / 48);
          under.fillStyle = under.strokeStyle = c[flip[colour] || colour] || band.ink; under.lineWidth = wide || 0; under.lineCap = under.lineJoin = "round";
          if (wide) under.stroke(new Path2D(d)); else under.fill(new Path2D(d));
          under.restore();
        }
        under.textBaseline = "alphabetic";
        if (credit) { under.font = `400 10px ${look.font.text}`; under.fillStyle = c.quiet; under.textAlign = END; under.fillText(credit, at(w - 12), h - 6); }
        under.textAlign = START;
        under.fillStyle = band.ink; under.font = `700 ${two ? 18 : 21}px ${look.font.title}`;
        const room = w - 72 - 20, one = lines(under, title, tall ? room : room * 0.6, 1)[0];
        under.fillText(one, at(72), two ? 28 : 37);
        if (two) { under.font = `400 14px ${look.font.text}`; under.fillStyle = band.quiet; under.fillText(lines(under, name, room, 1)[0], at(72), 48); }
        if (!tall) { const far = 72 + under.measureText(one).width + 28; under.font = `400 16px ${look.font.text}`; under.fillStyle = band.quiet; under.textAlign = END; under.fillText(lines(under, name, w - 20 - far, 1)[0], at(w - 20), 37); }
      };
      const words = (mark) => {
        const { say, real, rows: ways, number = "" } = marks[mark], size = 25 * Math.min(big, tall ? 1 : 1.12);
        under.setTransform(sharp, 0, 0, sharp, 0, 0);
        under.textAlign = START; under.fillStyle = c.ink; under.font = `700 ${size}px ${look.font.text}`;
        let left = 20;
        const small = (y) => { under.font = `400 16px ${look.font.text}`; under.fillStyle = c.quiet; lines(under, real, w - left - 20, tall ? 2 : 1).forEach((row, i) => under.fillText(row, at(left), y + i * 21)); };
        if (ways) {
          // Several ways at the same time: a line for each of them, with its number.
          const beside = ways.length > (tall ? 5 : 3) ? 2 : 1, rows = Math.ceil(ways.length / beside), high = Math.min(26, (foot - 58) / rows), room = (w - 40) / beside;
          ways.forEach((one, n) => {
            const x = 20 + room * Math.floor(n / rows), y = h - foot + 14 + high * (n % rows);
            under.fillStyle = c.signal; under.beginPath(); under.roundRect(at(x, 34), y, 34, high - 4, (high - 4) / 2); under.fill();
            under.textAlign = "center"; under.fillStyle = c.on; under.font = `700 ${high * 0.52}px ${look.font.text}`; under.fillText(one.number, at(x + 17), y + high * 0.6);
            under.textAlign = START; under.fillStyle = c.ink; under.font = `700 ${high * 0.65}px ${look.font.text}`; under.fillText(lines(under, one.say, room - 56, 1)[0], at(x + 42), y + high * 0.65);
          });
          return small(h - foot + 14 + high * rows + 16);
        }
        if (number) {
          const wide = Math.max(38, under.measureText(number).width + 18);
          under.fillStyle = c.signal; under.beginPath(); under.roundRect(at(20, wide), h - foot + 16, wide, 38, 19); under.fill();
          under.fillStyle = c.on; under.textAlign = "center"; under.fillText(number, at(20 + wide / 2), h - foot + 35 + size * 0.36);
          under.textAlign = START; left += wide + 14;
        }
        under.fillStyle = c.ink;
        const rows = lines(under, say, w - left - 20, tall ? 3 : 2), low = h - foot + 35 + size * (0.36 + (rows.length - 1) * 1.2) + 29;
        rows.forEach((row, i) => under.fillText(row, at(left), h - foot + 35 + size * (0.36 + i * 1.2)));
        small(low);
      };

      const draw = (n) => {
        const { sheets, now, dots, step, part, mark } = frames[n], same = `${mark} ${sheets.map((one) => `${one.key} ${one.alpha}`).join()} ${now.x} ${now.y} ${now.k}`;
        if (same !== last) {
          under.setTransform(sharp, 0, 0, sharp, 0, 0); under.fillStyle = c.page; under.fillRect(0, 0, w, h);
          sheets.forEach(sheet);
          frame(sheets.at(-1).scene.name); words(mark);
          last = same;
        }
        pen.setTransform(1, 0, 0, 1, 0, 0); pen.drawImage(base, 0, 0);
        pen.setTransform(sharp, 0, 0, sharp, 0, 0);
        // One piece for each step, as wide as the step is long.
        const gap = 4, wide = w - 40 - gap * (pieces.length - 1), y = h - 17;
        let x = 20;
        for (let i = 0; i < pieces.length; i += 1) {
          const long = (wide * pieces[i]) / total, done = i < step ? 1 : i === step ? part : 0;
          pen.globalAlpha = 0.25; pen.fillStyle = c.ink; pen.beginPath(); pen.roundRect(at(x, long), y, long, 6, 3); pen.fill(); pen.globalAlpha = 1;
          if (done > 0) { pen.fillStyle = c.signal; pen.beginPath(); pen.roundRect(at(x, Math.max(6, long * done)), y, Math.max(6, long * done), 6, 3); pen.fill(); }
          x += long + gap;
        }
        pen.save();
        pen.beginPath(); pen.rect(0, top, w, h - top - foot); pen.clip();
        for (const dot of dots) point(dot, now);
        pen.restore();
      };
      const point = (dot, now) => {
        pen.save();
        pen.translate(middle.x + (dot.at.x - now.x) * now.k, middle.y + (dot.at.y - now.y) * now.k);
        // Far away the boxes are small, so the point is too, or else it covers their words.
        const near = size * Math.min(1, Math.max(0.5, now.k / 0.6));
        pen.scale(near, near);
        if (dot.ring !== null || dot.waits) { pen.globalAlpha = dot.ring === null ? 0.7 : 1 - dot.ring; pen.strokeStyle = c.signal; pen.lineWidth = 2; pen.beginPath(); pen.arc(0, 0, dot.ring === null ? 13 : 10 + 12 * dot.ring, 0, 7); pen.stroke(); }
        pen.globalAlpha = dot.clear * (dot.empty ? 0.5 : 1);
        pen.rotate(((look.rider.turn ? dot.turn : 0) * Math.PI) / 180);
        Rider.paint(pen, rider, c);
        pen.restore();
      };
      const config = slowly ? null : await encoder(canvas.width, canvas.height), how = { signal, told };
      let file = null;
      if (config) { try { file = await quick(config, canvas, frames.length, draw, how); } catch (error) { if (signal.aborted) throw error; last = ""; } }
      file ||= await slow(canvas, frames.length, draw, how);
      return { ...file, seconds: frames.length / RATE, w: canvas.width, h: canvas.height };
    } finally { urls.forEach((url) => URL.revokeObjectURL(url)); }
  }

  return { make, plan, mp4, signOf, SHAPES };
})();
if (typeof module === "object") module.exports = Film;
