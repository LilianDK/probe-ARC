// Ansicht rechts: Überblick, Einstufung mit Belegen, Anatomie, Dokument mit Fundstelle
import { $, esc, errorHtml } from "./dom.js";
import { api } from "./api.js";
import { state, VERDICTS } from "./state.js";
import { analyze, rebuildReport, rewritePart } from "./analyze.js";
import { editPart } from "./anatomy.js";
import { openReport, reportData } from "./report.js";
import { fillEntry, initSpotter, spotterHtml } from "./spotter.js";

let tab = "overview";
let cite = null;          // angezeigte Fundstelle: {document, location, text}
let docUrl = null;
let exportError = "";
const openParts = new Set();

const current = () => state.tenders.find((t) => t.id === state.selectedId);
const place = (x) => `${x.document}${x.location ? `, ${x.location}` : ""}`;

export function showTender(t) {
  if (t?.id !== state.selectedId) { tab = "overview"; cite = null; exportError = ""; openParts.clear(); $("pane-doc").innerHTML = ""; }
  state.selectedId = t ? t.id : null;
  document.querySelectorAll("#res-rows tr").forEach((tr) => tr.classList.toggle("selected", tr.dataset.id === state.selectedId));
  renderViewer();
}

/** Verweise [3] im Text in Knöpfe umwandeln. */
const withRefs = (text) => esc(text).replace(/\[(\d+)\]/g, '<button class="ref" type="button" data-evidence="$1">[$1]</button>');

function reportHtml(t) {
  if (t.running) return "";
  const made = t.analysis && (t.analysis.content || t.analysis.contract);
  return `<span class="label">Management-Bericht</span>${made ? "" : `<p class="hint">${errorHtml("Der Bericht konnte nicht erstellt werden.")}</p>`}
    <div class="part-tools">${made ? '<button class="primary" type="button" data-report>Bericht öffnen</button>' : ""}<button class="secondary" type="button" data-rebuild>Neu erstellen</button></div>
    ${t.reportError ? `<p class="hint">${errorHtml(t.reportError)}</p>` : ""}`;
}

function overviewHtml(t) {
  const r = t.result, o = t.overview;
  const verdict = r ? `<span class="verdict ${r.verdict}">${VERDICTS[r.verdict]}</span>` : "";
  if (!o) return `${verdict}<p class="hint">${t.running ? `${esc(t.progress)} …` : errorHtml(t.error || "Die Zusammenfassung konnte nicht erstellt werden.")}</p>`;
  return `${verdict}${points(t, "Worum geht es?", o.summary)}${reportHtml(t)}${t.running ? "" : spotterHtml(t, (x) => refs(t, x))}`;
}

function verdictHtml(t) {
  const r = t.result;
  const warnings = [...t.warnings, ...(t.rejected ? [`${t.rejected} von der KI genannte Textstellen wurden verworfen, weil sie so nicht im Dokument stehen.`] : [])];
  const notes = warnings.length ? `<span class="label">Hinweise</span>${warnings.map((w) => `<p class="hint">${esc(w)}</p>`).join("")}` : "";
  const again = t.running ? "" : '<div class="part-tools"><button class="secondary" type="button" data-again>Neu auswerten</button></div>';
  if (!r) return `<p class="hint">${t.running ? `${esc(t.progress)} …` : errorHtml(t.error || "Keine Einstufung möglich.")}</p>${notes}${again}`;
  const item = (e) => `<button class="evidence${e.key ? "" : " minor"}" type="button" data-evidence="${e.number}">
    <span class="source">[${e.number}] ${esc(place(e))}</span><q>${esc(e.quote)}</q><span class="sub">spricht für ${e.direction}: ${esc(e.reason)}</span></button>`;
  const key = r.evidence.filter((e) => e.key), rest = r.evidence.filter((e) => !e.key);
  return `<span class="verdict ${r.verdict}">${VERDICTS[r.verdict]}</span>
    ${r.note ? `<p class="hint">⚠ ${esc(r.note)}</p>` : ""}
    <span class="label">Begründung</span><div>${withRefs(r.reasoning)}</div>
    ${key.length ? `<span class="label">Entscheidende Belege</span>${key.map(item).join("")}` : ""}
    ${rest.length ? `<span class="label">Weitere Belege</span>${rest.map(item).join("")}` : ""}${notes}${again}`;
}

