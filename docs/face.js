const COLORS = {neutral: "#8b8378", happy: "#f2a51e", sad: "#3c6fd6", angry: "#d93a2b", fear: "#7a4bc0"};

// smile: mouth corners up or down. shiver: a wave in the mouth.
// lid: +1 is a closed eye like a bowl, -1 an arch. peek: a small pupil under the arch. slant: outer eye corners down.
// brow: how much of it is drawn. inner, outer: its two ends, up is positive.
const CALM = {smile: 0, width: 1, shiver: 0, lid: .7, peek: 0, slant: 0, lift: 0, brow: 0, inner: 0, outer: 0, tilt: 0};
const POSES = {
  blank: CALM,
  neutral: {...CALM, lid: .22},
  happy: {...CALM, smile: 1, width: 1.22, lid: -1, lift: 1, tilt: -4},
  sad: {...CALM, smile: -.75, width: .85, lid: .7, slant: .55, lift: -2, brow: 1, inner: 9, outer: -5, tilt: 6},
  angry: {...CALM, smile: -.4, width: .9, lid: .12, slant: -.55, brow: 1, inner: -9, outer: 5},
  fear: {...CALM, smile: -.15, width: .8, shiver: 1, lid: -.95, peek: 1, slant: .2, lift: 3, brow: 1, inner: 13, outer: 3, tilt: 2}
};

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const ease = (dt, seconds) => 1 - Math.exp(-dt / seconds);

// ---- listening -------------------------------------------------------------------
const wired = new WeakMap();
let context;

// The element keeps its own sound until the browser lets the context run, so it can never go silent
async function wire(audio) {
  context ??= new AudioContext();
  if (navigator.audioSession) navigator.audioSession.type = "playback";
  await context.resume();
  if (wired.has(audio)) return;
  const analyser = new AnalyserNode(context, {fftSize: 1024, smoothingTimeConstant: 0});
  wired.set(audio, analyser);
  const source = context.createMediaElementSource(audio);
  source.connect(analyser);
  source.connect(context.destination);
}

// Everything is measured against the clip's own peak and average, so a shouted clip and a soft clip move the line alike
function createEar(rate, size) {
  const sum = (bins, from, to) => { let s = 1e-12; for (let i = Math.round(from * size / rate); i <= to * size / rate; i++) s += 10 ** (bins[i] / 10); return s; };
  const average = start => { let mean = start, n = 8; return v => { n = Math.min(n + 1, 90); mean += (v - mean) / n; return v - mean; }; };
  const openness = average(-.3), brightness = average(-1.2);
  let peak = 1e-4;
  return (bins, dt) => {
    const power = sum(bins, 150, 4000);
    peak = Math.max(power, peak * Math.exp(-dt / 3));
    const loud = clamp((Math.sqrt(power / peak) - .09) / .6);
    if (!loud) return {loud, jaw: 0, wide: 0};
    const vowel = openness(Math.log10(sum(bins, 560, 1100) / sum(bins, 180, 480)));
    const bright = brightness(Math.log10(sum(bins, 1700, 3200) / sum(bins, 500, 1200)));
    return {loud, jaw: loud ** .8 * clamp(.6 + vowel * .55, .15, 1), wide: loud * clamp(bright, -1, 1)};
  };
}

