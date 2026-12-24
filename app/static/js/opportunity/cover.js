// Bid-Deckblatt: Titel und die vom Admin angelegten Felder, befüllt aus den Unterlagen und von Hand änderbar.
// In der Admin-Sicht lassen sich die Felder hier auch anlegen und ändern.
import { $, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { placed, sheetHtml } from "../cover-layout.js";
import { fillCover } from "../file-questions.js";
import { loadMenu } from "../menu.js";
import { hint } from "../html.js";
import { addField, fieldsIn, initFields, saveFields, showFields } from "../panels/cover-fields.js";
import { state } from "../state.js";
import { filler, origin, showValue } from "./filling.js";
import { openSide } from "./side.js";

const NO_FIELDS = "Das Bid-Deckblatt hat noch keine Felder. Zum Anlegen oben rechts zur Admin-Sicht wechseln.";
const NO_FIELDS_ADMIN = "Das Bid-Deckblatt hat noch keine Felder. Legen Sie fest, was darauf stehen soll, zum Beispiel Vergabeart oder Laufzeit.";

const EDITOR = `<p class="hint">Jedes Feld hat eine Frage, die der Chat aus den Unterlagen beantwortet. Die Felder gelten für alle Ausschreibungen dieser Installation.
  Das Deckblatt hat zwei Spalten: 1 steht links, 2 rechts und 3 über beide Spalten. Innerhalb einer Spalte gilt die Reihenfolge der Liste.</p>
  <div id="cover-list"></div>
  <button class="secondary" type="button" data-add>Feld hinzufügen</button>`;
const EDITOR_FOOT = `<div class="panel-foot"><button class="ghost" type="button" data-cancel>Abbrechen</button>
  <button class="primary" type="button" data-save>Speichern</button></div>`;

const originHtml = (t, value) => origin(t, value, "noch nicht ausgefüllt");

const fieldHtml = (t, f, value, place) => `<div class="cover-field" ${place}><label class="label" for="cv-${esc(f.id)}">${esc(f.name)}</label>
  <textarea id="cv-${esc(f.id)}" class="input" rows="1" maxlength="5000" data-cover="${esc(f.id)}" title="${esc(f.question)}">${esc(value?.text)}</textarea>
  <span class="cover-origin">${originHtml(t, value)}</span></div>`;

/** t: Daten des Opportunity Files, chatTender: dieselbe Ausschreibung in der Form für den Chat.
    Liefert eine Funktion, die nach einem Wechsel der Sicht aufzurufen ist. */
export function initCover(id, t, fields, cover, chatTender) {
  const root = $("cover");
  let editing = false;
  let busy = false;

  const title = () => cover.title?.text || t.title;
  const showTitle = () => { document.title = `${title()} · Opportunity File`; };
  const button = (kind, attribute, text) => `<button class="${kind}" type="button" ${attribute}${busy ? " disabled" : ""}>${text}</button>`;

  function valuesHtml() {
    if (!fields.length) return hint(state.admin ? NO_FIELDS_ADMIN : NO_FIELDS);
    const places = placed(fields);
    return `<div class="cover-grid">${fields.map((f, i) => fieldHtml(t, f, cover[f.id], places[i])).join("")}</div>`;
  }

  const toolsHtml = () => `<div class="part-tools">
    ${fields.length ? button("secondary", "data-fill", fields.some((f) => cover[f.id]) ? "Felder neu ausfüllen" : "Felder ausfüllen") : ""}
    ${button(fields.length ? "ghost" : "primary", "data-edit data-admin", fields.length ? "Deckblatt bearbeiten" : "Deckblatt anlegen")}</div>`;

  /** Vorschau rechts, auch mit dem, was gerade erst eingetippt wird. */
  function preview() {
    const text = (f) => $(`cv-${f.id}`)?.value ?? cover[f.id]?.text;
    $("pane-cover").innerHTML = sheetHtml(root.querySelector(".cover-title").value || title(),
      (editing ? fieldsIn() : fields).map((f) => ({ ...f, text: text(f), note: originHtml(t, cover[f.id]) })));
  }

  function render() {
    showTitle();
    root.innerHTML = `<span class="label">Opportunity File</span>
      <textarea class="input cover-title" rows="1" maxlength="1000" data-cover="title" aria-label="Titel">${esc(title())}</textarea>
      ${editing ? EDITOR : valuesHtml()}
      <div id="cover-msg" class="msg"></div>
      ${editing ? EDITOR_FOOT : toolsHtml()}`;
  }

  const message = (html) => { $("cover-msg").innerHTML = html; };

  /** Neuer Stand vom Server: nur Felder ersetzen, in denen gerade niemand schreibt. */
  function update(next) {
    cover = next;
    if (editing) return;
    for (const f of fields) showValue($(`cv-${f.id}`), cover[f.id]?.text, originHtml(t, cover[f.id]));
    preview();
  }

  const fill = filler({ message, onBusy: (value) => {
    busy = value;
    root.querySelectorAll("[data-fill], [data-edit]").forEach((b) => { b.disabled = busy; });
  } });

  function close() {
    editing = false;
    render();
    preview();
  }

  /** Felder bearbeiten, immer ab dem Stand vom Server: Er gilt für alle Ausschreibungen und kann sich geändert haben. */
  async function edit() {
    fields = await api.getCoverFields();
    if (!state.admin || busy) return;
    editing = true;
    render();
    initFields(preview);
    showFields(fields);
    openSide("cover");
    if (!fields.length) addField();
  }

  async function save() {
    fields = await saveFields();
    close();
    message(okHtml(fields.length ? "Gespeichert. „Felder ausfüllen“ beantwortet die Fragen aus den Unterlagen." : "Gespeichert."));
  }

  const actions = { "[data-fill]": () => fill((onStep) => fillCover(id, chatTender, { onStep, onCover: update })),
    "[data-edit]": edit, "[data-add]": addField, "[data-cancel]": close, "[data-save]": save };

  root.addEventListener("click", async (e) => {
    const action = Object.keys(actions).find((selector) => e.target.closest(selector));
    if (!action) return;
    try {
      await actions[action]();
    } catch (err) {
      message(errorHtml(err.message));
    }
  });
  root.addEventListener("input", (e) => { if (e.target.dataset.cover) preview(); });
  root.addEventListener("change", async (e) => {
    const field = e.target.dataset.cover;
    if (!field) return;
    try {
      update(await api.saveCover(id, { field, text: e.target.value.trim(), edited: true }));
      if (field !== "title") return;
      showTitle();
      root.querySelector(".cover-title").value = title();
      preview();
      loadMenu();
    } catch (err) {
      message(errorHtml(`Nicht gespeichert: ${err.message}`));
    }
  });
  render();
  preview();
  return () => { if (editing || !fields.length) close(); };
}
