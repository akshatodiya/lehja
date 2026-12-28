export const audio = new Audio();
let active = null, frame = 0;

export function el(tag, props = {}, ...kids) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids);
  return e;
}

function paint() {
  cancelAnimationFrame(frame);
  active?.paint(audio.ended ? 0 : audio.currentTime, !audio.paused);
  if (!audio.paused) frame = requestAnimationFrame(paint);
}
audio.onplay = audio.onpause = audio.onended = audio.onseeked = paint;

export function silence() {
  audio.pause();
  active?.paint(0, false);
  active = null;
}

export function player(clip, name) {
  const bars = el("span", {className: "bars", ariaHidden: "true"}, ...clip.bars.map(h => {
    const bar = el("i");
    bar.style.setProperty("--h", h);
    return bar;
  }));
  const seek = el("input", {type: "range", min: 0, max: clip.seconds, step: .1, ariaLabel: `Position in ${name}`});
  const button = el("button", {type: "button", className: "btn"});
  const time = el("span", {className: "label"});
  const box = el("div", {className: "player"}, button, el("span", {className: "wave"}, bars, seek), time);

  function own() {
    if (active === box) return;
    silence();
    active = box;
    audio.src = clip.file;
  }
  box.paint = (at, on) => {
    box.classList.toggle("on", on);
    button.ariaLabel = `${on ? "Pause" : "Play"} ${name}`;
    seek.value = at;
    seek.ariaValueText = `${at.toFixed(1)} of ${clip.seconds.toFixed(1)} seconds`;
    time.textContent = `${(at || clip.seconds).toFixed(1)}s`;
    [...bars.children].forEach((bar, i, all) => bar.classList.toggle("past", i / all.length < at / clip.seconds));
  };
  box.play = () => { own(); audio.play().catch(() => { if (audio.error) active = null; box.paint(0, false); }); };  // after a failed load, the next tap loads it again
  box.toggle = () => active === box && !audio.paused ? audio.pause() : box.play();
  button.onclick = box.toggle;
  seek.oninput = () => { const at = seek.value; own(); audio.currentTime = at; };
  seek.onclick = box.play;
  box.paint(0, false);
  return box;
}

const seen = new IntersectionObserver(list => list.forEach(({isIntersecting, target}) => {
  if (!isIntersecting) return;
  seen.unobserve(target);
  const words = [...target.children], tops = [...new Set(words.map(w => w.offsetTop))];
  words.forEach(w => w.style.setProperty("--row", tops.indexOf(w.offsetTop)));
  target.classList.add("in");
}), {threshold: .2});

export function lines(heading, text = heading.textContent.trim()) {
  heading.classList.remove("in");
  heading.classList.add("lines");
  heading.ariaLabel = text;
  heading.replaceChildren(...text.split(/[ \n]+/).flatMap(w => [el("span", {className: "word"}, el("span", {textContent: w})), " "]));
  seen.observe(heading);
}
