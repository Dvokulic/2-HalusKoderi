const drawing = document.getElementById("hero-doctor");
const replay = document.getElementById("replay-doctor");
const motionPreference = matchMedia("(prefers-reduced-motion: reduce)");
let animations = [];

function showReplay() {
  animations = drawing.contentDocument?.getAnimations() ?? [];
  replay.hidden = motionPreference.matches || animations.length === 0;
}

drawing.addEventListener("load", showReplay);
motionPreference.addEventListener("change", showReplay);
showReplay();
replay.addEventListener("click", () => {
  for (const animation of animations) {
    animation.currentTime = 0;
    animation.play();
  }
});
