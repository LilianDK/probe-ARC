// Teile der RFx-Anatomie mit ihren Prompts bearbeiten
import { $, confirmClick, esc } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { locked } from "./access.js";
import { setOpen } from "./accordion.js";
import { addEntry, entriesIn, initEditor, initList, newId, readFields, removeButton, saving } from "./editor.js";

export function renderAnatomyState() { $("anatomy-count").textContent = state.anatomy.length; }

// Neue Teile beginnen mit diesen Prompts
const NEW_PART = {
  name: "",
  description: "",
  prompt: "Fasse die wichtigsten Angaben zusammen.\nDeute, was sie für einen Bieter bedeuten und was unklar bleibt.",
  question_prompt: "Achte auf mehrdeutige, widersprüchliche oder fehlende Angaben.",
};

const card = (p) => `<div class="part-edit" data-id="${esc(p.id)}">
  <div class="part-edit-head">
    <input class="input" data-field="name" value="${esc(p.name)}" maxlength="100" placeholder="Name des Teils" aria-label="Name des Teils"${locked()}>
    ${removeButton("Teil")}
  </div>
  <label>Was gehört hinein?<textarea class="input" data-field="description" rows="2"${locked()}>${esc(p.description)}</textarea></label>
  <label>Prompt für Zusammenfassung und Deutung<textarea class="input mono" data-field="prompt" rows="5" spellcheck="false"${locked()}>${esc(p.prompt)}</textarea></label>
  <label>Prompt für den Fragenkatalog (Bieterfragen)<textarea class="input mono" data-field="question_prompt" rows="3" spellcheck="false"${locked()}>${esc(p.question_prompt)}</textarea></label>
  <label>Prompt für die kritische Prüfung einzelner Ziffern (leer = keine Prüfung)<textarea class="input mono" data-field="review_prompt" rows="${p.review_prompt ? 9 : 2}" spellcheck="false"${locked()}>${esc(p.review_prompt)}</textarea></label>
</div>`;

function fill() {
  $("anatomy-list").innerHTML = state.anatomy.map(card).join("");
  $("anatomy-msg").textContent = "";
}

const apply = (request) => saving("anatomy-msg", async () => {
  state.anatomy = await request();
  fill();
  renderAnatomyState();
});

/** Vom Ergebnis zum Prompt eines Teils springen. */
export function editPart(id) {
  setOpen("anatomy", true);
  const el = entriesIn("anatomy-list").find((x) => x.dataset.id === id);
  el?.scrollIntoView({ block: "center" });
  el?.querySelector('[data-field="prompt"]').focus({ preventScroll: true });
}

export function initAnatomy() {
  initEditor("anatomy", "anatomy", { fill, save: () => apply(() => api.saveAnatomy(entriesIn("anatomy-list").map(readFields))) });
  initList("anatomy-list");
  $("anatomy-add").addEventListener("click", () => addEntry("anatomy-list", card({ id: newId("teil"), ...NEW_PART })));
  confirmClick($("anatomy-reset"), () => apply(api.resetAnatomy));
}