function points(t, title, list) {
  if (!list.length) return "";
  return `<span class="label">${title}</span><ul>${list.map((p) => `<li>${esc(p.text)} ${refs(t, p)}</li>`).join("")}</ul>`;
}

const refs = (t, p) => (p.sources.length
    ? p.sources.map((n) => `<button class="ref" type="button" data-passage="${n}" title="${esc(place(t.passages[n - 1]))}">[${n}]</button>`).join("")
    : '<span class="no-source">ohne Quelle</span>');

const measuresHtml = (f) => (f.measures.length ? `<span class="finding">Handlungsmöglichkeiten:</span>${f.measures.map((m) => `<span class="measure">${m.kind ? `<b>${esc(m.kind)}:</b> ` : ""}${esc(m.text)}</span>`).join("")}` : "");

const precedentsHtml = (f) => (f.precedents || []).map((x) => `<span class="sub">Früher beanstandet (${esc(x.organisation)}, ${esc(place(x))}): „${esc(x.quote)}“</span>`).join("");

/** Karten für die kritische Prüfung (findings) und die Vorhersage der Einwände (predictions). */
function clauseHtml(t, p, { list, title, risk, failed, failedText, none }) {
  const hint = failed ? `<p class="hint">${errorHtml(`${failedText} Details stehen unter „Einstufung“.`)}</p>` : "";
  if (!p[list]) return hint ? `<span class="label">${title}</span>${hint}` : "";
  if (!p[list].length) return `<span class="label">${title}</span>${hint}<p class="hint">${none}</p>`;
  return `<span class="label">${title} (${p[list].length})</span>${hint}${p[list].map((f, i) => `<button class="evidence risk-${f.risk}" type="button" data-finding="${esc(p.id)}" data-list="${list}" data-index="${i}">
    <span class="risk">${risk} ${f.risk}</span> <strong>${esc([f.clause, f.topic].filter(Boolean).join(" · "))}</strong>
    <q>${esc(f.quote)}</q><span class="source">[${f.sources[0]}] ${esc(place(t.passages[f.sources[0] - 1]))}</span>
    ${f.objection ? `<span class="finding">Erwarteter Einwand: ${esc(f.objection)}</span>` : ""}<span class="finding">${f.objection ? "Risiko: " : ""}${esc(f.issue)}</span>
    ${measuresHtml(f)}${precedentsHtml(f)}</button>`).join("")}`;
}

const findingsHtml = (t, p) => clauseHtml(t, p, { list: "predictions", title: "Hier wird Legal voraussichtlich widersprechen", risk: "Einspruch", failed: p.predictFailed,
  failedText: "Der Abgleich ist unvollständig.", none: "Keine Ziffer passt zu früheren Einwänden. Neue Probleme kann der Abgleich nicht erkennen." })
  + clauseHtml(t, p, { list: "findings", title: "Kritische Prüfung", risk: "Risiko", failed: p.reviewFailed,
    failedText: "Die Prüfung ist unvollständig.", none: "Keine ungünstigen Ziffern gefunden. Das ersetzt keine eigene Durchsicht." });

function questionsHtml(t, p) {
  if (!p.questions) return `<span class="label">Bieterfragen</span><p class="hint">${t.running ? "werden noch formuliert …" : "Der Fragenkatalog konnte nicht erstellt werden."}</p>`;
  if (!p.questions.length) return '<span class="label">Bieterfragen</span><p class="hint">Keine offenen Fragen gefunden.</p>';
  return `<span class="label">Bieterfragen (${p.questions.length})</span><ol>${p.questions.map((q) => `<li><strong>${esc(q.question)}</strong>
    <span class="question-why">${esc([q.topic, q.issue].filter(Boolean).join(": "))} ${refs(t, q)}</span></li>`).join("")}</ol>`;
}

