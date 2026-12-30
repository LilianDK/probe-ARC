// Datei für spotter-ARC im Reiter „Überblick“. Formular und Download stehen in spotter-form.js.
import { $ } from "../dom.js";
import { reportData } from "../report.js";
import { saveFile } from "../opportunity-file.js";
import { refs } from "../html.js";
import { downloadEntry, entryHtml } from "../spotter-form.js";

export function spotterHtml(t) {
  const sources = t.overview.deadline_sources;
  return entryHtml(t, sources.length ? `<span class="hint">Quelle: ${refs(t, { sources })}</span>` : "");
}

export function initSpotter(current, render) {
  const pane = $("pane-overview");
  pane.addEventListener("input", (e) => {
    const t = current();
    if (t?.entry && e.target.dataset.entry) t.entry[e.target.dataset.entry] = e.target.value;
  });
  // Berichtigte Angaben wie Auftraggeber oder Frist auch ins Opportunity File übernehmen
  pane.addEventListener("change", async (e) => {
    const t = current();
    if (!t?.entry || !e.target.dataset.entry || !t.fileId || t.running) return;
    await saveFile(t);
    if (t.fileError) render();
  });
  pane.addEventListener("submit", (e) => {
    e.preventDefault();
    const t = current();
    if (t) downloadEntry(e.target, t, t.analysis ? reportData(t) : null, render);
  });
}
