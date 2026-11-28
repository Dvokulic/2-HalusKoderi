const preference = matchMedia("(prefers-reduced-motion: reduce)");
let running = false;

export async function pullPage(change, direction = "left") {
  if (preference.matches || typeof Element.prototype.animate !== "function") {
    change();
    return;
  }
  if (running) return;
  running = true;
  const stage = document.createElement("div");
  stage.className = "page-pull";
  stage.setAttribute("aria-hidden", "true");
  const sheet = document.createElement("div");
  sheet.className = "page-pull-sheet";
  const hand = new Image();
  hand.src = new URL("./page-hand.svg", import.meta.url);
  hand.alt = "";
  const fromRight = direction !== "right";
  if (!fromRight) stage.classList.add("page-pull-mirrored");
  sheet.append(hand);
  stage.append(sheet);
  document.body.append(stage);
  const sign = fromRight ? 1 : -1;
  const slide = (start, finish, duration) => sheet.animate(
    [{ transform: `translateX(${start}%)` }, { transform: `translateX(${finish}%)` }],
    { duration, easing: "cubic-bezier(.3,.04,.22,1)", fill: "both" },
  ).finished;
  const clear = () => { stage.remove(); running = false; };
  window.addEventListener("pagehide", clear, { once: true });
  try {
    await slide(sign * 112, 0, 480);
    change();
    await slide(0, sign * -115, 260);
  } finally {
    window.removeEventListener("pagehide", clear);
    clear();
  }
}

document.addEventListener("click", (event) => {
  const link = event.target.closest?.("a[data-page-pull]");
  if (!link || event.defaultPrevented || event.button !== 0 ||
    event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target ||
    link.origin !== location.origin) return;
  const url = new URL(link.href);
  url.searchParams.set("lang", document.documentElement.lang);
  event.preventDefault();
  pullPage(() => location.assign(url), link.dataset.pagePull);
});