const passageList = (list) => list.map((p) => `<button class="evidence minor" type="button" data-passage="${p.number}">
  <span class="source">[${p.number}] ${esc(place(p))}</span><q>${esc(p.text.length > 240 ? `${p.text.slice(0, 240)} …` : p.text)}</q></button>`).join("");

function folder(id, name, count, body) {
  return `<details class="part" data-part="${esc(id)}"${openParts.has(id) ? " open" : ""}><summary>${esc(name)}
    <span class="acc-meta label">${count}</span></summary><div class="part-body">${body}</div></details>`;
}

function partHtml(t, p) {
  let body;
  if (p.error) body = errorHtml(p.error);
  else if (p.state !== "fertig") body = `<p class="hint">${p.state === "läuft" ? "wird erstellt …" : "wartet …"}</p>`;
  else if (!p.passages.length) body = '<p class="hint">In den Unterlagen wurde zu diesem Teil nichts gefunden.</p>';
  else body = points(t, "Zusammenfassung", p.summary) + points(t, "Deutung", p.interpretation) + findingsHtml(t, p) + questionsHtml(t, p);
  const known = state.anatomy.some((a) => a.id === p.id);
  if (known && !t.running) {
    body += `<div class="part-tools"><button class="secondary" type="button" data-edit="${esc(p.id)}">Prompt bearbeiten</button>`
      + (p.passages.length ? `<button class="secondary" type="button" data-rewrite="${esc(p.id)}">Neu erstellen</button>` : "") + "</div>";
  }
  return folder(p.id, p.name, `${p.passages.length} ${p.passages.length === 1 ? "Absatz" : "Absätze"}`, body);
}

function anatomyHtml(t) {
  if (!t.parts.length) return `<p class="hint">${t.running ? "Die Zerlegung beginnt nach der Einstufung." : "Keine Zerlegung vorhanden."}</p>`;
  const rest = t.unassigned?.length ? folder("_rest", "Nicht zugeordnet", `${t.unassigned.length} ${t.unassigned.length === 1 ? "Absatz" : "Absätze"}`, passageList(t.unassigned)) : "";
  const done = !t.running && t.result;
  return `<div class="results-head"><span class="spacer"></span><button class="primary" type="button" data-export${done ? "" : " disabled"}>Dokumente herunterladen</button></div>
    ${exportError ? errorHtml(exportError) : ""}${t.parts.map((p) => partHtml(t, p)).join("")}${rest}`;
}

const squash = (s) => s.replace(/\s+/g, " ").trim();

/** Dokument zeigen: PDF auf der richtigen Seite, sonst der Text mit markierter Stelle. */
function renderDoc(t) {
  const pane = $("pane-doc");
  const doc = t.docs.find((d) => d.name === cite?.document) || t.docs[0];
  if (docUrl) { URL.revokeObjectURL(docUrl); docUrl = null; }
  const options = t.docs.map((d, i) => `<option value="${i}"${d === doc ? " selected" : ""}>${esc(d.name)}</option>`).join("");
  pane.innerHTML = `<select class="input doc-select" aria-label="Dokument wählen">${options}</select>`
    + (cite?.text ? `<div class="cite"><span class="source">${esc(place(cite))}</span><br>„${esc(squash(cite.text))}“</div>` : "");
  if (/\.pdf$/i.test(doc.name)) {
    docUrl = URL.createObjectURL(new Blob([doc.file], { type: "application/pdf" }));
    const page = cite?.location.match(/^Seite (\d+)/)?.[1] || 1;
    const frame = Object.assign(document.createElement("iframe"), { className: "viewer-frame", title: "PDF-Vorschau", src: `${docUrl}#page=${page}&view=FitH&navpanes=0` });
    pane.append(frame);
    return;
  }
  const wanted = cite ? squash(cite.text) : "";
  let last = null;
  const html = (doc.blocks || []).map((b) => {
    const head = b.location && b.location !== last ? `<span class="label">${esc(b.location)}</span>` : "";
    last = b.location;
    const text = squash(b.text);
    const at = wanted ? text.indexOf(wanted) : -1;
    const body = at < 0 ? esc(b.text) : `${esc(text.slice(0, at))}<mark>${esc(wanted)}</mark>${esc(text.slice(at + wanted.length))}`;
    return `${head}<p>${body}</p>`;
  }).join("");
  pane.insertAdjacentHTML("beforeend", `<div class="doc-text">${html || '<span class="hint">Kein Text vorhanden.</span>'}</div>`);
  pane.querySelector("mark")?.scrollIntoView({ block: "center" });
}

