// Prompts ändern darf nur der Admin, alle anderen sehen sie. Verbindlich prüft das der Server (auth.py).
import { state } from "../state.js";

/** Attribut für Eingabefelder, die nur der Admin ändern darf. */
export const locked = () => (state.me.admin ? "" : " readonly");

/** Einmal nach dem Laden: Knöpfe zum Ändern ausblenden (base.css), feste Felder sperren, Hinweis zeigen. */
export function renderAccess() {
  if (state.me.admin) return;
  document.body.classList.add("prompts-locked");
  document.querySelectorAll("[data-prompt]").forEach((el) => { el.readOnly = true; });
  document.querySelectorAll("[data-close]").forEach((el) => { el.textContent = "Schließen"; });
  document.querySelectorAll("[data-access]").forEach((el) => {
    el.textContent = `Nur Ansicht: Prompts ändert der Admin. ${state.me.reason || ""}`;
    el.hidden = false;
  });
}
