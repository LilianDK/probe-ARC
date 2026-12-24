// Fragenkatalog: Der Admin lädt eine Datei hoch oder pflegt die Fragen hier. Erst „Speichern“ macht sie gültig
import { $, count, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { disabled, locked } from "./access.js";
import { addEntry, entriesIn, initEditor, initList, moveButton, newId, removeButton, saving } from "./editor.js";

export function renderCatalogState() { $("catalog-count").textContent = state.catalog.length; }

const row = (q) => `<div class="part-edit" data-id="${esc(q.id)}">
  <div class="part-edit-head">
    <input class="input" data-topic value="${esc(q.topic)}" maxlength="100" placeholder="Thema, darf leer bleiben" aria-label="Thema"${locked()}>
    ${moveButton("Frage")}
    ${removeButton("Frage")}
  </div>
  <textarea class="input" data-question rows="2" maxlength="1500" placeholder="z. B. Gibt es eine Obergrenze für die Haftung?" aria-label="Frage"${locked()}>${esc(q.question)}</textarea>
  <label class="check"><input type="checkbox" data-needs${q.needs_reference ? " checked" : ""}${disabled()}> Mit Referenzdokument beantworten</label>
  <div data-reference-box${q.needs_reference ? "" : " hidden"}>
    <label>Text des Referenzdokuments <span class="no-source" data-missing${q.reference ? " hidden" : ""}>fehlt noch, die Frage wird nicht gestellt</span>
      <textarea class="input" data-reference rows="6" placeholder="Text hier einfügen"${locked()}>${esc(q.reference)}</textarea></label>
  </div>
</div>`;

const NONE = '<p class="hint">Noch keine Fragen hinterlegt.</p>';
const message = (html) => { $("catalog-msg").innerHTML = html; };
const show = (questions) => { $("catalog-list").innerHTML = questions.map(row).join("") || NONE; };

function fill() {
  show(state.catalog);
  message("");
}

const read = () => entriesIn("catalog-list").map((el) => ({
  id: el.dataset.id, topic: el.querySelector("[data-topic]").value.trim(), question: el.querySelector("[data-question]").value.trim(),
  needs_reference: el.querySelector("[data-needs]").checked, reference: el.querySelector("[data-reference]").value.trim() }));

/** Fragen aus der Datei an die Liste anhängen. Was schon darin steht, kommt nicht doppelt. */
async function load(file) {
  message(`${esc(file.name)} wird gelesen …`);
  $("catalog-pick").disabled = true;
  try {
    const { questions, notes } = await api.readCatalog(file);
    const present = read();
    const texts = new Set(present.map((q) => q.question.toLowerCase()));
    const ids = new Set(present.map((q) => q.id));
    const added = questions.filter((q) => !texts.has(q.question.toLowerCase())).map((q) => (ids.has(q.id) ? { ...q, id: newId("frage") } : q));
    if (questions.length > added.length) notes.push(`${questions.length - added.length} schon in der Liste`);
    show([...present, ...added]);
    message(okHtml(`${file.name}: ${count(added.length, "neue Frage", "neue Fragen")}${added.length ? ". Bitte durchsehen und speichern" : ""}.`)
      + (notes.length ? ` Weggelassen: ${esc(notes.join(", "))}.` : ""));
  } catch (err) {
    message(errorHtml(`${file.name}: ${err.message}`));
  }
  $("catalog-pick").disabled = false;
}

const save = () => saving("catalog-msg", async () => {
  state.catalog = await api.saveCatalog(read());
  fill();
  renderCatalogState();
}, "Gespeichert. Neue Auswertungen beantworten die Fragen von selbst, vorhandene Opportunity Files über „Offene Fragen beantworten“.");

export function initCatalog() {
  initEditor("catalog", "catalog", { fill, save });
  initList("catalog-list");
  $("catalog-list").addEventListener("input", (e) => {
    const box = e.target.closest(".part-edit").querySelector("[data-reference-box]");
    if ("needs" in e.target.dataset) box.hidden = !e.target.checked;
    if ("reference" in e.target.dataset) box.querySelector("[data-missing]").hidden = Boolean(e.target.value.trim());
  });
  $("catalog-pick").addEventListener("click", () => $("catalog-file").click());
  $("catalog-file").addEventListener("change", (e) => { if (e.target.files[0]) load(e.target.files[0]); e.target.value = ""; });
  $("catalog-clear").addEventListener("click", () => { show([]); message("Liste geleert. Das gilt erst nach dem Speichern."); });
  $("catalog-add").addEventListener("click", () => addEntry("catalog-list",
    row({ id: newId("frage"), topic: "", question: "", needs_reference: false, reference: "" }), "textarea"));
}
