// Eintrag in spotter-ARC: Vorschlag, Formular und Anlegen, gleich im Überblick und im Opportunity File.
// Angelegt wird erst, wenn OK gedrückt wird. s: {entry, spotter, spotterError, sending, reportUrl}
import { errorHtml, esc, okHtml } from "./dom.js";
import { api } from "./api.js";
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

function createdHtml(s) {
  const link = /^https?:/.test(s.spotter.url) ? ` <a href="${esc(s.spotter.url)}" target="_blank" rel="noopener">spotter-ARC öffnen</a>` : "";
  return `${label("Eintrag in spotter-ARC")}<p>${okHtml(`Angelegt: ${s.spotter.title}.`)}${link}</p>${localLinkHint(s.reportUrl)}`;
}

/** deadlineSource: HTML mit der Quelle der Abgabefrist, kann leer sein. */
export function entryHtml(s, deadlineSource = "") {
  if (s.spotter) return createdHtml(s);
  return `${label("Eintrag in spotter-ARC")}
    <p class="hint">Bitte prüfen und bei Bedarf ändern. Angelegt wird der Eintrag erst mit OK, mit Status „Entdeckt“. Dabei wird auch der Management-Bericht abgelegt und verlinkt. Wer den Link kennt, kann ihn ohne Anmeldung öffnen.</p>
    <form novalidate><div class="form-grid">
      ${field("Titel", "title", 'maxlength="300"')}
      ${field("Auftraggeber", "client", 'maxlength="200"')}
      ${field("Abgabefrist", "deadline", 'type="date"', deadlineSource)}
      ${field("Volumen (€)", "volume_eur", 'type="number" min="0" step="any"')}
      ${field("Quelle", "source", 'maxlength="200"')}
      ${field("Link", "url", 'type="url" maxlength="2000" placeholder="leer = Link zum Management-Bericht"')}
      <label for="sp-notes">Notiz</label><textarea id="sp-notes" class="input" data-entry="notes" rows="7" maxlength="${MAX_NOTES}"></textarea>
    </div><div class="msg" data-spotter-msg>${s.spotterError ? errorHtml(s.spotterError) : ""}</div>
    <div class="panel-foot"><button class="primary" type="submit"${s.sending ? " disabled" : ""}>${s.sending ? "Wird angelegt …" : "OK, in spotter-ARC anlegen"}</button></div></form>`;
}

export function fillEntry(root, entry) {
  root.querySelectorAll("[data-entry]").forEach((el) => { el.value = entry?.[el.dataset.entry] ?? ""; });
}

/** Bericht ablegen und den Eintrag mit Link darauf anlegen. Ein eigener Link bleibt, der Bericht steht dann in der Notiz. */
async function createEntry(s, report) {
  const entry = { ...s.entry, deadline: s.entry.deadline || null, volume_eur: amount(s.entry.volume_eur) };
  if (report) {
    s.reportUrl = await publishReport(report);
    if (!entry.url) entry.url = s.reportUrl;
    else entry.notes = `Management-Bericht: ${s.reportUrl}\n${entry.notes}`.slice(0, MAX_NOTES);
  }
  return { ...(await api.createSpotter(entry)), title: entry.title };
}

/** OK gedrückt. report: Angaben für den Bericht oder null, wenn es keinen gibt. */
export async function sendEntry(form, s, report, render) {
  if (s.sending || s.spotter) return;
  if ([...form.elements].some((el) => el.validity.badInput)) {
    form.querySelector("[data-spotter-msg]").innerHTML = errorHtml("Frist oder Volumen ist nicht richtig ausgefüllt.");
    return;
  }
  s.sending = true;
  s.spotterError = null;
  render();
  try {
    s.spotter = await createEntry(s, report);
  } catch (err) {
    s.spotterError = err.message;
  }
  s.sending = false;
  render();
}
