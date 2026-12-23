// Deckblatt: Titel und die vom Admin angelegten Felder, befüllt aus den Unterlagen und von Hand änderbar
import { $, errorHtml, esc } from "../dom.js";
import { api } from "../api.js";
import { fillCover } from "../cover.js";
import { loadMenu } from "../menu.js";
import { hint, refs } from "../viewer/html.js";

const NO_FIELDS = "Noch keine Felder angelegt. Der Admin legt sie auf der Hauptseite unter „Opportunity File“ an, jeweils mit einer Frage an die Unterlagen.";

/** Herkunft eines Werts. */
export function origin(t, value, empty = "noch nicht ausgefüllt") {
  if (!value) return `<span class="hint">${empty}</span>`;
  if (value.edited) return '<span class="hint">von Hand eingetragen</span>';
  return value.text ? refs(t, value) : '<span class="hint">in den Unterlagen nicht gefunden</span>';
}

const fieldHtml = (t, f, value) => `<div class="cover-field"><label class="label" for="cv-${esc(f.id)}">${esc(f.name)}</label>
  <textarea id="cv-${esc(f.id)}" class="input" rows="1" maxlength="5000" data-cover="${esc(f.id)}" title="${esc(f.question)}">${esc(value?.text)}</textarea>
  <span class="cover-origin">${origin(t, value)}</span></div>`;

/** t: Daten des Opportunity Files, chatTender: dieselbe Ausschreibung in der Form für den Chat. */
export function initCover(id, t, fields, cover, chatTender) {
  const root = $("cover");
  let busy = false;

  function render() {
    const title = cover.title?.text || t.title;
    document.title = `${title} · Opportunity File`;
    root.innerHTML = `<span class="label">Opportunity File</span>
      <textarea class="input cover-title" rows="1" maxlength="1000" data-cover="title" aria-label="Titel">${esc(title)}</textarea>
      ${fields.length ? `<div class="cover-fields">${fields.map((f) => fieldHtml(t, f, cover[f.id])).join("")}</div>` : hint(NO_FIELDS)}
      <div id="cover-msg" class="msg"></div>
      ${fields.length ? `<div class="part-tools"><button class="secondary" type="button" data-fill>${fields.some((f) => cover[f.id]) ? "Felder neu ausfüllen" : "Felder ausfüllen"}</button></div>` : ""}`;
  }

  const message = (html) => { $("cover-msg").innerHTML = html; };

  /** Neuer Stand vom Server: nur Felder ersetzen, in denen gerade niemand schreibt. */
  function update(next) {
    cover = next;
    for (const f of fields) {
      const input = $(`cv-${f.id}`);
      if (input === document.activeElement) continue;
      input.value = cover[f.id]?.text ?? "";
      input.parentElement.querySelector(".cover-origin").innerHTML = origin(t, cover[f.id]);
    }
  }

  async function fill() {
    if (busy) return;
    busy = true;
    root.querySelector("[data-fill]").disabled = true;
    let result = "";
    try {
      const failed = await fillCover(id, chatTender, { onStep: (text) => message(`${esc(text)} …`), onCover: update });
      result = failed.map((x) => errorHtml(x)).join("<br>");
    } catch (err) {
      result = errorHtml(err.message);
    }
    busy = false;
    root.querySelector("[data-fill]").disabled = false;
    message(result);
  }

  root.addEventListener("click", (e) => { if (e.target.closest("[data-fill]")) fill(); });
  root.addEventListener("change", async (e) => {
    const field = e.target.dataset.cover;
    if (!field) return;
    try {
      const next = await api.saveCover(id, { field, text: e.target.value.trim(), edited: true });
      if (field === "title") { cover = next; render(); loadMenu(); } else update(next);
    } catch (err) {
      message(errorHtml(`Nicht gespeichert: ${err.message}`));
    }
  });
  render();
}
