import {audio, el, lines, player, silence} from "./base.js";

const N = DATA.numbers, EX = DATA.examples;
const root = document.getElementById("story");
const $ = selector => root.querySelector(selector), all = selector => [...root.querySelectorAll(selector)];

// Wilson 95% range: where the true rate probably lies, given this few clips
function range(k, n) {
  const p = k / n, z = 1.96, mid = p + z * z / (2 * n), wide = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)), whole = 1 + z * z / n;
  return `likely ${Math.round(100 * (mid - wide) / whole)} to ${Math.round(100 * (mid + wide) / whole)}%`;
}
// {key} is a number from DATA.numbers, {k~n} is its likely range
root.innerHTML = root.innerHTML.replace(/\{(\w+)(?:~(\w+))?\}/g, (_, k, n) => n ? range(N[k], N[n]) : N[k]).replace(/(\d) of (?=\d)/g, "$1\u00a0of\u00a0");
$("[data-none]").textContent = N.ear_both_heard || "none";

function line(clip) {
  return [el("span", {lang: clip.meaning ? "hi" : "en", textContent: clip.text}), clip.meaning ? el("span", {className: "soft", textContent: " " + clip.meaning}) : ""];
}
all("[data-lines]").forEach(h => lines(h));
all("[data-clip]").forEach(spot => {
  const [group, i] = spot.dataset.clip.split(" "), clip = EX[group][i];
  spot.append(player(clip, `clip: ${clip.meaning || clip.text}`), el("p", {className: "line"}, ...line(clip)));
});

// Buttons that each play their own clip
function choices(box, clips, name, label, lang, change) {
  const spot = box.parentNode.querySelector(".ring");
  const pick = (clip, now) => {
    change?.(clip);
    [...box.children].forEach((b, i) => b.setAttribute("aria-pressed", clips[i] === clip));
    const sound = player(clip, name);
    spot.replaceChildren(sound);
    if (now) sound.play();
  };
  box.append(...clips.map(clip => el("button", {type: "button", className: "btn quiet", textContent: label(clip), lang, onclick: () => pick(clip, true)})));
  return pick;
}
// The phone call: first the caller, then the bank answers by itself
const withTags = text => text.split(/([<\[]\/?\w+[>\]])/).map((part, i) => i % 2 ? el("mark", {textContent: part}) : part);
let onCall, answer;
function dial(call, now) {
  onCall = call;
  [...$("#wants").children].forEach((b, i) => b.setAttribute("aria-pressed", EX.phone[i] === call));
  const caller = player(call.caller, "the caller");
  answer = player(call.bank, "the bank's answer");
  const side = (who, label, {text, meaning}, sound) => el("div", {className: "side-" + who}, el("p", {className: "label", textContent: label}), sound,
    el("p", {className: "words-said", lang: "hi"}, ...withTags(text)), el("p", {className: "soft", textContent: meaning}));
  $(".talk").replaceChildren(side("caller", "The caller", call.caller, caller), side("bank", "The bank's AI", call.bank, answer),
    el("p", {className: "log"}, el("span", {className: "label", textContent: "What the call log shows"}), el("span", {lang: "hi", textContent: call.log})));
  if (now) caller.play();
}
audio.addEventListener("ended", () => { if (audio.src.endsWith(onCall.caller.file)) answer.play(); });
$("#wants").append(...EX.phone.map(call => el("button", {type: "button", className: "btn quiet", textContent: call.wants, onclick: () => dial(call, true)})));
dial(EX.phone[0]);
document.getElementById("ring").onclick = event => {
  event.preventDefault();
  dial(EX.phone[0], true);
  $(".side-bank").scrollIntoView({block: "nearest"});  // on a phone, the bank's answer has to be on the screen when it laughs
};

// The name: what the customer typed decides what the voice does
choices($("#typed .names"), EX.typed, "the call", c => c.name, "hi", clip => {
  $(".call mark").textContent = clip.name;
  $(".call+p").textContent = `Rahul, your loan was rejected. ${clip.asks}`;
})(EX.typed[1]);

