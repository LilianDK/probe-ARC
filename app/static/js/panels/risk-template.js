// Template des Risikokatalogs: Der Admin legt die Felder eines Risikos an, je mit Typ und bei Dropdowns mit den Werten
import { $, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { locked } from "./access.js";
import { onOpen, setOpen } from "./accordion.js";
import { initList } from "./cover.js";

const TYPES = { text: "Text, einzeilig", long: "Text, mehrzeilig", number: "Zahl", date: "Datum", choice: "Dropdown" };   // wie in models.RiskField

export function renderRiskTemplateState() { $("risks-count").textContent = state.riskTemplate.fields.length; }

const card = (f) => `<div class="part-edit" data-id="${esc(f.id)}">
  <div class="part-edit-head">
    <input class="input" data-name value="${esc(f.name)}" maxlength="100" placeholder="Name des Feldes, z. B. Schadenshöhe" aria-label="Name des Feldes"${locked()}>
    <select class="input field-type" data-type aria-label="Typ des Feldes"${state.admin ? "" : " disabled"}>${Object.entries(TYPES)
    .map(([id, name]) => `<option value="${id}"${id === f.type ? " selected" : ""}>${name}</option>`).join("")}</select>
    <button class="icon" type="button" data-admin data-up title="Nach oben" aria-label="Feld nach oben">↑</button>
    <button class="icon" type="button" data-admin data-remove title="Feld entfernen" aria-label="Feld entfernen">✕</button>
  </div>
  <label data-options-box${f.type === "choice" ? "" : " hidden"}>Werte im Dropdown, einer je Zeile<textarea class="input" data-options rows="4" placeholder="niedrig&#10;mittel&#10;hoch"${locked()}>${esc(f.options.join("\n"))}</textarea></label>
</div>`;

const message = (html) => { $("risks-msg").innerHTML = html; };
const show = (fields) => { $("risks-list").innerHTML = fields.map(card).join(""); };

function fill() {
  show(state.riskTemplate.fields);
  message("");
}

const read = () => [...document.querySelectorAll("#risks-list .part-edit")].map((el) => ({
  id: el.dataset.id, name: el.querySelector("[data-name]").value.trim(), type: el.querySelector("[data-type]").value,
  options: el.querySelector("[data-options]").value.split("\n").map((x) => x.trim()).filter(Boolean) }));

async function save() {
  try {
    const fields = read();
    if (!fields.length) throw new Error("Mindestens ein Feld muss bleiben.");
    state.riskTemplate = await api.saveRiskTemplate(fields);
  } catch (err) {
    message(errorHtml(err.message));
    return;
  }
  fill();
  renderRiskTemplateState();
  message(okHtml("Gespeichert. Das Template gilt sofort in allen Opportunity Files, offene Seiten bitte neu laden."));
}

export function initRiskTemplate() {
  initList("risks-list", ".part-edit");
  $("risks-list").addEventListener("change", (e) => {
    if ("type" in e.target.dataset) e.target.closest(".part-edit").querySelector("[data-options-box]").hidden = e.target.value !== "choice";
  });
  $("risks-add").addEventListener("click", () => {
    $("risks-list").insertAdjacentHTML("beforeend", card({ id: `feld-${crypto.getRandomValues(new Uint32Array(2)).join("-")}`, name: "", type: "text", options: [] }));
    $("risks-list").lastElementChild.querySelector("input").focus();
  });
  $("risks-reset").addEventListener("click", () => { show(state.riskTemplate.default); message("Standard eingesetzt. Das gilt erst nach dem Speichern."); });
  $("risks-save").addEventListener("click", save);
  $("risks-cancel").addEventListener("click", () => setOpen("risks", false));
  onOpen("risks", fill);
}
