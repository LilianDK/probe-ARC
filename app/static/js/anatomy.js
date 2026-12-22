// Teile der RFx-Anatomie mit ihren Prompts bearbeiten
import { $, esc, errorHtml } from "./dom.js";
import { api } from "./api.js";
import { state } from "./state.js";
import { onOpen, setOpen } from "./accordion.js";

export function renderAnatomyState() { $("anatomy-count").textContent = state.anatomy.length; }

const card = (p) => `<div class="part-edit" data-id="${esc(p.id)}">
  <div class="part-edit-head">
    <input class="input" data-field="name" value="${esc(p.name)}" maxlength="100" placeholder="Name des Teils" aria-label="Name des Teils">
    <button class="icon" type="button" data-remove title="Teil entfernen" aria-label="Teil entfernen">✕</button>
  </div>
  <label>Was gehört hinein?<textarea class="input" data-field="description" rows="2">${esc(p.description)}</textarea></label>
  <label>Prompt für Zusammenfassung und Deutung<textarea class="input mono" data-field="prompt" rows="5" spellcheck="false">${esc(p.prompt)}</textarea></label>
  <label>Prompt für den Fragenkatalog (Bieterfragen)<textarea class="input mono" data-field="question_prompt" rows="3" spellcheck="false">${esc(p.question_prompt)}</textarea></label>
  <label>Prompt für die kritische Prüfung einzelner Ziffern (leer = keine Prüfung)<textarea class="input mono" data-field="review_prompt" rows="${p.review_prompt ? 9 : 2}" spellcheck="false">${esc(p.review_prompt)}</textarea></label>
</div>`;

function fill() {
  $("anatomy-list").innerHTML = state.anatomy.map(card).join("");
  $("anatomy-msg").textContent = "";
}

const read = () => [...document.querySelectorAll("#anatomy-list .part-edit")].map((el) => ({
  id: el.dataset.id,
  ...Object.fromEntries([...el.querySelectorAll("[data-field]")].map((f) => [f.dataset.field, f.value.trim()])),
}));

async function apply(request) {
  try {
    state.anatomy = await request;
  } catch (err) {
    $("anatomy-msg").innerHTML = errorHtml(err.message);
    return;
  }
  fill();
  renderAnatomyState();
  $("anatomy-msg").innerHTML = '<span class="status-ok">Gespeichert.</span>';
}

/** Vom Ergebnis zum Prompt eines Teils springen. */
export function editPart(id) {
  setOpen("anatomy", true);
  const el = [...document.querySelectorAll("#anatomy-list .part-edit")].find((x) => x.dataset.id === id);
  el?.scrollIntoView({ block: "center" });
  el?.querySelector('[data-field="prompt"]').focus({ preventScroll: true });
}

export function initAnatomy() {
  $("anatomy-list").addEventListener("click", (e) => { if (e.target.closest("[data-remove]")) e.target.closest(".part-edit").remove(); });
  $("anatomy-add").addEventListener("click", () => {
    const id = `teil-${Date.now().toString(36)}`;
    $("anatomy-list").insertAdjacentHTML("beforeend", card({ id, name: "", description: "",
      prompt: "Fasse die wichtigsten Angaben zusammen.\nDeute, was sie für einen Bieter bedeuten und was unklar bleibt.",
      question_prompt: "Achte auf mehrdeutige, widersprüchliche oder fehlende Angaben." }));
    $("anatomy-list").lastElementChild.querySelector("input").focus();
  });
  $("anatomy-save").addEventListener("click", () => apply(api.saveAnatomy(read())));
  $("anatomy-reset").addEventListener("click", () => {
    // zweiter Klick bestätigt, weil alle eigenen Prompts verloren gehen
    const b = $("anatomy-reset");
    if (b.dataset.sure) { delete b.dataset.sure; b.textContent = "Auf Standard zurücksetzen"; apply(api.resetAnatomy()); return; }
    b.dataset.sure = "1";
    b.textContent = "Wirklich? Eigene Prompts werden gelöscht";
    setTimeout(() => { delete b.dataset.sure; b.textContent = "Auf Standard zurücksetzen"; }, 4000);
  });
  $("anatomy-cancel").addEventListener("click", () => setOpen("anatomy", false));
  onOpen("anatomy", fill);
}
