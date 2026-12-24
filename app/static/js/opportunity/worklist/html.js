// Aussehen der Arbeitsliste. list: Worklist (model.js),
// ui: {view, stage, filter, opened, scanning}, was gerade zu sehen ist (index.js)
import { count, esc } from "../../dom.js";
import { hint, label } from "../../html.js";
import { entryOf, isOwn, MESSAGE, noteHtml, rowAttributes, statusHtml } from "../progress.js";
import { statusOf } from "./model.js";

const VIEWS = { groups: "Kategorien", table: "Liste" };

const options = (items, chosen) => items.map(([id, title]) => `<option value="${esc(id)}"${id === chosen ? " selected" : ""}>${esc(title)}</option>`).join("");
const asOptions = (categories) => categories.map((c) => [c.id, c.name]);

// ---------- Kopf ----------
export function toolsHtml(list, ui) {
  const views = Object.entries(VIEWS).map(([id, title]) => `<button class="tab" type="button" data-view="${id}" aria-pressed="${id === ui.view}">${title}</button>`).join("");
  const filter = `<select class="input" data-filter aria-label="Nach Kategorie filtern">${options([["*", "Alle Kategorien"], ...asOptions(list.groups())], ui.filter)}</select>`;
  return `<div class="worklist-tools"><div class="switch" role="group" aria-label="Ansicht">${views}</div>
      ${ui.view === "table" ? filter : ""}
      <span class="spacer"></span><button class="secondary" type="button" data-excel>Als Excel exportieren</button></div>
      <div id="stages" class="stages" role="group" aria-label="Nach Status filtern"></div><div id="worklist-msg" class="msg"></div>`;
}

/** Stufen mit ihrer Anzahl, zugleich Legende und Filter. */
export const stagesHtml = (list, ui) => list.statuses.map((x) => `<button class="status" type="button" data-only="${x.value}" data-status="${x.value}" aria-pressed="${ui.stage === x.value}" title="${esc(x.description)}">${x.value} % ${esc(x.name)} <b>${list.rows.filter((r) => statusOf(r) === x.value).length}</b></button>`).join("");

/** Mittelwert der Einträge und ein Balken mit dem Anteil jeder Stufe. */
export function progressHtml(rows, statuses) {
  if (!rows.length) return '<span class="hint">leer</span>';
  const shares = statuses.map((x) => [x, rows.filter((r) => statusOf(r) === x.value).length]).filter(([, n]) => n).reverse();
  const average = Math.round(rows.reduce((sum, r) => sum + statusOf(r), 0) / rows.length);
  return `<span class="hint">${count(rows.length, "Eintrag", "Einträge")}</span><span class="stack" title="${shares.map(([x, n]) => `${n} × ${x.value} % ${esc(x.name)}`).join(", ")}">${shares
    .map(([x, n]) => `<i data-status="${x.value}" style="flex-grow:${n}"></i>`).join("")}</span><strong>${average} %</strong>`;
}

export const missingHtml = (t) => t.parts.filter((p) => !p.questions && (p.summary.length || p.error))
  .map((p) => hint(`${esc(p.name)}: Der Fragenkatalog konnte nicht erstellt werden.`)).join("");

const removeHtml = (r) => (isOwn(r.section) ? '<button class="icon" type="button" data-delete title="Eintrag löschen" aria-label="Eintrag löschen">✕</button>' : "");

// ---------- Ansicht nach Kategorien ----------
const kindHtml = (r) => (r.check || isOwn(r.section) ? "" : `<span class="acc-meta label">${esc(r.kind)}</span>`);

function taskHtml(r, statuses, nested) {
  const e = entryOf(r.section, r.text);
  return `<li class="task${nested ? " nested" : ""}" ${rowAttributes(r.section, r.text)}><div>${r.html} ${kindHtml(r)}</div>
      <div class="task-side">${statusHtml(e, statuses)}${removeHtml(r)}${noteHtml(e)}</div>${MESSAGE}</li>`;
}

function emptyText(list, g) {
  const searched = list.searchable().some((c) => c.id === g.id) && !list.unchecked().some((c) => c.id === g.id);
  return searched ? "In den Unterlagen wurde dazu nichts gefunden." : "Noch keine Einträge.";
}

