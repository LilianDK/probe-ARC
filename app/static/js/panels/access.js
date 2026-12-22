// Admin-Modus ein- und ausschalten. Prompts ändern darf nur der Admin, alle anderen sehen sie. Verbindlich prüft das der Server (auth.py).
import { $, errorHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { refreshOpen } from "./accordion.js";

/** Attribute für Eingabefelder, die nur der Admin ändern darf. */
export const locked = () => ` data-prompt${state.me.admin ? "" : " readonly"}`;

function renderButton() {
  $("admin-toggle").textContent = state.me.admin ? "🔓 Admin aus" : "🔒 Admin an";
  $("admin-toggle").title = state.me.admin ? "Admin-Modus ausschalten (abmelden)" : "Als Admin anmelden, um Prompts zu ändern";
}

/** Knöpfe zum Ändern ein- oder ausblenden (base.css), Felder sperren oder freigeben, Hinweis zeigen. */
export function renderAccess() {
  const { admin } = state.me;
  renderButton();
  document.body.classList.toggle("prompts-locked", !admin);
  document.querySelectorAll("[data-prompt]").forEach((el) => { el.readOnly = !admin; });
  document.querySelectorAll("[data-close]").forEach((el) => { el.textContent = admin ? "Abbrechen" : "Schließen"; });
  document.querySelectorAll("[data-access]").forEach((el) => { el.hidden = admin; });
}

function openLogin(message = "") {
  $("login-msg").innerHTML = message && errorHtml(message);
  if (!$("login").open) $("login").showModal();
}

async function logIn(e) {
  e.preventDefault();
  $("login-send").disabled = true;
  try {
    state.me = await api.login($("login-user").value.trim(), $("login-password").value);
    $("login").close();
    renderAccess();
  } catch (err) {
    $("login-msg").innerHTML = errorHtml(err.message);
  }
  $("login-password").value = "";
  $("login-send").disabled = false;
}

async function toggle() {
  if (!state.me.admin) { openLogin(); return; }
  try { state.me = await api.logout(); } catch { return; }   // ohne Verbindung bleibt der Admin-Modus an
  renderAccess();
  refreshOpen();   // nicht gespeicherte Änderungen verwerfen
}

export function initAccess() {
  $("admin-toggle").addEventListener("click", toggle);
  $("login-form").addEventListener("submit", logIn);
  $("login-close").addEventListener("click", () => $("login").close());
  // Sitzung abgelaufen: neu anmelden, die Eingaben in den Feldern bleiben dabei stehen
  window.addEventListener("login-needed", () => {
    state.me.admin = false;
    renderButton();
    openLogin("Die Anmeldung ist abgelaufen. Bitte neu anmelden und danach noch einmal speichern.");
  });
}
