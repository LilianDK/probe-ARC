// Arbeitsliste der Opportunity Files einstellen: Name und Kategorien
import { $, esc } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { disabled, locked } from "./access.js";
import { addEntry, entriesIn, initEditor, initList, moveButton, newId, removeButton, saving } from "./editor.js";

export function renderWorklistState() { $("worklist-count").textContent = state.worklist.categories.length; }

// Welche Einträge der Auswertung in eine Kategorie kommen: Teile der Anatomie und Bestandteile des Berichts
const sourceOptions = () => [...state.anatomy.map((p) => [p.id, p.name]),
  ["kind:deliverables", "Deliverables"], ["kind:kompetenzen", "Kompetenzen"], ["kind:nachweise", "Nachweise"], ["rest", "alles Übrige"]];

const check = (attributes, on, text) => `<label class="check"><input type="checkbox" ${attributes}${on ? " checked" : ""}${disabled()}> ${esc(text)}</label>`;

const categoryRow = (c) => `<div class="part-edit category" data-id="${esc(c.id)}"><div class="part-edit-head">
  <input class="input" data-name value="${esc(c.name)}" maxlength="100" placeholder="Name der Kategorie" aria-label="Name der Kategorie"${locked()}>
  ${moveButton("Kategorie")}
  ${removeButton("Kategorie")}</div>
  <label>Kurzbeschreibung in der Auswahl<input class="input" data-description value="${esc(c.description)}" maxlength="200"${locked()}></label>
  ${check("data-preset", c.preset, "In neuen Opportunity Files vorausgewählt")}
  <label>Wonach die KI die Unterlagen durchsucht<textarea class="input" data-task rows="3" maxlength="2000" placeholder="Leer = Unterlagen für diese Kategorie nicht durchsuchen"${locked()}>${esc(c.task)}</textarea></label>
  <label>Bezeichnung einer eigenen Zeile<input class="input" data-entry value="${esc(c.entry)}" maxlength="40" placeholder="Eintrag"${locked()}></label>
  <div class="checks" role="group" aria-label="Einträge der Auswertung"><span class="hint">Einträge der Auswertung aus:</span>${sourceOptions().map(([id, name]) => check(`data-source="${esc(id)}"`, c.sources.includes(id), name)).join("")}</div></div>`;

function readCategory(el) {
  const value = (field) => el.querySelector(`[data-${field}]`).value.trim();
  return { id: el.dataset.id, name: value("name"), description: value("description"), task: value("task"), entry: value("entry"),
    preset: el.querySelector("[data-preset]").checked, sources: [...el.querySelectorAll("[data-source]:checked")].map((x) => x.dataset.source) };
}

function fill() {
  $("category-list").innerHTML = state.worklist.categories.map(categoryRow).join("");
  $("worklist-name").value = state.worklist.text;
  $("worklist-name").placeholder = state.worklist.default;
  $("worklist-msg").textContent = "";
}

const save = () => saving("worklist-msg", async () => {
  state.worklist = await api.saveWorklist($("worklist-name").value, entriesIn("category-list").map(readCategory));
  fill();
  renderWorklistState();
}, "Gespeichert. Name und Kategorien gelten sofort.");

export function initWorklistSettings() {
  initEditor("worklist", "worklist", { fill, save });
  initList("category-list");
  $("category-add").addEventListener("click", () => addEntry("category-list",
    categoryRow({ id: newId("kat"), name: "", description: "", preset: true, sources: [], task: "", entry: "" })));
  $("category-reset").addEventListener("click", () => { $("category-list").innerHTML = state.worklist.default_categories.map(categoryRow).join(""); });
}
