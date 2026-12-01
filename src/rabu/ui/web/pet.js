const canvas = document.querySelector("#pet-canvas");
const context = canvas.getContext("2d");
const state = document.querySelector("#state");
const guidance = document.querySelector("#guidance");
const scenario = document.querySelector("#demo-scenario");
const next = document.querySelector("#next");
const repeat = document.querySelector("#repeat");
const reveal = document.querySelector("#reveal");

const bugHints = [
  "Level 1 - What case does the condition accept?",
  "Level 2 - Compare the boolean condition with the function's goal.",
  "Level 3 - Inspect the comparison operator in the return branch.",
  "Level 4 - Replace the incorrect comparison with the intended one.",
];
const workflowSteps = Array.from({ length: 12 }, (_, index) =>
  `Step ${index + 1} - Complete this basic animation setup step.`,
);
let current = 0;
let analyzed = false;
let petState = "idle";
let animationFrame = 0;

function drawPet() {
  context.clearRect(0, 0, canvas.width, canvas.height);
  const bob = petState === "analyzing" ? Math.sin(animationFrame / 5) * 5 : 0;
  const centerX = canvas.width / 2;
  const centerY = 88 + bob;

  // Lightweight pseudo-depth: a shadow, back plate, and front ASCII face.
  context.fillStyle = "rgba(0, 0, 0, .25)";
  context.beginPath();
  context.ellipse(centerX, 151, 48, 10, 0, 0, Math.PI * 2);
  context.fill();
  context.fillStyle = "#087f78";
  context.beginPath();
  context.roundRect(centerX - 43, centerY - 37, 86, 75, 18);
  context.fill();
  context.fillStyle = "#12e6ad";
  context.beginPath();
  context.roundRect(centerX - 36, centerY - 43, 72, 72, 16);
  context.fill();

  context.fillStyle = "#06151b";
  context.font = "25px monospace";
  context.textAlign = "center";
  const face = petState === "completed" ? "^_^" : petState === "waiting" ? "-_-" : "o_o";
  context.fillText(face, centerX, centerY + 8);
  context.font = "16px monospace";
  context.fillText("[-RABU-]", centerX, centerY + 31);
  context.font = "12px monospace";
  context.fillStyle = "#9ffff0";
  context.fillText(petState.toUpperCase(), centerX, 174);
}

function setPetState(nextState) {
  petState = nextState;
  drawPet();
}

function animatePet() {
  animationFrame += 1;
  if (petState === "analyzing") drawPet();
  window.requestAnimationFrame(animatePet);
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
  setPetState("analyzing");
  current = 0;
  analyzed = true;
  state.textContent = "Guiding";
  setPetState("guiding");
  renderGuidance();
});

next.addEventListener("click", () => {
  if (!analyzed) return;
  if (scenario.value === "bug" && current < 2) current += 1;
  if (scenario.value === "workflow" && current < workflowSteps.length - 1) current += 1;
  const finished = scenario.value === "workflow" && current >= workflowSteps.length - 1;
  setPetState(finished ? "completed" : "guiding");
  renderGuidance();
});

repeat.addEventListener("click", () => {
  if (analyzed) {
    setPetState("waiting");
    renderGuidance();
  }
});

reveal.addEventListener("click", () => {
  if (analyzed && scenario.value === "bug") {
    current = 3;
    setPetState("completed");
    renderGuidance();
  }
});

drawPet();
animatePet();
