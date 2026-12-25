// Ansicht rechts: Reiter Überblick, Einstufung, Anatomie, Dokument und Chat der gewählten Ausschreibung.
// Solange der Abschnitt „Bid-Deckblatt“ offen ist, gibt es dazu den Reiter „Deckblatt“, auch ohne Ausschreibung.
import { $ } from "../dom.js";
import { state } from "../state.js";
import { analyze, rebuildReport, rewritePart } from "../analysis/index.js";
import { editPart } from "../panels/anatomy.js";
import { mountChat } from "../chat.js";
import { openReport } from "../report.js";
import { anatomyHtml, closeParts, initAnatomyPane } from "./anatomy.js";
import { renderDocument } from "./document.js";
import { downloadDocuments } from "./export.js";
import { passage } from "../html.js";
import { overviewHtml } from "./overview.js";
import { fillEntry } from "../spotter-form.js";
import { initSpotter } from "./spotter.js";
import { verdictHtml } from "./verdict.js";

const TABS = ["overview", "verdict", "anatomy", "doc", "chat", "cover"];
let tab = "overview";
let cite = null;   // angezeigte Fundstelle: {document, location, text}
let chat;          // Reiter „Chat“ (chat.js)

const current = () => state.tenders.find((t) => t.id === state.selectedId);

export function showTender(t) {
  if (t?.id !== state.selectedId) {
    tab = "overview";
    cite = null;
    if (t) t.exportError = null;
    closeParts();
    $("pane-doc").innerHTML = "";
  }
  state.selectedId = t ? t.id : null;
  document.querySelectorAll("#res-rows tr").forEach((tr) => tr.classList.toggle("selected", tr.dataset.id === state.selectedId));
  renderViewer();
}

function openTab(name) { tab = name; renderViewer(); }

/** Vorschau des Bid-Deckblatts zeigen oder erneuern. */
export function openCover(html) {
  $("pane-cover").innerHTML = html;
  $("tab-cover").hidden = false;
  openTab("cover");
}

export function closeCover() {
  $("tab-cover").hidden = true;
  if (tab === "cover") openTab("overview");
}

function openCite(x) {
  cite = x;
  $("pane-doc").innerHTML = "";
  openTab("doc");
}

/** Nur bei Änderungen neu aufbauen, damit laufende Eingaben und die Scrollposition erhalten bleiben. */
const shown = {};
function setHtml(id, t, html) {
  if (shown[id]?.t === t && shown[id].entry === t.entry && shown[id].html === html) return false;
  shown[id] = { t, html, entry: t.entry };
  $(id).innerHTML = html;
  return true;
}

export function renderViewer() {
  const t = current();
  const cover = tab === "cover";
  $("viewer-kind").textContent = cover ? "Bid-Deckblatt" : "Ausschreibung";
  $("viewer-title").textContent = cover ? "Vorschau als A4-Blatt" : t?.name ?? "–";
  $("viewer-id").textContent = t && !cover ? t.id : "";
  $("viewer-empty").hidden = !!t || cover;
  $("tabs").hidden = !t;
  document.querySelectorAll(".tab").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));
  TABS.forEach((name) => { $(`pane-${name}`).hidden = tab !== name || (!t && !cover); });
  if (!t) return;
  if (setHtml("pane-overview", t, overviewHtml(t))) fillEntry($("pane-overview"), t.entry);
  setHtml("pane-verdict", t, verdictHtml(t));
  setHtml("pane-anatomy", t, anatomyHtml(t));
  chat.show(t);
  if (tab === "doc" && !$("pane-doc").innerHTML) renderDocument(t, cite);  // nicht bei jedem Fortschritt neu laden
}

/** Aktion ausführen und ihre Fehlermeldung unter t[errorKey] anzeigen. */
async function tryAction(t, errorKey, action) {
  t[errorKey] = null;
  try {
    await action(t);
  } catch (err) {
    t[errorKey] = err.message;
  }
  renderViewer();
}

function openEvidence(t, number) {
  const e = t.result.evidence.find((x) => x.number === number);
  if (e) openCite({ ...e, text: e.quote });
}

function openClause(t, { finding, list, index }) {
  const clause = t.parts.find((p) => p.id === finding)[list][Number(index)];
  openCite({ ...passage(t, clause.sources[0]), text: clause.quote });
}

// data-Attribut eines Knopfs in der Ansicht -> Aktion
const ACTIONS = {
  tab: (t, d) => openTab(d.tab),
  evidence: (t, d) => openEvidence(t, Number(d.evidence)),
  finding: openClause,
  passage: (t, d) => openCite(passage(t, Number(d.passage))),
  edit: (t, d) => editPart(d.edit),
  rewrite: (t, d) => rewritePart(t, d.rewrite),
  report: (t) => tryAction(t, "reportError", openReport),
  rebuild: rebuildReport,
  again: analyze,
  export: (t) => tryAction(t, "exportError", downloadDocuments),
};

export function initViewer() {
  initSpotter(current, renderViewer);
  initAnatomyPane();
  chat = mountChat($("pane-chat"), { onSource: openCite });
  document.querySelector(".viewer").addEventListener("click", (e) => {
    const t = current();
    const button = e.target.closest("button");
    if (!t || !button) return;
    const name = Object.keys(ACTIONS).find((key) => key in button.dataset);
    if (name) ACTIONS[name](t, button.dataset);
  });
  $("pane-doc").addEventListener("change", (e) => {
    const t = current();
    if (e.target.matches("select") && t) openCite({ document: t.docs[e.target.value].name, location: "", text: "" });
  });
}
