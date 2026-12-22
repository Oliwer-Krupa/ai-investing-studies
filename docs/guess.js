"use strict";

const data = JSON.parse(document.getElementById("data").textContent);
const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const guesses = [];
let current = 0;

function make(name, attributes, parent) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  parent.append(node);
  return node;
}

// A board of a hundred companies, filled row by row.
function board(svg) {
  const at = (n) => [15 + 30 * (n % 10), 15 + 30 * Math.floor(n / 10)];
  const dots = Array.from({ length: 100 }, (_, n) => {
    const [cx, cy] = at(n);
    return make("circle", { cx, cy, r: 9, class: "dot" }, svg);
  });
  const rings = make("g", {}, svg);
  return {
    fill: (count) => dots.forEach((dot, n) => dot.classList.toggle("on", n < count)),
    mark(count, who, radius) {
      if (count < 1) return;
      const [cx, cy] = at(count - 1);
      make("circle", { cx, cy, r: radius, class: `ring ${who}` }, rings);
    },
    clear: () => rings.replaceChildren(),
    countAt(event) {
      const box = svg.getBoundingClientRect();
      const cell = (value, size) => Math.min(9, Math.max(0, Math.floor((10 * value) / size)));
      return 10 * cell(event.clientY - box.top, box.height) + cell(event.clientX - box.left, box.width) + 1;
    },
  };
}

const play = board($("board"));
let open = true;

function setGuess(count) {
  $("slider").value = count;
  $("number").textContent = count;
  play.fill(count);
}

function ask() {
  open = true;
  $("progress").textContent = `Question ${current + 1} of ${data.quiz.length}`;
  $("ask").textContent = data.quiz[current].ask;
  $("guessing").hidden = false;
  $("answer").hidden = $("next").hidden = true;
  play.clear();
  setGuess(50);
}

function line(kind, text) {
  const p = document.createElement("p");
  if (kind) {
    const key = document.createElement("i");
    key.className = `key ${kind}`;
    p.append(key);
  }
  p.append(text);
  return p;
}

function reveal() {
  const { truth, model, note } = data.quiz[current];
  const guess = Number($("slider").value);
  guesses.push(guess);
  open = false;
  play.fill(truth);
  play.mark(guess, "you", 13);
  play.mark(model, "model", guess === model ? 10 : 13);
  const result = document.createElement("strong");
  result.textContent = `${truth} of 100 did.`;
  $("answer").replaceChildren(line("", result), line("you", `You said ${guess}.`), line("model", `Opus 5.6 said ${model}, from memory.`), line("", note));
  $("guessing").hidden = true;
  $("answer").hidden = $("next").hidden = false;
  $("next").textContent = current + 1 < data.quiz.length ? "Next question" : "See my result";
  $("next").focus({ preventScroll: true });
}

const miss = (answers) => Math.round(answers.reduce((sum, a, n) => sum + Math.abs(a - data.quiz[n].truth), 0) / answers.length);
const points = (n) => `${n} ${n === 1 ? "company" : "companies"} in 100`;

function verdict() {
  const yours = miss(guesses), models = miss(data.quiz.map((q) => q.model));
  const against = yours < models ? "You beat Opus 5.6, which missed by" : yours > models ? "Opus 5.6 missed by" : "A draw: Opus 5.6 also missed by";
  return `You missed by ${points(yours)} on average. ${against} ${models}.`;
}

function showNumbers() {
  $("quiz").hidden = true;
  $("lookup").hidden = false;
}

function finish() {
  showNumbers();
  $("score").hidden = false;
  $("verdict").textContent = verdict();
  $("rows").replaceChildren(...data.quiz.map((q, n) => {
    const row = document.createElement("div");
    row.className = "row";
    row.append(line("", q.ask));
    const svg = make("svg", { viewBox: "0 0 400 34", role: "img", "aria-label": `What happened: ${q.truth}. You: ${guesses[n]}. Opus 5.6: ${q.model}.` }, row);
    const x = (value) => 12 + 3.4 * value;
    make("line", { x1: x(0), x2: x(100), y1: 17, y2: 17, stroke: "#7f9fca", "stroke-width": 1.4 }, svg);
    make("circle", { cx: x(q.truth), cy: 17, r: 6, fill: "#fff" }, svg);
    make("circle", { cx: x(guesses[n]), cy: 17, r: 10, class: "ring you", fill: "none", "stroke-width": 3 }, svg);
    make("circle", { cx: x(q.model), cy: 17, r: guesses[n] === q.model ? 13.5 : 10, class: "ring model", fill: "none", "stroke-width": 3 }, svg);
    const number = make("text", { x: 399, y: 22, fill: "#fff", "text-anchor": "end", "font-size": 16 }, svg);
    number.textContent = q.truth;
    return row;
  }));
  window.scrollTo({ top: 0 });
}

const found = board($("lookup-board"));
for (const thesis of data.lookup) $("reason").add(new Option(thesis.words, thesis.id));

function look() {
  const thesis = data.lookup.find((t) => t.id === $("reason").value);
  const years = Number($("years").value), { share, low, high } = thesis.years[years - 1];
  $("years-shown").textContent = years;
  found.fill(share);
  const span = years === 1 ? "is still true a year later" : `stays true in every one of the next ${years} years`;
  $("found").textContent = `Of 100 companies for which this is true today, it ${span} for ${share < 1 ? "fewer than 1" : share} (95% interval ${low} to ${high}). ` +
    `It is true for ${thesis.always} of 100 companies in an average year. Based on ${thesis.n.toLocaleString("en-US")} starting points.`;
}

$("slider").addEventListener("input", () => setGuess(Number($("slider").value)));
$("board").addEventListener("pointerdown", (event) => {
  if (!open) return;
  $("board").setPointerCapture(event.pointerId);
  setGuess(play.countAt(event));
});
$("board").addEventListener("pointermove", (event) => {
  if (open && event.buttons) setGuess(play.countAt(event));
});
$("reveal").addEventListener("click", reveal);
$("skip").addEventListener("click", showNumbers);
$("next").addEventListener("click", () => {
  current += 1;
  if (current < data.quiz.length) ask();
  else finish();
});
$("again").addEventListener("click", () => location.reload());
$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(`How often do reasons to own a stock hold up? ${verdict()} ${data.url}`);
  $("copy").textContent = "Copied";
});
$("reason").addEventListener("change", look);
$("years").addEventListener("input", look);

ask();
look();
