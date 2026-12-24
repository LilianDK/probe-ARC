// Bid-Deckblatt einstellen: Felder mit ihrer Frage an die Unterlagen
import { $, esc } from "../dom.js";
import { sheetHtml } from "../cover-layout.js";
import { state } from "../state.js";
import { closeCover, openCover } from "../viewer/index.js";
import { onClose } from "./accordion.js";
import { addField, fieldsIn, initFields, saveFields, showFields } from "./cover-fields.js";
import { initEditor, saving } from "./editor.js";

export function renderCoverState() { $("cover-count").textContent = state.coverFields.length; }

/** Vorschau rechts. Hier gibt es noch keine Werte, deshalb steht die Frage an ihrer Stelle. */
function preview() {
  openCover(sheetHtml("Titel der Ausschreibung", fieldsIn().map((f) => ({ ...f, text: "", note: esc(f.question) }))));
}

function fill() {
  showFields(state.coverFields);
  $("cover-msg").textContent = "";
}

const save = () => saving("cover-msg", async () => {
  state.coverFields = await saveFields();
  fill();
  renderCoverState();
}, "Gespeichert. Neue Auswertungen füllen die Felder von selbst, vorhandene Opportunity Files über „Felder ausfüllen“.");

export function initCoverFields() {
  initEditor("cover", "cover", { fill, save });
  initFields(preview);
  onClose("cover", closeCover);
  $("cover-add").addEventListener("click", addField);
}
