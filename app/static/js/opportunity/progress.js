// Bearbeitungsstände: Haken, Notiz und Kategorie je Eintrag. Sie liegen auf dem Server und gelten für alle.
// Ein Eintrag hängt an Bereich (section) und Text, damit er eine neue Auswertung übersteht.
import { $, esc, errorHtml } from "../dom.js";
import { api } from "../api.js";

const entries = new Map();
let fileId = null;
let queue = Promise.resolve();   // nacheinander speichern, damit der letzte Stand gewinnt

const key = (section, text) => `${section}|${text}`;

export function loadProgress(id, list) {
  fileId = id;
  list.forEach((x) => entries.set(key(x.section, x.text), x));
}

export const entryOf = (section, text) => entries.get(key(section, text)) || { section, text, done: false, note: "", category: "" };
export const entriesOf = (sections) => [...entries.values()].filter((x) => sections.includes(x.section));

// ---------- Eingabefelder, gleich in allen Ansichten ----------
/** Kennzeichnet das Element, zu dem die Felder gehören. */
export const rowAttributes = (section, text) => `data-section="${esc(section)}" data-text="${esc(text)}"`;
export const checkHtml = (e) => `<input type="checkbox" data-done aria-label="Erledigt"${e.done ? " checked" : ""}>`;
export const noteHtml = (e) => `<input class="input" type="text" data-note maxlength="2000" placeholder="Zuständig, Notiz" aria-label="Zuständig, Notiz" value="${esc(e.note)}">`;
export const MESSAGE = '<span class="task-msg"></span>';

/** Listenpunkt mit Haken und Notizfeld. html ist die Anzeige des Eintrags. */
export function taskHtml(section, text, html) {
  const e = entryOf(section, text);
  return `<li class="task" ${rowAttributes(section, text)}>${checkHtml(e)}<div class="task-text">${html}</div>${noteHtml(e)}${MESSAGE}</li>`;
}

/** Ein Feld geändert: merken und speichern. Liefert den neuen Stand. */
export function save(row, change) {
  const entry = { ...entryOf(row.dataset.section, row.dataset.text), ...change };
  entries.set(key(entry.section, entry.text), entry);
  queue = queue.then(async () => {
    const message = row.querySelector(".task-msg");
    try {
      await api.saveProgress(fileId, entry);
      message.innerHTML = "";
    } catch (err) {
      message.innerHTML = errorHtml(`Nicht gespeichert: ${err.message}`);
      if (!row.isConnected) $("worklist-msg").innerHTML = message.innerHTML;   // Zeile wurde inzwischen neu gezeichnet
    }
  });
}

/** Zähler wie „3 von 12 erledigt“. Gezählt wird, was im nächsten [data-group] oder Abschnitt steht. */
export function renderCounts() {
  document.querySelectorAll("[data-tasks]").forEach((el) => {
    const boxes = [...el.closest("[data-group], section").querySelectorAll("[data-done]")];
    const done = boxes.filter((b) => b.checked).length;
    el.textContent = `${done} von ${boxes.length} erledigt`;
    el.classList.toggle("all-done", boxes.length > 0 && done === boxes.length);
  });
}

export function initProgress() {
  renderCounts();
  $("sections").addEventListener("change", (e) => {
    const row = e.target.closest("[data-section]");
    if (!row) return;
    if ("done" in e.target.dataset) save(row, { done: e.target.checked });
    if ("note" in e.target.dataset) save(row, { note: e.target.value.trim() });
    renderCounts();
  });
}
