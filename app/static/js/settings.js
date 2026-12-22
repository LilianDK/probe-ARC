// Hell/Dunkel und Müllroboter im Hintergrund, im Browser gemerkt
import { $, settings } from "./dom.js";

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $("theme-toggle").textContent = theme === "dark" ? "☀ Hell" : "☾ Dunkel";
}

export function initTheme() {
  applyTheme(document.documentElement.dataset.theme || "light");
  $("theme-toggle").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    settings.set("theme", next);
    applyTheme(next);
  });
}

export function initRoamer() {
  const show = (on) => {
    document.querySelector(".roamer").classList.toggle("off", !on);
    const button = $("roamer-toggle");
    button.textContent = on ? "🤖 Aus" : "🤖 An";
    button.title = `Roboter im Hintergrund ${on ? "ausschalten" : "einschalten"}`;
    button.setAttribute("aria-label", button.title);
  };
  show(settings.get("roamer", true));
  $("roamer-toggle").addEventListener("click", () => {
    const next = !settings.get("roamer", true);
    settings.set("roamer", next);
    show(next);
  });
}
