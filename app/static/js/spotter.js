// Überblick einer Ausschreibung und Eintrag in spotter-ARC. Angelegt wird erst, wenn OK gedrückt wird.
import { $, esc, errorHtml } from "./dom.js";
import { api } from "./api.js";
import { VERDICTS } from "./state.js";
import { publishReport } from "./report.js";

/** Vorschlag aus der Auswertung, in der Oberfläche änderbar. Feldnamen wie in spotter-ARC. */
export function suggestEntry(t) {
  const o = t.overview;
  const notes = [`Einstufung: ${VERDICTS[t.result?.verdict || "unklar"]}`, ...o.summary.map((p) => `- ${p.text}`)].join("\n");
  return { title: o.title || t.name, client: o.client, deadline: o.deadline || "", volume_eur: o.volume_eur ?? "",
    source: "probe-ARC", url: "", notes: notes.slice(0, 10000) };
}

const field = (label, name, attrs = "", extra = "") => `<label for="sp-${name}">${label}</label><div><input id="sp-${name}" class="input" data-entry="${name}" ${attrs}>${extra}</div>`;

export function spotterHtml(t, refs) {
  if (t.spotter) {
    const link = /^https?:/.test(t.spotter.url) ? ` <a href="${esc(t.spotter.url)}" target="_blank" rel="noopener">spotter-ARC öffnen</a>` : "";
    const local = t.reportUrl && ["localhost", "127.0.0.1"].includes(new URL(t.reportUrl).hostname);
    return `<span class="label">Eintrag in spotter-ARC</span><p><span class="status-ok">Angelegt: ${esc(t.spotter.title)}.</span>${link}</p>${local ? `<p class="hint">Der Link zum Bericht zeigt auf ${esc(new URL(t.reportUrl).host)} und funktioniert nur auf diesem Rechner. Für andere in der .env <code>PUBLIC_URL</code> setzen.</p>` : ""}`;
  }
  const source = t.overview.deadline_sources.length ? `<span class="hint">Quelle: ${refs({ sources: t.overview.deadline_sources })}</span>` : "";
  return `<span class="label">Eintrag in spotter-ARC</span>
    <p class="hint">Bitte prüfen und bei Bedarf ändern. Angelegt wird der Eintrag erst mit OK, mit Status „Entdeckt“. Dabei wird auch der Management-Bericht abgelegt und verlinkt. Wer den Link kennt, kann ihn ohne Anmeldung öffnen.</p>
    <form id="spotter-form" novalidate><div class="form-grid">
      ${field("Titel", "title", 'maxlength="300"')}
      ${field("Auftraggeber", "client", 'maxlength="200"')}
      ${field("Abgabefrist", "deadline", 'type="date"', source)}
      ${field("Volumen (€)", "volume_eur", 'type="number" min="0" step="any"')}
      ${field("Quelle", "source", 'maxlength="200"')}
      ${field("Link", "url", 'type="url" maxlength="2000" placeholder="leer = Link zum Management-Bericht"')}
      <label for="sp-notes">Notiz</label><textarea id="sp-notes" class="input" data-entry="notes" rows="7" maxlength="10000"></textarea>
    </div><div id="spotter-msg" class="msg">${t.spotterError ? errorHtml(t.spotterError) : ""}</div>
    <div class="panel-foot"><button class="primary" type="submit"${t.sending ? " disabled" : ""}>${t.sending ? "Wird angelegt …" : "OK, in spotter-ARC anlegen"}</button></div></form>`;
}

export function fillEntry(t) {
  document.querySelectorAll("#pane-overview [data-entry]").forEach((el) => { el.value = t.entry?.[el.dataset.entry] ?? ""; });
}

export function initSpotter(current, render) {
  const pane = $("pane-overview");
  pane.addEventListener("input", (e) => {
    const t = current();
    if (t?.entry && e.target.dataset.entry) t.entry[e.target.dataset.entry] = e.target.value;
  });
  pane.addEventListener("submit", async (e) => {
    e.preventDefault();
    const t = current();
    if (!t || t.sending || t.spotter) return;
    if ([...e.target.elements].some((el) => el.validity.badInput)) {
      $("spotter-msg").innerHTML = errorHtml("Frist oder Volumen ist nicht richtig ausgefüllt.");
      return;
    }
    t.sending = true;
    t.spotterError = null;
    render();
    const entry = { ...t.entry, deadline: t.entry.deadline || null, volume_eur: t.entry.volume_eur === "" ? null : Number(t.entry.volume_eur) };
    try {
      if (t.analysis) {
        t.reportUrl = await publishReport(t);
        if (!entry.url) entry.url = t.reportUrl;
        else entry.notes = `Management-Bericht: ${t.reportUrl}\n${entry.notes}`.slice(0, 10000);
      }
      t.spotter = { ...(await api.createSpotter(entry)), title: entry.title };
    } catch (err) {
      t.spotterError = err.message;
    }
    t.sending = false;
    render();
  });
}
