const canvas = document.querySelector("#pet-canvas");
const context = canvas.getContext("2d");
const state = document.querySelector("#state");
const guidance = document.querySelector("#guidance");

function drawPet() {
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#12e6ad";
  context.font = "34px monospace";
  context.textAlign = "center";
  context.fillText("(•ᴗ•)", canvas.width / 2, 92);
  context.font = "18px monospace";
  context.fillText("╰─RABU─╯", canvas.width / 2, 125);
}

document.querySelector("#analyze").addEventListener("click", () => {
  state.textContent = "Analyzing";
  guidance.textContent = "Demo analysis will be connected in the next milestone.";
  drawPet();
});

drawPet();
