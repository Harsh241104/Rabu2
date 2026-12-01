const canvas = document.querySelector("#pet-canvas");
const context = canvas.getContext("2d");
const state = document.querySelector("#state");
const guidance = document.querySelector("#guidance");
const scenario = document.querySelector("#demo-scenario");
const next = document.querySelector("#next");
const repeat = document.querySelector("#repeat");
const reveal = document.querySelector("#reveal");

const bugHints = [
  "Level 1 — What case does the condition accept?",
  "Level 2 — Compare the boolean condition with the function's goal.",
  "Level 3 — Inspect the comparison operator in the return branch.",
  "Level 4 — Replace the incorrect comparison with the intended one.",
];
const workflowSteps = Array.from({ length: 12 }, (_, index) =>
  `Step ${index + 1} — Complete this basic animation setup step.`,
);
let current = 0;
let analyzed = false;

function drawPet() {
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#12e6ad";
  context.font = "34px monospace";
  context.textAlign = "center";
  context.fillText("(•ᴗ•)", canvas.width / 2, 92);
  context.font = "18px monospace";
  context.fillText("╰─RABU─╯", canvas.width / 2, 125);
}

function renderGuidance() {
  if (scenario.value === "bug") {
    guidance.textContent = bugHints[current];
    next.disabled = current >= 2;
    reveal.disabled = current < 2;
  } else {
    guidance.textContent = workflowSteps[current];
    next.disabled = current >= workflowSteps.length - 1;
    reveal.disabled = true;
  }
  repeat.disabled = false;
}

document.querySelector("#analyze").addEventListener("click", () => {
  state.textContent = "Analyzing";
  current = 0;
  analyzed = true;
  state.textContent = "Guiding";
  renderGuidance();
  drawPet();
});

next.addEventListener("click", () => {
  if (!analyzed) return;
  if (scenario.value === "bug" && current < 2) current += 1;
  if (scenario.value === "workflow" && current < workflowSteps.length - 1) current += 1;
  renderGuidance();
});

repeat.addEventListener("click", () => {
  if (analyzed) renderGuidance();
});

reveal.addEventListener("click", () => {
  if (analyzed && scenario.value === "bug") {
    current = 3;
    renderGuidance();
  }
});

drawPet();
