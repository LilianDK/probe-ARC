// Felder des Bid-Deckblatts bearbeiten. Genutzt auf der Hauptseite (cover.js) und direkt auf dem Deckblatt (opportunity/cover.js)
import { $, esc } from "../dom.js";
import { api } from "../api.js";
import { locked } from "./access.js";
import { addEntry, entriesIn, moveButton, newId, readFields, removeButton } from "./editor.js";

const LIST = "cover-list";   // so heißt die Liste auf beiden Seiten
const NONE = '<p class="hint">Noch keine Felder angelegt. Das Deckblatt zeigt nur den Titel.</p>';

const card = (f) => `<div class="part-edit" data-id="${esc(f.id)}">
  <div class="part-edit-head">
    <input class="input" data-field="name" value="${esc(f.name)}" maxlength="100" placeholder="Name des Feldes, z. B. Vergabeart" aria-label="Name des Feldes"${locked()}>
    ${moveButton("Feld")}
    ${removeButton("Feld")}
  </div>
  <label>Frage an die Unterlagen<textarea class="input" data-field="question" rows="2" maxlength="1500" placeholder="z. B. Welches Vergabeverfahren wird angewendet?"${locked()}>${esc(f.question)}</textarea></label>
</div>`;

export function showFields(fields) { $(LIST).innerHTML = fields.map(card).join("") || NONE; }

export const addField = () => addEntry(LIST, card({ id: newId("feld"), name: "", question: "" }));

/** Speichert die Felder aus der Liste und liefert den neuen Stand. */
export const saveFields = () => api.saveCoverFields(entriesIn(LIST).map(readFields));
