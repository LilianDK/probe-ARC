// Verbindung zum Sprachmodell: Adresse, Modell und API-Key
import { $, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { checkHealth } from "../health.js";
import { state } from "../state.js";
import { initEditor } from "./editor.js";

export function renderConnectionState() { $("llm-state").textContent = state.llm.custom ? "Eigene Verbindung" : "Aus der Konfiguration"; }

/** Der Server gibt den gespeicherten Schlüssel nie heraus, deshalb bleibt das Feld leer. */
function keyHint() {
  const kept = state.llm.has_key && $("llm-url").value.trim().replace(/\/+$/, "") === state.llm.base_url;
  $("llm-key").placeholder = kept ? "Gespeichert. Leer lassen, um ihn zu behalten" : "Leer = ohne API-Key";
}

function show() {
  $("llm-url").value = state.llm.base_url;
  $("llm-model").value = state.llm.model;
  $("llm-key").value = "";
  keyHint();
}

const RESULTS = { ok: "Gespeichert. Der Server ist erreichbar.", model_missing: "Gespeichert, aber der Server kennt dieses Modell nicht. Das Feld „Modell“ schlägt die vorhandenen vor." };

async function apply(request) {
  $("llm-msg").textContent = "Verbindung wird geprüft …";
  try {
    state.llm = await request();
  } catch (err) {
    $("llm-msg").innerHTML = errorHtml(err.message);
    return;
  }
  show();
  renderConnectionState();
  const health = await checkHealth();
  if (!health) { $("llm-msg").innerHTML = okHtml("Gespeichert."); return; }
  $("llm-models").innerHTML = health.llm_models.map((name) => `<option value="${esc(name)}"></option>`).join("");
  $("llm-msg").innerHTML = (health.llm === "ok" ? okHtml : errorHtml)(RESULTS[health.llm] || `Gespeichert, aber der Server meldet: ${health.llm}.`);
}

export function initConnection() {
  initEditor("llm", "llm", {
    fill: () => { show(); $("llm-msg").textContent = ""; },
    save: () => apply(() => api.saveLlm({ base_url: $("llm-url").value, model: $("llm-model").value, api_key: $("llm-key").value })),
  });
  $("llm-url").addEventListener("input", keyHint);
  $("llm-reset").addEventListener("click", () => apply(api.resetLlm));
}