function groupHtml(list, ui, g) {
  const checks = g.rows.filter((r) => r.check);
  const own = g.rows.filter((r) => isOwn(r.section));
  const results = g.rows.filter((r) => !r.check && !isOwn(r.section));
  const described = new Set(checks.filter((r) => r.check.whole).map((r) => r.check.document));   // ihre Stellen stehen eingerückt darunter
  const item = (r) => taskHtml(r, list.statuses, r.check && !r.check.whole && described.has(r.check.document));
  const block = (title, rows) => (rows.length ? `${title ? label(title) : ""}<ul class="tasks">${rows.map(item).join("")}</ul>` : "");
  return `<details class="part group" data-group="${esc(g.id)}"${ui.opened.has(g.id) || ui.stage !== null ? " open" : ""}><summary><span class="group-name">${esc(g.name)}</span><span class="progress"></span></summary>
      ${g.rows.length ? "" : hint(emptyText(list, g))}
      ${block("Betroffene Dokumente und Stellen", checks)}${block(checks.length ? "Weitere Einträge aus der Auswertung" : "", results)}
      ${block("Selbst ergänzt", own)}
      ${g.id ? `<div class="group-foot"><button class="secondary" type="button" data-add="${esc(g.id)}">+ ${esc(list.entryName(g.id))}</button>
        <button class="ghost" type="button" data-exclude="${esc(g.id)}">Kategorie entfernen</button></div>` : ""}</details>`;
}

export const groupsHtml = (list, ui) => list.groups().map((g) => groupHtml(list, ui, g)).join("");

/** Leere Zeile zum Ausfüllen. */
export const newRowHtml = (category, entry) => `<input class="input new-row" data-new="${esc(category)}" maxlength="2000" placeholder="${esc(entry)} eintragen" aria-label="${esc(entry)} eintragen">`;

// ---------- Ansicht als Tabelle ----------
function rowHtml(list, g, r) {
  const e = entryOf(r.section, r.text);
  const targets = [...asOptions(list.categories), ...(g.id ? [] : [["", g.name]])];
  return `<tr ${rowAttributes(r.section, r.text)} data-category="${esc(g.id)}"><td>${statusHtml(e, list.statuses)}</td>
      <td><select class="input" data-choose aria-label="Kategorie">${options(targets, g.id)}</select></td>
      <td><span class="kind">${esc(r.kind)}</span>${r.html} ${removeHtml(r)}${MESSAGE}</td><td>${noteHtml(e)}</td></tr>`;
}

export const tableHtml = (list) => `<div class="table-wrap"><table class="worklist"><thead><tr><th>Status</th><th>Kategorie</th><th>Eintrag</th><th>Zuständig, Notiz</th></tr></thead>
    <tbody>${list.groups().flatMap((g) => g.rows.map((r) => rowHtml(list, g, r))).join("")}</tbody></table></div>`;

/** Eintrag mit Wahl der Kategorie ergänzen. In der Ansicht nach Kategorien hat jede ihren eigenen Knopf. */
export const addHtml = ({ categories }) => (categories.length ? `<form class="add-entry"><select class="input" aria-label="Kategorie des Eintrags">${options(asOptions(categories), null)}</select>
    <input class="input" maxlength="2000" required placeholder="Eigene Zeile" aria-label="Eigene Zeile"><button class="secondary" type="submit">Hinzufügen</button></form>` : "");

// ---------- Unter der Liste ----------
/** Kategorien zum Hinzufügen. */
export const moreHtml = (list) => `<details class="more"><summary>+ Kategorie hinzufügen</summary>${list.others().map((c) => `<button class="offer" type="button" data-include="${esc(c.id)}">
      <strong>${esc(c.name)}</strong><span>${esc(c.description)}</span></button>`).join("") || hint("Alle Kategorien stehen schon in der Liste. Neue legt der Admin auf der Hauptseite an.")}</details>`;

/** Unterlagen durchsuchen: für alles, was noch offen ist, sonst alles neu. */
export function scanHtml(list, ui) {
  if (!list.searchable().length || !list.documents.length) return "";
  const open = list.unchecked();
  const state = open.length ? `Noch nicht durchsucht für: ${esc(open.map((c) => c.name).join(", "))}` : "Von Hand geänderte Beschreibungen bleiben erhalten.";
  return `<div class="scan"><button class="secondary" type="button" data-scan${ui.scanning ? " disabled" : ""}>${open.length ? "Unterlagen durchsuchen" : "Unterlagen neu durchsuchen"}</button>
      <span id="scan-msg" class="hint">${ui.scanning ? `${esc(ui.scanning)} …` : state}</span></div>`;
}