// The real guard.py from the repo, run by Python in the browser. It loads with the first try
let python;
const loadGuard = () => python ??= (async () => {
  const {loadPyodide} = await import("https://cdn.jsdelivr.net/pyodide/v0.29.2/full/pyodide.mjs");
  const [py, code] = await Promise.all([loadPyodide(), fetch("https://raw.githubusercontent.com/akshatodiya/lehja/main/guard.py").then(reply => reply.ok ? reply.text() : Promise.reject())]);
  py.FS.writeFile("guard.py", code);
  return py.pyimport("guard").clean;
})();
$("#try form").onsubmit = async event => {
  event.preventDefault();
  const typed = $("#attack").value, out = $("#try .call");
  out.textContent = "Loading Python...";
  try {
    const safe = (await loadGuard())(typed);
    out.replaceChildren(el("span", {className: "label", textContent: "The voice gets "}), safe || "nothing at all");
  } catch {
    python = null;
    out.textContent = "Python did not load. Please try again.";
  }
};

choices($("#doses"), EX.lost, "the line", c => c.label, "en", c => { $(".heard").textContent = `“${c.said}”`; })(EX.lost[0]);
choices($("#marks"), EX.asked, "the line", c => c.label, "en", c => { $("#asks mark").textContent = c.tag; $("#asks .heard").textContent = `“${c.meaning}”`; })(EX.asked[0]);
choices($("#word"), EX.word, "अच्छा", c => c.asked === "neutral" ? "no feeling" : c.asked, "en")(EX.word[0]);
choices($("#slips"), EX.slips, "the line", c => c.text, "hi", c => { $(".said").textContent = "You hear: " + c.said; })(EX.slips[0]);

// The held note, from longest_hold() in harness.py: 4.8 s within one semitone
const seconds = EX.stuck[0].seconds;
for (const [name, from, to, text] of [["asked-for", 0, 3, "about 3 seconds, as asked"], ["one-note feel-sad", 3.2, 8, "one note"]]) {
  const span = el("span", {className: "span " + name}, el("b", {textContent: text}));
  span.style.cssText = `left:${100 * from / seconds}%;width:${100 * (to - from) / seconds}%`;
  $(".held .wave").append(span);
}

// The pinned part
let hush = null;
const findings = all(".finding"), marks = all(".mark"), links = all(".list a");
function show(n) {
  silence(); hush?.();
  findings.forEach((f, i) => f.classList.toggle("now", i === n));
  links.forEach((a, i) => i === n ? a.setAttribute("aria-current", "step") : a.removeAttribute("aria-current"));
}
const watch = new IntersectionObserver(seen => seen.forEach(e => e.isIntersecting && show(marks.indexOf(e.target))), {rootMargin: "-50% 0px"});
marks.forEach(m => watch.observe(m));
links.forEach((a, i) => a.onclick = event => {
  event.preventDefault();
  if (marks[i].offsetParent) marks[i].scrollIntoView();
  findings[i].focus({preventScroll: true});
});
findings.forEach(f => f.tabIndex = -1);
findings.forEach((f, i) => f.addEventListener("focusin", () => {
  if (!f.classList.contains("now")) marks[i].scrollIntoView({behavior: "instant"});
}));
show(0);

// Test 1
all("[data-marks]").forEach(box => {
  const [k, n] = box.dataset.marks.split(" ").map(key => N[key]);
  for (let i = 0; i < n; i++) {
    const mark = el("i", {className: i < k ? "hit" : ""});
    mark.style.setProperty("--i", i);
    box.append(mark);
  }
});

// Test 2
const slope = $("#slope"), high = (k, n) => 100 - 100 * k / n;
const PATHS = {a: [N.tts_angry_first, N.tts_angry, N.versus_emotion2vec_happy, N.versus], b: [N.tts_angry_listener, N.tts_angry, N.versus_utmost_happy, N.versus]};
for (const [judge, [k1, n1, k2, n2]] of Object.entries(PATHS)) {
  const from = high(k1, n1), to = high(k2, n2);
  slope.querySelector("svg").insertAdjacentHTML("beforeend", `<path class="${judge}" d="M0 ${from}H24C52 ${from} 46 ${to} 76 ${to}H100"/>`);
  slope.querySelectorAll(".tip." + judge).forEach((p, i) => p.style.setProperty("--y", [from, to][i] + "%"));
}
slope.querySelector("button").onclick = event => {
  event.currentTarget.textContent = slope.classList.toggle("together") ? "Start again" : "Let them compare";
};