// ---- drawing ---------------------------------------------------------------------
// A brush stroke: a smooth line through [x, y, thickness] points, returned as a filled shape
function brush(points) {
  const last = points.length - 1, line = [points[0]], gap = (a, b) => Math.sqrt(Math.hypot(b[0] - a[0], b[1] - a[1])) || 1;
  for (let i = 0; i < last; i++) {
    const [a, b, c, d] = [points[Math.max(i - 1, 0)], points[i], points[i + 1], points[Math.min(i + 2, last)]];
    const before = gap(a, b), here = gap(b, c), after = gap(c, d), steps = Math.max(2, Math.ceil(here * here / 3));
    for (let n = 1; n <= steps; n++) {
      const t = n / steps;
      line.push([0, 1, 2].map(k => {
        const step = c[k] - b[k];
        const go = step + here * ((b[k] - a[k]) / before - (c[k] - a[k]) / (before + here)), stop = step + here * ((d[k] - c[k]) / after - (d[k] - b[k]) / (here + after));
        return b[k] + t * (go + t * (3 * step - 2 * go - stop + t * (go + stop - 2 * step)));
      }));
    }
  }
  const left = [], right = [], end = i => (line.at(i)[2] / 2).toFixed(1);
  line.forEach(([x, y, w], i) => {
    const p = line[Math.max(i - 1, 0)], n = line[Math.min(i + 1, line.length - 1)], l = Math.hypot(n[0] - p[0], n[1] - p[1]) || 1;
    const dx = (p[1] - n[1]) / l * w / 2, dy = (n[0] - p[0]) / l * w / 2;
    left.push(`${(x + dx).toFixed(1)} ${(y + dy).toFixed(1)}`);
    right.unshift(`${(x - dx).toFixed(1)} ${(y - dy).toFixed(1)}`);
  });
  return `M${left.join("L")}A${end(-1)} ${end(-1)} 0 0 0 ${right.join("L")}A${end(0)} ${end(0)} 0 0 0 ${left[0]}Z`;
}

const INK = 5, MOUTH = 46, IN = "in", OUT = "out";
const ACROSS = [-1, -.866, -.5, 0, .5, .866, 1];
// The more the mouth opens the rounder it gets, so an open mouth never looks like a grin
const lip = (s, open, side) => ACROSS.map(t => {
  const bow = 1 - t * t;
  return [t * 25 * s.width * (1 - .38 * open), MOUTH + 12 * s.smile * (bow - .5) + 2.2 * s.shiver * (1 - open) * Math.cos(t * 2 * Math.PI) + side * 12 * open * Math.sqrt(bow), INK * (.7 + .3 * bow)];
});
const eye = (s, side) => ACROSS.map(t => {
  const bow = 1 - t * t;
  return [side * 36 + t * 16, -14 - s.lift + 9 * s.lid * (bow - .5) + side * t * 7 * s.slant, INK * (.45 + .55 * bow)];
});
const pupil = (s, side) => [[side * 36 - .5, -8 - s.lift, 6.5 * s.peek], [side * 36 + .5, -8 - s.lift, 6.5 * s.peek]];
const brow = (s, side) => [0, .35, .7, 1].map(t => {
  const reach = t * s.brow;
  return [side * (16 + 38 * reach), -36 - s.lift - s.inner * (1 - reach) - s.outer * reach - 14 * reach * (1 - reach), INK * s.brow * (1 - .6 * t)];
});
const NOSE = [[3, -4, 1.5], [7, 11, 4], [3, 20, 4.5], [-6, 20, 2]];

// IN and OUT are where the ribbon runs into the head and out of it. The line loops once around it.
const JOIN = [[-62, 103], [62, 103]];
const strokes = (s, open) => [
  [IN, [0, 97, 5], ...Array.from({length: 13}, (_, i) => {
    const a = .55 + i / 12 * (2 * Math.PI - 1.1);
    return [84 * Math.sin(a) * (1 - .03 * Math.cos(a)), 96 * Math.cos(a), 4 + 3.5 * ((1 - Math.cos(a - .35)) / 2) ** 2];
  }), [0, 97, 5], OUT],
  ...[lip(s, open, -1), lip(s, open, 1), NOSE, ...[-1, 1].flatMap(side => [brow(s, side), eye(s, side), pupil(s, side)])]
    .map(stroke => stroke.map(([x, y, w]) => [x * 1.1, y * 1.1 + 3, w * 1.05]))
];

