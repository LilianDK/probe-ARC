// Gemeinsames der Abschnitte, in denen der Admin etwas ändert: speichern und melden, Listen von Einträgen bearbeiten
import { $, errorHtml, okHtml } from "../dom.js";
import { state } from "../state.js";
import { onOpen, setOpen, settled } from "./accordion.js";

/** Aktion mit Speichern ausführen, danach steht das Ergebnis im Meldungsfeld. */
export async function saving(message, action, done = "Gespeichert.") {
  try {
    await action();
  } catch (err) {
    $(message).innerHTML = errorHtml(err.message);
    return;
  }
  $(message).innerHTML = okHtml(done);
  const section = $(message).closest(".acc-item");
  if (section) settled(section.dataset.acc);
}

/** Knöpfe eines Abschnitts verbinden. id: Anfang der Kennungen im HTML, fill: Felder mit dem gespeicherten Stand füllen. */
export function initEditor(section, id, { fill, save }) {
  $(`${id}-save`).addEventListener("click", save);
  $(`${id}-cancel`).addEventListener("click", () => setOpen(section, false));
  onOpen(section, fill);
}

/** Abschnitt mit einem einzelnen Text. field: Stelle in state mit {text, default}, request(Text) speichert, ein leerer Text setzt auf den Standard zurück. */
export function textEditor(section, id, field, request, done) {
  const renderState = () => { $(`${id}-state`).textContent = state[field].text === state[field].default ? "Standard" : "Angepasst"; };
  const show = () => { $(`${id}-text`).value = state[field].text; };
  const save = (text) => saving(`${id}-msg`, async () => {
    state[field] = await request(text);
    show();
    renderState();
  }, done);
  const init = () => {
    initEditor(section, id, { fill: () => { show(); $(`${id}-msg`).textContent = ""; }, save: () => save($(`${id}-text`).value) });
    $(`${id}-reset`).addEventListener("click", () => save(""));
  };
  return { init, renderState };
}

// ---------- Listen: jeder Eintrag ist ein Element .part-edit mit seiner Kennung in data-id ----------
export const newId = (prefix) => `${prefix}-${crypto.getRandomValues(new Uint32Array(2)).join("-")}`;

/** Knöpfe zum Verschieben und Entfernen, what: z. B. "Feld". */
export const moveButton = (what) => `<button class="icon" type="button" data-admin data-up title="Nach oben" aria-label="${what} nach oben">↑</button>`;
export const removeButton = (what) => `<button class="icon" type="button" data-admin data-remove title="${what} entfernen" aria-label="${what} entfernen">✕</button>`;

export function initList(list) {
  $(list).addEventListener("click", (e) => {
    const entry = e.target.closest(".part-edit");
    if (e.target.closest("[data-remove]")) entry.remove();
    if (e.target.closest("[data-up]")) entry.previousElementSibling?.before(entry);
  });
}

export const entriesIn = (list) => [...$(list).querySelectorAll(".part-edit")];

/** Eintrag anhängen und sein erstes Feld dieser Art anwählen. Ein Hinweis auf die leere Liste verschwindet. */
export function addEntry(list, html, field = "input") {
  $(list).querySelector(":scope > .hint")?.remove();
  $(list).insertAdjacentHTML("beforeend", html);
  $(list).lastElementChild.querySelector(field).focus();
}

/** Kennung und alle Felder mit data-field. */
export const readFields = (entry) => ({
  id: entry.dataset.id,
  ...Object.fromEntries([...entry.querySelectorAll("[data-field]")].map((x) => [x.dataset.field, x.value.trim()])),
});
