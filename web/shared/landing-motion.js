const drawing = document.querySelector(".hero-illustration");
const replay = document.getElementById("replay-doctor");
const motionPreference = matchMedia("(prefers-reduced-motion: reduce)");
let animations = [];

function showReplay() {
  animations = drawing.getAnimations?.({ subtree: true }) ?? [];
  replay.hidden = motionPreference.matches || animations.length === 0;
}

motionPreference.addEventListener("change", showReplay);
window.addEventListener("load", showReplay, { once: true });
showReplay();
replay.addEventListener("click", () => {
  for (const animation of animations) {
    animation.currentTime = 0;
    animation.play();
  }
});
