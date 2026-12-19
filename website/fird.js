"use strict";

const $ = selector => document.querySelector(selector);
const menu = $(".menu");
function showMenu(open) {
  $("#nav").classList.toggle("open", open);
  menu.setAttribute("aria-expanded", String(open));
}
menu.addEventListener("click", () => showMenu(menu.getAttribute("aria-expanded") !== "true"));
document.addEventListener("click", event => {
  if (!menu.contains(event.target)) showMenu(false);
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
    showMenu(false);
    menu.focus();
  }
});

// The desktop's baked arm poses keep both feet planted. No canvas or GPU runtime.
const frame = n => "art/" + String(n).padStart(2, "0") + ".webp";
const hero = $("#actor");
const companion = $("#companion");
const buddy = $("#buddy");
const shortcuts = $("#shortcuts");
let actor = hero;
const motion = $("#motion");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let paused = reduced.matches;
let timer;
const blink = [12, 1, 12, 0];
const wave = [16, 8, 3, 14, 2, 15, 2, 14, 2, 15, 2, 14, 3, 8, 16, 0];
const celebrate = [16, 3, 6, 6, 6, 6, 6, 3, 16, 0];
const frames = new Map();
function play(sequence, next = blink) {
  clearTimeout(timer);
  if (paused || document.hidden) return;
  for (const n of sequence) {
    if (frames.has(n)) continue;
    const image = new Image();
    image.src = frame(n);
    frames.set(n, image);
  }
  let i = 0;
  function tick() {
    actor.src = frames.get(sequence[i++]).src;
    if (i < sequence.length) {
      timer = setTimeout(tick, 85);
    } else {
      timer = setTimeout(() => play(next, next === blink ? wave : blink), 3300);
    }
  }
  tick();
}
function syncMotion() {
  clearTimeout(timer);
  const label = paused ? "Play animation" : "Pause animation";
  motion.setAttribute("aria-label", label);
  motion.title = label;
  $("#quiet").textContent = paused ? "Play motion" : "Pause motion";
  motion.firstElementChild.toggleAttribute("hidden", paused);
  motion.lastElementChild.toggleAttribute("hidden", !paused);
  actor.src = frame(2);
  if (!paused && !document.hidden) play(wave.slice(4));
}
function toggleMotion() {
  paused = !paused;
  syncMotion();
}
motion.addEventListener("click", toggleMotion);
$("#quiet").addEventListener("click", toggleMotion);
reduced.addEventListener("change", () => { paused = reduced.matches; syncMotion(); });
document.addEventListener("visibilitychange", syncMotion);

// Hand the same animation loop to the corner pet once the big Fird scrolls away.
new IntersectionObserver(([entry]) => {
  const docked = !entry.isIntersecting && entry.boundingClientRect.bottom <= 0;
  if (companion.hidden === !docked) return;
  showShortcuts(false);
  companion.hidden = !docked;
  actor = docked ? buddy.querySelector("img") : hero;
  syncMotion();
}).observe(hero);

function showShortcuts(open) {
  shortcuts.hidden = !open;
  buddy.setAttribute("aria-expanded", String(open));
  if (open) play(celebrate);
}
function setSide(left) {
  companion.classList.toggle("left", left);
  $("#side").textContent = left ? "Move right" : "Move left";
}
$("#side").addEventListener("click", () => setSide(!companion.classList.contains("left")));
$("#closeBuddy").addEventListener("click", () => {
  showShortcuts(false);
  buddy.focus();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !shortcuts.hidden) $("#closeBuddy").click();
});
for (const type of ["click", "focusin"]) {
  document.addEventListener(type, event => {
    if (!shortcuts.hidden && (!companion.contains(event.target) ||
        (type === "click" && event.target.closest("a")))) {
      showShortcuts(false);
    }
  });
}

let grab;
let dragged = false;
buddy.addEventListener("pointerdown", event => {
  if (event.button !== 0 || !event.isPrimary) return;
  dragged = false;
  grab = { x: event.clientX, left: buddy.getBoundingClientRect().left };
  buddy.setPointerCapture(event.pointerId);
});
buddy.addEventListener("pointermove", event => {
  if (!grab || !buddy.hasPointerCapture(event.pointerId)) return;
  const dx = event.clientX - grab.x;
  if (!dragged && Math.abs(dx) < 6) return;
  dragged = true;
  showShortcuts(false);
  const x = Math.max(0, Math.min(innerWidth - buddy.offsetWidth, grab.left + dx));
  buddy.style.transform = "translateX(" + (x - grab.left) + "px)";
});
function release(event) {
  if (!grab || !event.isPrimary) return;
  if (dragged && event.type === "pointerup") setSide(event.clientX < innerWidth / 2);
  buddy.style.transform = "";
  grab = null;
}
buddy.addEventListener("pointerup", release);
buddy.addEventListener("pointercancel", release);
buddy.addEventListener("click", event => {
  if (!dragged || event.detail === 0) showShortcuts(shortcuts.hidden);
});
let happy = false;
$("#pet").addEventListener("click", () => {
  happy = !happy;
  $(".scribble").firstChild.textContent = happy ? "Hi there!" : "Click me!";
  if (paused) actor.src = frame(happy ? 6 : 2);
  else play(happy ? celebrate : wave);
});
syncMotion();

// Progress is in this tab only. Text is rendered as plain text, including code.
const choices = document.querySelectorAll("[data-mode]");
const position = { bug: 0, workflow: 0 };
let mode = "bug";
const next = $("#next");
const items = () => mode === "bug" ? lessons.bug.hints : lessons.workflow.steps;
function renderLesson() {
  const bug = mode === "bug";
  const index = position[mode];
  const item = items()[index];
  const last = index === items().length - 1;
  for (const choice of choices) {
    choice.setAttribute("aria-pressed", String(choice.dataset.mode === mode));
  }
  $("#file").textContent = bug ? "grades.py" : "cube.blend";
  const [goal, code] = lessons[mode].summary.split("\n\n");
  $("#problem").textContent = goal;
  $("#code").hidden = !bug;
  $("#code").textContent = code || "";
  $("#cube").hidden = bug;
  $(".track i").style.left = index >= 6 ? "calc(100% - 42px)" : "0";
  $("#omitted").hidden = bug;
  $("#omitted").textContent = "Skipping " + lessons.workflow.ignored_features.join(", ") + ".";
  $("#coach").src = frame(last ? 6 : bug ? 4 : 8);
  $("#count").textContent = (bug ? "Hint " : "Step ") + (index + 1) + " of " + items().length;
  $("progress").max = items().length;
  $("progress").value = index + 1;
  $("#hint").textContent = item.title;
  $("#lessonText").textContent = bug ? item.text : item.explanation;
  next.textContent = last ? (bug ? "Try Blender" : "Try Python") :
    !bug ? "Next step" : index === 2 ? "Reveal fix" : "Next hint";
}
function choose(key) {
  mode = key;
  renderLesson();
}
for (const choice of choices) choice.addEventListener("click", () => choose(choice.dataset.mode));
$("#restart").addEventListener("click", () => { position[mode] = 0; renderLesson(); });
next.addEventListener("click", () => {
  if (position[mode] + 1 === items().length) {
    choose(mode === "bug" ? "workflow" : "bug");
  } else {
    position[mode]++;
    renderLesson();
  }
});
renderLesson();
