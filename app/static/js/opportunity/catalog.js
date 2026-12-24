// Fragenkatalog des Admins mit den Antworten zu dieser Ausschreibung, von Hand änderbar
import { $, count, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { answersFor, fillCatalog, isWaiting, verdictPhase } from "../file-questions.js";
import { hint, label, refs } from "../html.js";
import { filler, origin, showValue } from "./filling.js";

const EMPTY = "Noch kein Fragenkatalog hinterlegt. Der Admin lädt ihn auf der Hauptseite unter „Fragenkatalog“ hoch.";
const MARK = '<span class="risk">Referenzdokument</span>';
const REMOVED = "Nicht mehr im Katalog";

/** file: Opportunity File vom Server, catalog: Fragen des Admins, chatTender: dieselbe Ausschreibung in der Form für den Chat.
    onReference({location, text}): Klick auf eine Stelle des Referenzdokuments. */
export function initCatalog(id, file, catalog, chatTender, onReference) {
  const root = $("catalog");
  const t = file.data;
  let { answers, phase: chosen } = file;   // chosen: von Hand gewählt, leer = Einstufung der KI
  const phase = () => chosen || verdictPhase(t.verdict);
  const answerOf = (q) => answersFor(phase(), t.verdict)(q, answers);
  let busy = false;
  // Von Hand Eingetragenes bleibt sichtbar, auch wenn der Admin die Frage entfernt
  const known = new Set(catalog.map((q) => q.id));
  const questions = [...catalog, ...Object.entries(answers).filter(([key, a]) => a.edited && !known.has(key))
    .map(([key, a]) => ({ id: key, topic: REMOVED, question: a.question, needs_reference: false }))];

  const isUnsuitable = (q) => Boolean(answerOf(q)?.unsuitable);
  const isOpen = (q) => !answerOf(q)?.text && !isUnsuitable(q);

  function originHtml(q) {
    const a = answerOf(q);
    if (a?.unsuitable) return `<span><span class="risk unsuitable">Passt nicht in die RFI-Phase</span> ${esc(a.unsuitable)}</span>`;
    const changed = a && a.question !== q.question ? `<span class="hint">Die Frage lautete damals: ${esc(a.question)}</span>` : "";
    if (!a && isWaiting(q)) return '<span class="no-source">Wartet auf den Text des Referenzdokuments. Der Admin fügt ihn im Fragenkatalog ein.</span>';
    if (!a?.references.length || a.edited) return origin(t, a, "noch nicht beantwortet") + changed;
    const own = a.references.map((r, i) => `<button class="ref" type="button" data-reference="${i}" title="${esc(`Referenzdokument, ${r.location}`)}">[R${i + 1}]</button>`).join("");
    return `<span class="hint">Ausschreibung:</span> ${a.sources.length ? refs(t, a) : '<span class="hint">keine Stelle</span>'} <span class="hint">Referenzdokument:</span> ${own}`;
  }

  const rowHtml = (q, i) => `<div class="qa" data-row="${i}"><label for="qa-${i}">${esc(q.question)}${q.needs_reference ? ` ${MARK}` : ""}</label>
    <textarea id="qa-${i}" class="input" rows="1" maxlength="5000" placeholder="Antwort">${esc(answerOf(q)?.text)}</textarea>
    <span class="cover-origin">${originHtml(q)}</span></div>`;

  function groupsHtml() {
    const topics = [...new Set(questions.map((q) => q.topic))];
    return topics.map((topic) => `<div class="qa-group">${topic || topics.length > 1 ? label(esc(topic || "Ohne Thema")) : ""}
      ${questions.map((q, i) => (q.topic === topic ? rowHtml(q, i) : "")).join("")}</div>`).join("");
  }

  const message = (html) => { $("catalog-msg").innerHTML = html; };

  function renderState() {
    const open = questions.filter(isOpen).length;
    const unsuitable = questions.filter(isUnsuitable).length;
    $("catalog-state").textContent = `${questions.length - open - unsuitable} von ${questions.length} beantwortet`
      + (unsuitable ? `, ${count(unsuitable, "passt", "passen")} nicht in die RFI-Phase` : "");
    $("catalog-phase").textContent = chosen ? "von Hand gewählt" : phase() ? "laut Einstufung der KI" : "Die Einstufung ist nicht eindeutig, bitte wählen.";
    root.querySelectorAll("[data-ask], [name=phase]").forEach((b) => { b.disabled = busy; });
    root.querySelector('[data-ask="missing"]').hidden = catalog.every((q) => isWaiting(q) || answerOf(q));
  }

  /** Nur beim Umschalten filtern, sonst verschwände eine Frage direkt nach dem Eintragen. */
  function filter() {
    const only = $("catalog-open").checked;
    root.querySelectorAll("[data-row]").forEach((el) => { el.hidden = only && !isOpen(questions[el.dataset.row]); });
    root.querySelectorAll(".qa-group").forEach((el) => { el.hidden = !el.querySelector("[data-row]:not([hidden])"); });
  }

  /** Neuer Stand vom Server: nur Antworten ersetzen, in denen gerade niemand schreibt. */
  function update(next) {
    answers = next;
    questions.forEach((q, i) => showValue($(`qa-${i}`), answerOf(q)?.text, originHtml(q)));
    renderState();
  }

  /** Vorschläge der KI gelten je Phase. Die der anderen bleiben gespeichert, bis neue sie ersetzen. */
  async function choosePhase(value) {
    try {
      chosen = (await api.savePhase(id, value)).phase;
      update(answers);
      message(root.querySelector('[data-ask="missing"]').hidden ? "" : okHtml(`${value} gewählt. „Offene Fragen beantworten“ erstellt die Vorschläge dafür.`));
    } catch (err) {
      root.querySelectorAll("[name=phase]").forEach((x) => { x.checked = x.value === phase(); });
      message(errorHtml(`Nicht gespeichert: ${err.message}`));
    }
  }

  const fill = filler({ message, onBusy: (value) => { busy = value; renderState(); } });

  if (!questions.length) { root.innerHTML = hint(EMPTY); return; }
  root.innerHTML = `<fieldset class="phase"><legend>Art der Ausschreibung</legend>
      ${["RFI", "RFP"].map((x) => `<label class="check"><input type="radio" name="phase" value="${x}"${phase() === x ? " checked" : ""}> ${x}</label>`).join("")}
      <span id="catalog-phase" class="hint"></span></fieldset>
    <div class="qa-tools"><strong id="catalog-state"></strong>
      <label class="check"><input id="catalog-open" type="checkbox"> Nur offene zeigen</label></div>
    ${groupsHtml()}
    <div id="catalog-msg" class="msg" role="status"></div>
    <div class="part-tools"><button class="secondary" type="button" data-ask="missing">Offene Fragen beantworten</button>
      ${catalog.length ? '<button class="ghost" type="button" data-ask="all" title="Von Hand eingetragene Antworten bleiben stehen">Alle neu beantworten</button>' : ""}</div>`;
  renderState();
  $("catalog-open").addEventListener("change", filter);
  root.addEventListener("click", (e) => {
    const button = e.target.closest("[data-ask]");
    if (button) fill((onStep) => fillCatalog(id, chatTender, { missing: button.dataset.ask === "missing", onStep, onAnswers: update }));
    const ref = e.target.closest("[data-reference]");
    if (ref) onReference(answerOf(questions[ref.closest("[data-row]").dataset.row]).references[ref.dataset.reference]);
  });
  root.addEventListener("change", async (e) => {
    if (e.target.name === "phase") { choosePhase(e.target.value); return; }
    const row = e.target.closest("textarea") && e.target.closest("[data-row]");
    if (!row) return;
    const { id: field, topic, question } = questions[row.dataset.row];
    try {
      update(await api.saveAnswer(id, { field, topic: topic === REMOVED ? "" : topic, question, text: e.target.value.trim(), edited: true }));
    } catch (err) {
      message(errorHtml(`Nicht gespeichert: ${err.message}`));
    }
  });
}