// ---- the interface ---------------------------------------------------------------
export function createFace(container) {
  const pace = ".7s cubic-bezier(.2,.8,.2,1)", calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  container.insertAdjacentHTML("beforeend", `<svg aria-hidden="true" style="display:block;width:100%;height:100%"><path style="transition:fill ${pace},opacity ${pace}"/><path fill="currentColor"/></svg>`);
  const svg = container.lastElementChild, [ribbon, ink] = svg.children;

  const players = new Map(), now = {...CALM}, voice = {loud: 0, jaw: 0, wide: 0}, past = new Float32Array(200);
  let mood = "blank", half = 300, clock = 0, last = 0, beat = 0, swell = 0, frame, seen = false, blinkAt = 2;

  function draw() {
    const since = clock - blinkAt;
    if (since > .3) blinkAt = clock + 2.6 + Math.random() * 3.4;
    const blink = since > 0 ? Math.sin(clamp(since / .3) * Math.PI) : 0;
    const s = {...now, lid: now.lid + blink * .35, lift: now.lift - blink * 1.5, width: now.width * (1 + .16 * voice.wide)};
    const open = voice.jaw, turn = now.tilt * Math.PI / 180;
    const lean = ([x, y, w]) => {
      const a = turn * smooth(150, 80, Math.abs(x)), c = Math.cos(a), n = Math.sin(a);
      return [x * c - y * n, x * n + y * c, w];
    };
    // The sound leaves the mouth and travels out along the line; the wide ribbon behind it follows more calmly
    const tail = (side, [from, y], sway, width) => {
      const list = [];
      for (let d = 0; d < half - Math.abs(from) + 40; d += 9) {
        const curve = -smooth(0, 220, d) * (30 + 18 * Math.sin(d / 70 + side) + 4 * Math.sin(d / 40 + clock * .5));
        const heard = past[Math.min(Math.round(d / 4), past.length - 1)] * smooth(0, 70, d);
        list.push([from + side * d, y + curve + sway * heard * Math.sin(d / 17 - clock * 14), width ? width * smooth(0, Math.min(230, half * .8), d) : INK]);
      }
      return list;
    };
    const into = tail(-1, JOIN[0], 13).reverse(), out = tail(1, JOIN[1], 13);
    ribbon.setAttribute("d", brush(tail(-1, JOIN[0], 5, 46)) + brush(tail(1, JOIN[1], 5, 46)));
    ink.setAttribute("d", strokes(s, open).map(stroke => brush(stroke.flatMap(p => p === IN ? into : p === OUT ? out : [lean(p)]))).join(""));
  }

  function listen(dt) {
    const heard = {loud: 0, jaw: 0, wide: 0};
    for (const [audio, p] of players) {
      const analyser = wired.get(audio);
      if (!analyser || audio.paused) continue;
      p.bins ??= new Float32Array(analyser.frequencyBinCount);
      p.ear ??= createEar(context.sampleRate, analyser.fftSize);
      analyser.getFloatFrequencyData(p.bins);
      Object.assign(heard, p.ear(p.bins, dt));
    }
    for (const k in voice) voice[k] += (heard[k] - voice[k]) * ease(dt, heard[k] > voice[k] ? .035 : .075);
  }

  function tick(time) {
    frame = requestAnimationFrame(tick);
    const dt = Math.min((time - last) / 1000, .05), step = ease(dt, mood === "blank" ? .13 : .26);
    last = time;
    clock += dt;
    listen(dt);
    for (const k in now) now[k] += (POSES[mood][k] - now[k]) * step;
    swell += (voice.loud - swell) * ease(dt, .1);
    for (beat += dt; beat > 1 / 60; beat -= 1 / 60) { past.copyWithin(1, 0); past[0] = swell; }
    draw();
  }

  const run = () => {
    cancelAnimationFrame(frame);
    if (seen && !calm) { last = performance.now(); frame = requestAnimationFrame(tick); }
  };
  const size = new ResizeObserver(() => {
    const w = container.clientWidth || 1, h = container.clientHeight || 1, unit = Math.min(h / 236, w / 280);
    half = w / unit / 2;
    svg.setAttribute("viewBox", `${-half} ${-h / unit / 2} ${half * 2} ${h / unit}`);
    draw();
  });
  const sight = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; run(); });
  size.observe(container);
  sight.observe(container);

  function show(name) {
    mood = name;
    ribbon.style.fill = COLORS[name] ?? "currentColor";
    ribbon.style.opacity = COLORS[name] ? 1 : .1;
    if (calm) { Object.assign(now, POSES[name]); draw(); }
  }

  show(mood);
  return {
    attach(audio) {
      const p = {};
      players.set(audio, p);
      audio.addEventListener("play", () => {
        if (calm) { voice.jaw = .45; draw(); } else { p.ear = null; wire(audio); }
      });
      audio.addEventListener("pause", () => {
        if (calm) { voice.jaw = 0; draw(); }
      });
    },
    feeling: show,
    blank: () => show("blank")
  };
}
