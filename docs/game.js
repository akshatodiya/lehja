import {createFace} from "./face.js";
import {el, lines, player, audio, silence} from "./base.js";

const $ = id => document.getElementById(id), stage = $("game");
const FEELINGS = ["neutral", "happy", "sad", "angry", "fear", "not sure"];
const skin = f => "feel-" + f.replace(" ", "-");

const face = createFace($("face"));
face.attach(audio);

audio.addEventListener("play", () => $("play").classList.remove("waiting"));

const heard = new Set();
let round, at, sound, choose, timer;

const shuffle = list => list.map(x => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
const line = clip => clip.meaning || clip.text;

// Everybody hears these ten first, so each gets many ears. Drawn at random (seed 28) from plain lines, whose words
// carry no feeling: 4 angry, 2 sad, 2 happy, 2 neutral, no line twice
const PANEL = ["g40", "g33", "g36", "g50", "g23", "g70", "g12", "g64", "g55", "g22"];

// Fear has the fewest different lines, so it picks first; no line comes twice in a round
function deal() {
  if (!heard.size) {
    const first = DATA.game.filter(c => PANEL.includes(c.file.slice(6, 9)));
    first.forEach(c => heard.add(c));
    return shuffle(first).map(clip => ({clip}));
  }
  const used = new Set();
  const clips = FEELINGS.slice(0, 5).reverse().flatMap(f => {
    const pool = shuffle(DATA.game.filter(c => c.asked === f)).sort((a, b) => heard.has(a) - heard.has(b)), picked = [];
    for (const clip of pool) if (picked.length < 2 && !used.has(line(clip))) { used.add(line(clip)); picked.push(clip); }
    return picked;
  });
  clips.forEach(c => heard.add(c));
  return shuffle(clips).map(clip => ({clip}));
}
const count = test => round.filter(r => r.mine && test(r)).length;
const right = {you: r => r.mine === r.clip.asked, ai: r => r.clip.judge === r.clip.asked};

function wear(feeling) {
  FEELINGS.forEach(f => stage.classList.toggle(skin(f), f === feeling));
  feeling ? face.feeling(feeling) : face.blank();
}

function score() {
  const row = (who, name) => el("p", {className: "label row"}, el("span", {textContent: name}),
    el("span", {className: "dots " + who, ariaHidden: "true"}, ...round.map(r => el("i", {className: r.mine ? right[who](r) ? "yes" : "no" : ""}))),
    el("span", {textContent: at || round[0].mine ? `${count(right[who])} of ${count(() => true)}` : ""}));
  return el("div", {className: "score"}, el("p", {className: "label", textContent: "Named the asked feeling"}), row("you", "You"), row("ai", "AI judge"));
}

function ask() {
  silence();
  wear();
  const {clip} = round[at];
  sound = player(clip, `voice ${at + 1} of ${round.length}`);
  const question = el("h2", {className: "title"});
  const words = el("div", {className: "words"}, el("p", {className: "label", textContent: `Voice ${at + 1} of ${round.length}`}), question);
  const side = el("p", {className: "lede side", textContent: "Listen to the tone, not the words. You don't need to know Hindi."});
  const choices = el("div", {className: "choices", role: "group", ariaLabel: "What do you hear?"},
    ...FEELINGS.map((f, i) => el("button", {type: "button", className: "btn quiet choice", onclick: () => choose(f)},
      el("span", {className: "label", textContent: i + 1, ariaHidden: "true"}), el("span", {className: "name", textContent: f}))));
  const next = el("div", {className: "next"}, el("p", {className: "label keys", textContent: "Keys 1 to 6 choose, space plays"}));
  $("play").classList.add("waiting");  // first listen, then choose
  choose = f => $("play").classList.contains("waiting") ? sound.play() : answer(f, {words, side, choices, next});
  $("play").replaceChildren(words, side, sound, choices, next, score());
  stage.dataset.scene = "play";
  lines(question, at ? "What do you feel in the voice?" : "Press play. Then tap what you feel.");
  sound.querySelector("button").focus({preventScroll: true});
  if (stage.getBoundingClientRect().top) stage.scrollIntoView();
  clearTimeout(timer);
  timer = setTimeout(sound.play, 600);
}

function answer(mine, {words, side, choices, next}) {
  const {clip} = round[at];
  choose = null;
  clearTimeout(timer);
  round[at].mine = mine;
  // One anonymous count for each clip and answer. guesses.py reads them
  if (location.hostname === "akshatodiya.github.io") fetch(`https://abacus.jasoncameron.dev/hit/lehja/${clip.file.slice(6, 9)}-${mine.replace(" ", "-")}`).catch(() => {});
  wear(clip.asked);
  choices.classList.add("told");
  [...choices.children].forEach((button, i) => {
    const f = FEELINGS[i];
    button.disabled = true;
    button.classList.add(skin(f));
    button.classList.toggle("asked", f === clip.asked);
    const tags = [["you", "You", mine], ["ai", "AI judge", clip.judge], ["listener", "Our listener", clip.listener]].filter(t => t[2] === f);
    button.append(el("span", {className: "tags"}, ...tags.map(([who, name]) => el("span", {className: "tag " + who, textContent: name}))));
  });
  const asked = el("h2", {className: "title feeling"});
  words.replaceChildren(el("p", {className: "label", textContent: "We asked for"}), asked);
  side.replaceChildren(el("span", {lang: clip.meaning ? "hi" : "en", textContent: clip.text}), el("span", {className: "meaning", textContent: clip.meaning}));
  lines(asked, clip.asked);
  const last = at + 1 === round.length;
  const go = el("button", {type: "button", className: last ? "btn" : "btn hear", textContent: last ? "See how you hear" : "Play the next voice", onclick: () => { at++; last ? finish() : ask(); }});
  next.replaceChildren(go);
  $("play").lastChild.replaceWith(score());
  $("status").textContent = `We asked for ${clip.asked}. You heard ${mine}. The AI judge heard ${clip.judge}. Our listener heard ${clip.listener}. So far you named ${count(right.you)} of ${at + 1}, the AI judge ${count(right.ai)}.`;
  go.addEventListener("animationend", () => go.focus({preventScroll: true}), {once: true});
}

function finish() {
  silence();
  wear();
  const n = round.length, ai = count(r => r.mine === r.clip.judge), us = count(r => r.mine === r.clip.listener);
  const verdict = el("h2", {className: "title", tabIndex: -1});
  const rows = [["We asked for", r => r.clip.asked], ["You", r => r.mine], ["AI judge", r => r.clip.judge], ["Our listener", r => r.clip.listener]];
  const again = el("button", {type: "button", className: "btn hear", textContent: "Want to play more? 10 new clips", onclick: start});
  $("end").replaceChildren(
    el("div", {className: "words"}, el("p", {className: "label", textContent: `Your ear, ${n} voices`}), verdict),
    el("dl", {className: "same"}, ...[["our listener", us], ["the AI judge", ai]].map(([who, k]) =>
      el("div", {}, el("dt", {textContent: `same as ${who}`}), el("dd", {textContent: k}, el("small", {textContent: ` of ${n}`}))))),
    el("table", {className: "sheet", ariaLabel: "What each one heard in every voice of this round"},
      ...rows.map(([name, get]) => el("tr", {}, el("th", {scope: "row", className: "label", textContent: name}),
        ...round.map(r => el("td", {className: skin(get(r)), title: get(r)}, el("span", {ariaHidden: "true", textContent: get(r) === "not sure" ? "?" : get(r)[0]}), el("span", {className: "sr", textContent: get(r)})))))),
    el("p", {className: "label key"}, ...FEELINGS.map(f => el("span", {className: skin(f), textContent: f}))),
    el("div", {className: "more"},
      el("p", {className: "lede", textContent: `You named the asked feeling in ${count(right.you)} of ${n}, the AI judge in ${count(right.ai)}. A low score is not a bad ear. It can mean the feeling was never in the voice.`}),
      el("div", {className: "acts"}, again, el("a", {className: "btn quiet", href: "#story", textContent: "See what we found"}))));
  stage.dataset.scene = "end";
  lines(verdict, ai > us ? "You hear more like the AI judge" : ai < us ? "You hear more like our listener" : "You sit right between the two");
  verdict.focus({preventScroll: true});
  stage.scrollIntoView();
}

function start() {
  round = deal();
  at = 0;
  ask();
}
$("go").onclick = start;
if (location.search === "?play") start();

addEventListener("keydown", event => {
  if (stage.dataset.scene !== "play" || event.metaKey || event.ctrlKey || event.altKey || event.repeat) return;
  const {top, bottom} = stage.getBoundingClientRect(), middle = innerHeight / 2;
  if (top > middle || bottom < middle) return;
  const f = FEELINGS[event.key - 1];
  if (f) choose?.(f);
  else if (event.key === " " && !event.target.closest("button, a")) { event.preventDefault(); sound.toggle(); }
});