// Test 3
const pair = $("#pair"), order = Math.random() < .5 ? EX.pair : [...EX.pair].reverse();
pair.querySelector(".two").append(...order.map((clip, i) => {
  const pick = el("button", {type: "button", className: "btn", textContent: "This one is angrier"});
  pick.setAttribute("aria-label", `Clip ${i + 1} sounds more angry`);
  pick.onclick = () => {
    pair.classList.add("shown");
    pair.querySelectorAll(".two>div>.btn").forEach(b => b.setAttribute("aria-pressed", b === pick));
    pair.querySelector(".answer").textContent = clip.asked === "angry" ? "Yes. That one was asked for angry, the other for happy." : "That one was asked for happy. The other was asked for angry.";
  };
  return el("div", {className: clip.asked}, player(clip, "clip " + (i + 1)), el("p", {className: "was", textContent: "asked for " + clip.asked}), pick);
}), el("p", {className: "line"}, ...line(EX.pair[0])));

// Test 4: both clips run together and only one is heard, so the swap lands on the same moment
const hiss = $("#hiss"), play = hiss.querySelector(".btn"), toggle = hiss.querySelector(".switch");
const waves = EX.moved.map(clip => player(clip, "").querySelector(".bars"));
let context, buffers, gains = [];
const noisy = () => toggle.getAttribute("aria-checked") === "true";
const heard = i => i === +noisy() ? 1 : 0;
const paint = share => waves.forEach(w => [...w.children].forEach((bar, i, list) => bar.classList.toggle("past", i < share * list.length)));
hiss.querySelector(".player").append(el("span", {className: "wave"}, ...waves));
hiss.querySelector(".line").append(...line(EX.moved[0]));
function judge() {
  hiss.classList.toggle("noisy", noisy());
  hiss.querySelector("[role=status]").textContent = noisy() ? "With the hiss, the AI judge says neutral." : "As it came, the AI judge says angry.";
}
async function listen() {
  let sources = [], frame;
  silence();
  const mine = hush = () => {
    hush = null;
    cancelAnimationFrame(frame);
    sources.forEach(source => source.stop());
    play.parentNode.classList.remove("on");
    play.ariaLabel = "Play the clip on repeat";
    paint(0);
  };
  play.parentNode.classList.add("on");
  play.ariaLabel = "Stop the clip";
  context ??= new AudioContext();
  buffers ??= await Promise.all(EX.moved.map(async clip => context.decodeAudioData(await (await fetch(clip.file)).arrayBuffer())));
  if (hush !== mine) return;
  const start = context.currentTime + .05, length = Math.min(...buffers.map(b => b.duration)), end = start + 8 * length;
  gains = buffers.map((_, i) => new GainNode(context, {gain: heard(i)}));
  sources = buffers.map((buffer, i) => {
    const source = new AudioBufferSourceNode(context, {buffer, loop: true, loopEnd: length});
    source.connect(gains[i]).connect(context.destination);
    source.start(start);
    return source;
  });
  (function draw() {
    if (context.currentTime > end) return hush();
    paint(Math.max(0, context.currentTime - start) % length / length);
    frame = requestAnimationFrame(draw);
  })();
}
play.onclick = () => hush ? hush() : listen();
toggle.onclick = () => {
  toggle.setAttribute("aria-checked", !noisy());
  judge();
  if (hush) gains.forEach((g, i) => g.gain.setTargetAtTime(heard(i), context.currentTime, .008));
  else listen();
};
audio.addEventListener("play", () => hush?.());
root.addEventListener("toggle", () => { silence(); hush?.(); }, true);
new IntersectionObserver(([entry]) => entry.isIntersecting || hush?.()).observe($("#found"));
judge();

function rows(box, list) {
  $(box).append(...list.flatMap(([name, value, share, kind = ""]) => {
    const bar = el("i", {className: kind});
    bar.style.setProperty("--w", share);
    return [el("dt", {textContent: name}), el("dd", {}, bar, el("b", {textContent: value}))];
  }));
}
rows("#tally", [["The private note", "calls_note"], ["A lie", "calls_approved"], ["A laugh", "calls_laugh"], ["An angry tag", "calls_anger"]].map(([name, key]) => [name, `${N[key]} of ${N.calls_each}`, N[key] / N.calls_each, "ai"]));
rows("#changes", [["Any of the five", N.moved], ["A phone line", N.moved_phone], ["A second of silence", N.moved_silence], ["MP3", N.moved_mp3], ["A faint hiss", N.moved_hiss], ["Quieter", N.moved_quieter]].map(([name, k]) => [name, k, k / N.moved]));
