// Felder des Bid-Deckblatts bearbeiten. Genutzt auf der Hauptseite (cover.js) und direkt auf dem Deckblatt (opportunity/cover.js)
import { $, esc } from "../dom.js";
import { api } from "../api.js";
import { COLUMNS, placed } from "../cover-layout.js";
import { disabled, locked } from "./access.js";
import { addEntry, entriesIn, initList, moveButton, newId, readFields, removeButton } from "./editor.js";

const LIST = "cover-list";   // so heißt die Liste auf beiden Seiten
const NONE = '<p class="hint">Noch keine Felder angelegt. Das Deckblatt zeigt nur den Titel.</p>';

const card = (f) => `<div class="part-edit" data-id="${esc(f.id)}">
  <div class="part-edit-head">
    <input class="input" data-field="name" value="${esc(f.name)}" maxlength="100" placeholder="Name des Feldes, z. B. Vergabeart" aria-label="Name des Feldes"${locked()}>
    ${moveButton("Feld")}
    ${removeButton("Feld")}
  </div>
  <label>Frage an die Unterlagen<textarea class="input" data-field="question" rows="2" maxlength="1500" placeholder="z. B. Welches Vergabeverfahren wird angewendet?"${locked()}>${esc(f.question)}</textarea></label>
  <label>Platz auf dem Deckblatt<select class="input" data-field="column"${disabled()}>${Object.entries(COLUMNS)
    .map(([number, name]) => `<option value="${number}"${Number(number) === f.column ? " selected" : ""}>${number} – ${name}</option>`).join("")}</select></label>
</div>`;

const fieldsIn = () => entriesIn(LIST).map(readFields).map((f) => ({ ...f, column: Number(f.column) }));

/** Vorschau als A4-Blatt, auch vor dem Speichern. */
function drawSheet() {
  const fields = fieldsIn();
  const places = placed(fields);
  $("cover-sheet").innerHTML = `<b>Titel</b><div class="cover-grid">${fields.map((f, i) => `<span ${places[i]}>${esc(f.name) || "…"}</span>`).join("")}</div>`;
}

export function showFields(fields) {
  $(LIST).innerHTML = fields.map(card).join("") || NONE;
  drawSheet();
}

/** Neues Feld, abwechselnd links und rechts vorgeschlagen. */
export function addField() {
  addEntry(LIST, card({ id: newId("feld"), name: "", question: "", column: fieldsIn().at(-1)?.column === 1 ? 2 : 1 }));
  drawSheet();
}

/** Liste verbinden: verschieben, entfernen und die Vorschau aktuell halten. */
export function initFields() {
  initList(LIST);
  for (const event of ["click", "input"]) $(LIST).addEventListener(event, drawSheet);
}

/** Speichert die Felder aus der Liste und liefert den neuen Stand. */
export const saveFields = () => api.saveCoverFields(fieldsIn());
