const drawing = document.querySelector(".hero-illustration");
const pulse = drawing.querySelector(".hero-pulse path");
const controls = document.querySelector(".doctor-controls");
const replay = document.getElementById("replay-doctor");
const pause = document.getElementById("pause-pulse");
const motionPreference = matchMedia("(prefers-reduced-motion: reduce)");
const desktopLayout = matchMedia("(min-width: 761px)");

function updateControls() {
  controls.hidden = motionPreference.matches || !pulse.getAnimations?.().length;
  if (controls.hidden) pause.setAttribute("aria-pressed", "false");
}

motionPreference.addEventListener("change", updateControls);
desktopLayout.addEventListener("change", updateControls);
window.addEventListener("load", updateControls, { once: true });
updateControls();
replay.addEventListener("click", () => {
  for (const animation of drawing.getAnimations()) {
    animation.currentTime = 0;
    animation.play();
  }
});
pause.addEventListener("click", () => {
  const shouldPause = pause.getAttribute("aria-pressed") === "false";
  for (const animation of pulse.getAnimations()) {
    if (shouldPause) animation.pause();
    else animation.play();
  }
  pause.setAttribute("aria-pressed", String(shouldPause));
});
