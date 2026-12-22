// Reiter „Überblick“: worum es geht, Management-Bericht und Eintrag in spotter-ARC
import { errorHtml, esc } from "../dom.js";
import { VERDICTS } from "../state.js";
import { hint, label, points } from "./html.js";
import { spotterHtml } from "./spotter.js";

function reportHtml(t) {
  const made = t.analysis && (t.analysis.content || t.analysis.contract);
  return `${label("Management-Bericht")}${made ? "" : hint(errorHtml("Der Bericht konnte nicht erstellt werden."))}
    <div class="part-tools">${made ? '<button class="primary" type="button" data-report>Bericht öffnen</button>' : ""}<button class="secondary" type="button" data-rebuild>Neu erstellen</button></div>
    ${t.reportError ? hint(errorHtml(t.reportError)) : ""}`;
}

export function overviewHtml(t) {
  const verdict = t.result ? `<span class="verdict ${t.result.verdict}">${VERDICTS[t.result.verdict]}</span>` : "";
  if (!t.overview) return verdict + hint(t.running ? `${esc(t.progress)} …` : errorHtml(t.error || "Die Zusammenfassung konnte nicht erstellt werden."));
  return verdict + points(t, "Worum geht es?", t.overview.summary) + (t.running ? "" : reportHtml(t) + spotterHtml(t));
}
