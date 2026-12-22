// Management-Bericht: Prompts bearbeiten, Daten zusammenstellen, öffnen und ablegen
import { $, esc, errorHtml } from "./dom.js";
import { api } from "./api.js";
import { state } from "./state.js";
import { onOpen, setOpen } from "./accordion.js";

const RISK = { hoch: 0, mittel: 1, niedrig: 2 };

/** Kritische Ziffern aus Vertragsprüfung und Legal-Abgleich, jede Textstelle einmal, höchstes Risiko zuerst. */
export function clauses(t) {
  const found = new Map();
  for (const p of t.parts) {
    for (const [list, legal] of [[p.findings, false], [p.predictions, true]]) {
      for (const f of list || []) {
        const key = `${f.sources[0]}|${f.quote}`;
        const known = found.get(key);
        const measure = f.measures[0]?.text || "";
        if (!known) found.set(key, { clause: f.clause, topic: f.topic, risk: f.risk, issue: f.issue, quote: f.quote, sources: f.sources, measure, legal });
        else {
          known.legal ||= legal;
          known.measure ||= measure;
          if (RISK[f.risk] < RISK[known.risk]) known.risk = f.risk;
        }
      }
    }
  }
  return [...found.values()].sort((a, b) => RISK[a.risk] - RISK[b.risk] || b.legal - a.legal);
}

/** Angaben für den Server. Titel, Auftraggeber, Frist und Volumen kommen aus dem geprüften Formular. */
export function reportData(t) {
  const e = t.entry || {};
  const volume = e.volume_eur === "" || e.volume_eur == null ? null : Number(e.volume_eur);
  return { title: e.title || t.name, client: e.client || "", verdict: t.result?.verdict || "", deadline: e.deadline || null,
    volume_eur: volume, content: t.analysis?.content || {}, contract: t.analysis?.contract || {}, clauses: clauses(t), passages: t.passages };
}

/** Bericht in einem neuen Tab zeigen. Das Fenster öffnet sofort, sonst hält der Browser es für Werbung. */
export async function openReport(t) {
  const tab = window.open("", "_blank");
  try {
    const url = URL.createObjectURL(await api.previewReport(reportData(t)));
    if (tab) tab.location = url;
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    if (!tab) throw new Error("Der Browser hat das neue Fenster blockiert.");
  } catch (err) {
    if (tab && tab.location.href === "about:blank") tab.close();
    throw err;
  }
}

/** Bericht auf dem Server ablegen und seine Adresse liefern. */
export async function publishReport(t) {
  const { path, url } = await api.saveReport(reportData(t));
  return url || new URL(path, document.baseURI).href;
}

const PAGES = { content: "Seite 1: Inhaltliche Analyse", contract: "Seite 2: Vertragliche Analyse" };

function fill() {
  $("report-list").innerHTML = Object.entries(PAGES).map(([kind, title]) => `<span class="label">${title}</span>
    ${state.reportSections.filter((s) => s.kind === kind).map((s) => `<div class="part-edit"><label for="rp-${s.key}"><strong>${esc(s.title)}</strong></label>
      <textarea id="rp-${s.key}" class="input mono" data-key="${s.key}" rows="3" maxlength="5000" spellcheck="false">${esc(s.prompt)}</textarea></div>`).join("")}`).join("");
  $("report-msg").textContent = "";
}

async function save(prompts) {
  try {
    state.reportSections = await api.saveReportPrompts(prompts);
    fill();
    $("report-msg").innerHTML = '<span class="status-ok">Gespeichert.</span>';
  } catch (err) {
    $("report-msg").innerHTML = errorHtml(err.message);
  }
}

export function initReport() {
  $("report-save").addEventListener("click", () => save(Object.fromEntries([...document.querySelectorAll("#report-list [data-key]")].map((el) => [el.dataset.key, el.value]))));
  $("report-reset").addEventListener("click", () => {
    // zweiter Klick bestätigt, weil alle eigenen Prompts verloren gehen
    const b = $("report-reset");
    if (b.dataset.sure) { delete b.dataset.sure; b.textContent = "Alle zurücksetzen"; save({}); return; }
    b.dataset.sure = "1";
    b.textContent = "Wirklich? Eigene Prompts werden gelöscht";
    setTimeout(() => { delete b.dataset.sure; b.textContent = "Alle zurücksetzen"; }, 4000);
  });
  $("report-cancel").addEventListener("click", () => setOpen("report", false));
  onOpen("report", fill);
}
