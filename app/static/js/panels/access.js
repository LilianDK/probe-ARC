// Zwei Sichten: Nicht-Admin (Standard nach jedem Laden) sieht die Prompts nur, Admin kann sie ändern.
// Das trennt nur die Ansichten und ist kein Schutz: Jeder kann umschalten, und der Server prüft nichts (README, Grenzen).
import { $ } from "../dom.js";
import { state } from "../state.js";
import { refreshOpen } from "./accordion.js";

/** Attribute für Eingabefelder, die nur in der Admin-Sicht änderbar sind. */
export const locked = () => ` data-prompt${state.admin ? "" : " readonly"}`;

/** Dasselbe für Auswahlfelder und Häkchen, die kein readonly kennen. */
export const disabled = () => (state.admin ? "" : " disabled");

/** Knöpfe zum Ändern ein- oder ausblenden (base.css), Felder sperren oder freigeben, Hinweis zeigen. */
function render() {
  const { admin } = state;
  $("view-toggle").textContent = `Sicht: ${admin ? "Admin" : "Nicht-Admin"}`;
  $("view-toggle").title = admin ? "Zur Nicht-Admin-Sicht wechseln" : "Zur Admin-Sicht wechseln, um Prompts und Vorgaben zu ändern";
  document.body.classList.toggle("prompts-locked", !admin);
  document.querySelectorAll("[data-prompt]").forEach((el) => { el.readOnly = !admin; });
  document.querySelectorAll("[data-source], [data-preset], [data-needs], [data-type], select[data-field]").forEach((el) => { el.disabled = !admin; });
  document.querySelectorAll("[data-close]").forEach((el) => { el.textContent = admin ? "Abbrechen" : "Schließen"; });
  document.querySelectorAll("[data-access]").forEach((el) => { el.hidden = admin; });
}

/** onSwitch läuft nach jedem Wechsel. Standard: nicht gespeicherte Änderungen verwerfen. */
export function initAccess(onSwitch = () => { if (!state.admin) refreshOpen(); }) {
  render();
  $("view-toggle").addEventListener("click", () => {
    state.admin = !state.admin;
    render();
    onSwitch();
  });
}
