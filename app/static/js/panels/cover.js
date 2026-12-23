// Opportunity Files einstellen: Name und Kategorien der Arbeitsliste und Felder des Deckblatts mit ihrer Frage an die Unterlagen
import { $, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { locked } from "./access.js";
import { onOpen, setOpen } from "./accordion.js";

export function renderCoverState() { $("cover-count").textContent = state.coverFields.length; }

const card = (f) => `<div class="part-edit" data-id="${esc(f.id)}">
  <div class="part-edit-head">
    <input class="input" data-field="name" value="${esc(f.name)}" maxlength="100" placeholder="Name des Feldes, z. B. Vergabeart" aria-label="Name des Feldes"${locked()}>
    <button class="icon" type="button" data-admin data-up title="Nach oben" aria-label="Feld nach oben">↑</button>
    <button class="icon" type="button" data-admin data-remove title="Feld entfernen" aria-label="Feld entfernen">✕</button>
  </div>
  <label>Frage an die Unterlagen<textarea class="input" data-field="question" rows="2" maxlength="1500" placeholder="z. B. Welches Vergabeverfahren wird angewendet?"${locked()}>${esc(f.question)}</textarea></label>
</div>`;

// Welche Einträge der Auswertung in eine Kategorie kommen: Teile der Anatomie und Bestandteile des Berichts
const sourceOptions = () => [...state.anatomy.map((p) => [p.id, p.name]), ["kind:deliverables", "Deliverables"], ["kind:kompetenzen", "Kompetenzen"], ["kind:nachweise", "Nachweise"], ["rest", "alles Übrige"]];

const check = (attributes, on, text) => `<label class="check"><input type="checkbox" ${attributes}${on ? " checked" : ""}${state.admin ? "" : " disabled"}> ${esc(text)}</label>`;

const categoryRow = (c) => `<div class="part-edit category" data-id="${esc(c.id)}"><div class="part-edit-head">
  <input class="input" data-name value="${esc(c.name)}" maxlength="100" placeholder="Name der Kategorie" aria-label="Name der Kategorie"${locked()}>
  <button class="icon" type="button" data-admin data-up title="Nach oben" aria-label="Kategorie nach oben">↑</button>
  <button class="icon" type="button" data-admin data-remove title="Kategorie entfernen" aria-label="Kategorie entfernen">✕</button></div>
  <label>Kurzbeschreibung in der Auswahl<input class="input" data-description value="${esc(c.description)}" maxlength="200"${locked()}></label>
  ${check("data-preset", c.preset, "In neuen Opportunity Files vorausgewählt")}
  <label>Wonach die KI die Unterlagen durchsucht<textarea class="input" data-task rows="3" maxlength="2000" placeholder="Leer = Unterlagen für diese Kategorie nicht durchsuchen"${locked()}>${esc(c.task)}</textarea></label>
  <label>Bezeichnung einer eigenen Zeile<input class="input" data-entry value="${esc(c.entry)}" maxlength="40" placeholder="Eintrag"${locked()}></label>
  <div class="checks" role="group" aria-label="Einträge der Auswertung"><span class="hint">Einträge der Auswertung aus:</span>${sourceOptions().map(([id, name]) => check(`data-source="${esc(id)}"`, c.sources.includes(id), name)).join("")}</div></div>`;

const readCategories = () => [...document.querySelectorAll("#category-list .category")].map((el) => {
  const value = (field) => el.querySelector(`[data-${field}]`).value.trim();
  return { id: el.dataset.id, name: value("name"), description: value("description"), preset: el.querySelector("[data-preset]").checked, task: value("task"), entry: value("entry"),
    sources: [...el.querySelectorAll("[data-source]:checked")].map((x) => x.dataset.source) };
});

/** Knöpfe zum Verschieben und Entfernen in einer Liste. */
export function initList(list, row) {
  $(list).addEventListener("click", (e) => {
    const el = e.target.closest(row);
    if (e.target.closest("[data-remove]")) el.remove();
    if (e.target.closest("[data-up]")) el.previousElementSibling?.before(el);
  });
}

const NONE = '<p class="hint">Noch keine Felder angelegt. Das Deckblatt zeigt nur den Titel.</p>';

function fill() {
  $("cover-list").innerHTML = state.coverFields.map(card).join("") || NONE;
  $("category-list").innerHTML = state.worklist.categories.map(categoryRow).join("");
  $("worklist-name").value = state.worklist.text;
  $("worklist-name").placeholder = state.worklist.default;
  $("cover-msg").textContent = "";
}

const read = () => [...document.querySelectorAll("#cover-list .part-edit")].map((el) => ({
  id: el.dataset.id,
  ...Object.fromEntries([...el.querySelectorAll("[data-field]")].map((x) => [x.dataset.field, x.value.trim()])),
}));

async function save() {
  try {
    state.coverFields = await api.saveCoverFields(read());
    state.worklist = await api.saveWorklist($("worklist-name").value, readCategories());
  } catch (err) {
    $("cover-msg").innerHTML = errorHtml(err.message);
    return;
  }
  fill();
  renderCoverState();
  $("cover-msg").innerHTML = okHtml("Gespeichert. Name und Kategorien gelten sofort. Neue Auswertungen füllen die Felder von selbst, vorhandene Opportunity Files über „Felder ausfüllen“.");
}

export function initCoverFields() {
  initList("cover-list", ".part-edit");
  initList("category-list", ".category");
  $("category-add").addEventListener("click", () => {
    $("category-list").insertAdjacentHTML("beforeend", categoryRow({ id: `kat-${Date.now().toString(36)}`, name: "", description: "", preset: true, sources: [], task: "", entry: "" }));
    $("category-list").lastElementChild.querySelector("input").focus();
  });
  $("category-reset").addEventListener("click", () => { $("category-list").innerHTML = state.worklist.default_categories.map(categoryRow).join(""); });
  $("cover-add").addEventListener("click", () => {
    $("cover-list").querySelector(".hint")?.remove();
    $("cover-list").insertAdjacentHTML("beforeend", card({ id: `feld-${Date.now().toString(36)}`, name: "", question: "" }));
    $("cover-list").lastElementChild.querySelector("input").focus();
  });
  $("cover-save").addEventListener("click", save);
  $("cover-cancel").addEventListener("click", () => setOpen("cover", false));
  onOpen("cover", fill);
}
