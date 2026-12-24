// Bid-Deckblatt einstellen: Felder mit ihrer Frage an die Unterlagen
import { $ } from "../dom.js";
import { state } from "../state.js";
import { addField, saveFields, showFields } from "./cover-fields.js";
import { initEditor, initList, saving } from "./editor.js";

export function renderCoverState() { $("cover-count").textContent = state.coverFields.length; }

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
  initList("cover-list");
  $("cover-add").addEventListener("click", addField);
}
