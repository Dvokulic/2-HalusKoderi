const views = [...document.querySelectorAll(".view-nav [role='tab']")];
const scene = document.querySelector(".scene-image");

function selectView(target, moveFocus = false) {
  for (const tab of views) {
    const selected = tab === target;
    tab.setAttribute("aria-selected", selected);
    tab.tabIndex = selected ? 0 : -1;
    const panel = document.getElementById(tab.getAttribute("aria-controls"));
    panel.hidden = !selected;
    if (selected) scene.src = panel.dataset.scene;
  }
  if (moveFocus) target.focus();
}

for (const [index, tab] of views.entries()) {
  tab.addEventListener("click", () => selectView(tab));
  tab.addEventListener("keydown", (event) => {
    const next = {
      ArrowRight: (index + 1) % views.length,
      ArrowLeft: (index - 1 + views.length) % views.length,
      Home: 0,
      End: views.length - 1,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    selectView(views[next], true);
  });
}

const initialView = views.find((tab) => tab.id === `tab-${location.hash.slice(1)}`);
if (initialView) selectView(initialView);
