// Template des Risikokatalogs: Der Admin legt die Felder eines Risikos an, je mit Typ und bei Dropdowns mit den Werten
import { $, esc } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { disabled, locked } from "./access.js";
import { addEntry, entriesIn, initEditor, initList, moveButton, newId, removeButton, saving } from "./editor.js";

const TYPES = { text: "Text, einzeilig", long: "Text, mehrzeilig", number: "Zahl", date: "Datum", choice: "Dropdown" };   // wie RiskField in app/models/opportunity.py

export function renderRiskTemplateState() { $("risks-count").textContent = state.riskTemplate.fields.length; }

const card = (f) => `<div class="part-edit" data-id="${esc(f.id)}">
  <div class="part-edit-head">
    <input class="input" data-name value="${esc(f.name)}" maxlength="100" placeholder="Name des Feldes, z. B. Schadenshöhe" aria-label="Name des Feldes"${locked()}>
    <select class="input field-type" data-type aria-label="Typ des Feldes"${disabled()}>${Object.entries(TYPES)
    .map(([id, name]) => `<option value="${id}"${id === f.type ? " selected" : ""}>${name}</option>`).join("")}</select>
    ${moveButton("Feld")}
    ${removeButton("Feld")}
  </div>
  <label data-options-box${f.type === "choice" ? "" : " hidden"}>Werte im Dropdown, einer je Zeile<textarea class="input" data-options rows="4" placeholder="niedrig&#10;mittel&#10;hoch"${locked()}>${esc(f.options.join("\n"))}</textarea></label>
</div>`;

const message = (html) => { $("risks-msg").innerHTML = html; };
const show = (fields) => { $("risks-list").innerHTML = fields.map(card).join(""); };

function fill() {
  show(state.riskTemplate.fields);
  message("");
}

const read = () => entriesIn("risks-list").map((el) => ({
  id: el.dataset.id, name: el.querySelector("[data-name]").value.trim(), type: el.querySelector("[data-type]").value,
  options: el.querySelector("[data-options]").value.split("\n").map((x) => x.trim()).filter(Boolean) }));

const save = () => saving("risks-msg", async () => {
  const fields = read();
  if (!fields.length) throw new Error("Mindestens ein Feld muss bleiben.");
  state.riskTemplate = await api.saveRiskTemplate(fields);
  fill();
  renderRiskTemplateState();
}, "Gespeichert. Das Template gilt sofort in allen Opportunity Files, offene Seiten bitte neu laden.");

export function initRiskTemplate() {
  initEditor("risks", "risks", { fill, save });
  initList("risks-list");
  $("risks-list").addEventListener("change", (e) => {
    if ("type" in e.target.dataset) e.target.closest(".part-edit").querySelector("[data-options-box]").hidden = e.target.value !== "choice";
  });
  $("risks-add").addEventListener("click", () => addEntry("risks-list", card({ id: newId("feld"), name: "", type: "text", options: [] })));
  $("risks-reset").addEventListener("click", () => { show(state.riskTemplate.default); message("Standard eingesetzt. Das gilt erst nach dem Speichern."); });
}
