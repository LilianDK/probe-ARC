// Datei für spotter-ARC: Vorschlag, Formular und Download, gleich im Überblick und im Opportunity File.
// Dort legt „Datei aus probe-ARC“ daraus den Eintrag an. s: {entry, savedAs, spotterError, sending, reportUrl}
import { errorHtml, esc, okHtml, saveBlob } from "./dom.js";
import { amount, publishReport } from "./report.js";
import { hint, label } from "./html.js";
import { VERDICTS } from "./state.js";

const MAX_NOTES = 10000;   // Grenze von spotter-ARC
const field = (label, name, attrs = "", extra = "") => `<label for="sp-${name}">${label}</label><div><input id="sp-${name}" class="input" data-entry="${name}" ${attrs}>${extra}</div>`;

/** Vorschlag aus der Auswertung, in der Oberfläche änderbar. Feldnamen wie in spotter-ARC. */
export function suggestEntry({ title, client, deadline, volume_eur, verdict, summary }) {
  const notes = [`Einstufung: ${VERDICTS[verdict] || VERDICTS.unklar}`, ...summary.map((p) => `- ${p.text}`)].join("\n");
  return { title, client, deadline: deadline || "", volume_eur: volume_eur ?? "", source: "probe-ARC", url: "", notes: notes.slice(0, MAX_NOTES) };
}

/** Hinweis, wenn der Link zum Bericht nur auf diesem Rechner funktioniert. */
function localLinkHint(reportUrl) {
  if (!reportUrl) return "";
  const { host, hostname } = new URL(reportUrl);
  return ["localhost", "127.0.0.1"].includes(hostname)
    ? hint(`Der Link zum Bericht zeigt auf ${esc(host)} und funktioniert nur auf diesem Rechner. Für andere in der .env <code>PUBLIC_URL</code> setzen.`)
    : "";
}

const messageHtml = (s) => (s.spotterError ? errorHtml(s.spotterError)
  : s.savedAs ? `${okHtml(`Heruntergeladen: ${s.savedAs}.`)} Jetzt in spotter-ARC auf „Datei aus probe-ARC“ klicken und sie auswählen.` : "");

/** deadlineSource: HTML mit der Quelle der Abgabefrist, kann leer sein. */
export function entryHtml(s, deadlineSource = "") {
  return `${label("Datei für spotter-ARC")}
    <p class="hint">Bitte prüfen und bei Bedarf ändern. Die Datei in spotter-ARC unter „Datei aus probe-ARC“ hochladen, dort entsteht daraus der Eintrag. Beim Herunterladen wird auch der Management-Bericht abgelegt und in der Datei verlinkt. Wer den Link kennt, kann ihn ohne Anmeldung öffnen.</p>
    <form novalidate><div class="form-grid">
      ${field("Titel", "title", 'maxlength="300"')}
      ${field("Auftraggeber", "client", 'maxlength="200"')}
      ${field("Abgabefrist", "deadline", 'type="date"', deadlineSource)}
      ${field("Volumen (€)", "volume_eur", 'type="number" min="0" step="any"')}
      ${field("Quelle", "source", 'maxlength="200"')}
      ${field("Link", "url", 'type="url" maxlength="2000" placeholder="leer = Link zum Management-Bericht"')}
      <label for="sp-notes">Notiz</label><textarea id="sp-notes" class="input" data-entry="notes" rows="7" maxlength="${MAX_NOTES}"></textarea>
    </div><div class="msg" role="status" data-spotter-msg>${messageHtml(s)}</div>${s.savedAs ? localLinkHint(s.reportUrl) : ""}
    <div class="panel-foot"><button class="primary" type="submit"${s.sending ? " disabled" : ""}>${s.sending ? "Wird erstellt …" : "Datei für spotter-ARC herunterladen"}</button></div></form>`;
}

export function fillEntry(root, entry) {
  root.querySelectorAll("[data-entry]").forEach((el) => { el.value = entry?.[el.dataset.entry] ?? ""; });
}

/** Was spotter-ARC ablehnen würde, gleich hier melden. */
function check(form, entry) {
  if (!entry.title.trim()) throw new Error("Bitte einen Titel eintragen.");
  if (["deadline", "volume_eur"].some((name) => !form.querySelector(`[data-entry="${name}"]`).validity.valid)) throw new Error("Frist oder Volumen ist nicht richtig ausgefüllt.");
  if (entry.url && !/^https?:\/\//i.test(entry.url)) throw new Error("Der Link muss mit http:// oder https:// beginnen.");
}

/** Bericht ablegen und den Eintrag mit Link darauf zusammenstellen. Ein eigener Link bleibt, der Bericht steht dann in der Notiz. */
async function buildEntry(s, report) {
  const e = s.entry;
  const entry = { title: e.title.trim().slice(0, 300), client: (e.client || "").slice(0, 200), source: e.source, url: e.url,
    deadline: e.deadline || null, volume_eur: amount(e.volume_eur), notes: e.notes };
  if (report) {
    s.reportUrl = await publishReport(report);
    if (!entry.url) entry.url = s.reportUrl;
    else entry.notes = `Management-Bericht: ${s.reportUrl}\n${entry.notes}`.slice(0, MAX_NOTES);
  }
  return entry;
}

const fileName = (title) => `${title.replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "").slice(0, 80) || "ausschreibung"}.spotter.json`;

/** Datei erstellen und im Browser speichern. report: Angaben für den Bericht oder null, wenn es keinen gibt. */
export async function downloadEntry(form, s, report, render) {
  if (s.sending) return;
  s.spotterError = s.savedAs = null;
  try {
    check(form, s.entry);
    s.sending = true;
    render();
    const entry = await buildEntry(s, report);
    const name = fileName(entry.title);
    // Aufbau wie in spotter-ARC, static/js/import.js
    saveBlob(new Blob([JSON.stringify({ format: "spotter-arc", version: 1, tender: entry }, null, 2)], { type: "application/json" }), name);
    s.savedAs = name;
  } catch (err) {
    s.spotterError = err.message;
  }
  s.sending = false;
  render();
}