function openCite(x) { cite = x; tab = "doc"; $("pane-doc").innerHTML = ""; renderViewer(); }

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
  $("viewer-title").textContent = t ? t.name : "–";
  $("viewer-id").textContent = t ? t.id : "";
  $("viewer-empty").hidden = !!t;
  $("tabs").hidden = !t;
  document.querySelectorAll(".tab").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));
  ["overview", "verdict", "anatomy", "doc"].forEach((name) => { $(`pane-${name}`).hidden = !t || tab !== name; });
  if (!t) return;
  if (setHtml("pane-overview", t, overviewHtml(t))) fillEntry(t);
  setHtml("pane-verdict", t, verdictHtml(t));
  setHtml("pane-anatomy", t, anatomyHtml(t));
  if (tab === "doc" && !$("pane-doc").innerHTML) renderDoc(t);  // nicht bei jedem Fortschritt neu laden
}

async function exportZip(t) {
  const { reasoning, verdict, evidence, note } = t.result;
  exportError = "";
  try {
    const { blob, name } = await api.exportZip({
      name: t.name, summary: t.overview?.summary || [], summary_passages: [...new Set((t.overview?.summary || []).flatMap((p) => p.sources))].map((n) => t.passages[n - 1]),
      report: t.analysis ? reportData(t) : null, documents: t.docs.map((d) => d.name), verdict, reasoning, evidence,
      parts: t.parts.map((p) => ({ ...p, questions: p.questions || [], review_failed: p.reviewFailed, predict_failed: p.predictFailed })), unassigned: t.unassigned, warnings: [...t.warnings, ...(note ? [note] : [])],
    });
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  } catch (err) {
    exportError = err.message;
    renderViewer();
  }
}

export function initViewer() {
  initSpotter(current, renderViewer);
  document.querySelector(".viewer").addEventListener("click", (e) => {
    const t = current();
    const b = e.target.closest("button");
    if (!t || !b) return;
    const d = b.dataset;
    if (d.tab) { tab = d.tab; renderViewer(); }
    else if (d.evidence) { const x = t.result.evidence.find((y) => y.number === Number(d.evidence)); if (x) openCite({ ...x, text: x.quote }); }
    else if (d.finding) {
      const f = t.parts.find((p) => p.id === d.finding)[d.list][Number(d.index)];
      openCite({ ...t.passages[f.sources[0] - 1], text: f.quote });
    } else if (d.passage) openCite(t.passages[Number(d.passage) - 1]);
    else if (d.edit) editPart(d.edit);
    else if (d.rewrite) rewritePart(t, d.rewrite);
    else if ("report" in d) {
      openReport(t).then(() => { t.reportError = null; }, (err) => { t.reportError = err.message; }).finally(renderViewer);
    } else if ("rebuild" in d) rebuildReport(t);
    else if ("again" in d) analyze(t);
    else if ("export" in d) exportZip(t);
  });
  $("pane-anatomy").addEventListener("toggle", (e) => {
    const id = e.target.dataset?.part;
    if (id) openParts[e.target.open ? "add" : "delete"](id);
  }, true);
  $("pane-doc").addEventListener("change", (e) => {
    const t = current();
    if (e.target.matches("select") && t) openCite({ document: t.docs[e.target.value].name, location: "", text: "" });
  });
}
