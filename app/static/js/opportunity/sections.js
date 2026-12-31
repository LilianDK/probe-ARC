// Inhalt des Opportunity Files, geordnet nach dem, was für das Angebot gebraucht wird
import { asIs, count, dateText, esc } from "../dom.js";
import { VERDICTS } from "../state.js";
import { hint, label, points, refs } from "../html.js";

const NOTHING = hint("In den Unterlagen nichts gefunden.");
const TERMS = ["vertragsmodell", "haftung", "strafen", "ip", "zahlung", "kuendigung", "compliance"];

// ---------- Kopf ----------
/** Tage bis zur Abgabe, nach Kalendertagen am Ort des Lesers. */
function daysLeft(deadline) {
  const [y, m, d] = deadline.split("-").map(Number);
  const now = new Date();
  const days = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000);
  if (days < 0) return "abgelaufen";
  return days === 0 ? "heute" : `noch ${count(days, "Tag", "Tage")}`;
}

function factsHtml(t) {
  const facts = [
    ["Einstufung", VERDICTS[t.verdict] || VERDICTS.unklar],
    ["Auftraggeber", t.client || "nicht erkannt"],
    ["Abgabefrist", t.deadline ? `${dateText(t.deadline)} (${daysLeft(t.deadline)})` : "nicht erkannt"],
    ["Volumen", t.volume_eur == null ? "nicht genannt" : `${t.volume_eur.toLocaleString(Lang.locale)} €`],
  ];
  return `<dl class="facts">${facts.map(([k, v]) => `<div><dt class="label">${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`;
}

export function headHtml(t, savedAt) {
  return `<p class="lead">Arbeitsgrundlage für das Angebot, Stand ${dateText(savedAt)}. Von einem lokalen Sprachmodell erstellt, es kann Anforderungen übersehen oder falsch deuten. Vor der Abgabe anhand der Unterlagen prüfen.</p>
    ${t.warnings.length ? `<details class="notice warn"><summary>${count(t.warnings.length, "Hinweis", "Hinweise")} zur Auswertung, Angaben können fehlen</summary><ul>${t.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></details>` : ""}`;
}

// ---------- Bausteine ----------
export const itemHtml = (t, i) => `${i.label ? `<strong translate="no">${esc(i.label)}</strong> ` : ""}${asIs(i.text)} ${refs(t, i)}${i.unverified ? ' <span class="no-source">Zahl prüfen</span>' : ""}`;

/** Alle Angaben zu einem Bestandteil, gleichlautende einmal. Ohne sie die verdichteten aus dem Bericht. */
export function all(t, key) {
  const items = t.details[key] || t.content[key] || t.contract[key] || [];
  return [...new Map(items.map((i) => [`${i.label}|${i.text}`, i])).values()];
}

const condensed = (t, key) => t.content[key] || t.contract[key] || [];
const list = (t, items) => (items.length ? `<ul>${items.map((i) => `<li>${itemHtml(t, i)}</li>`).join("")}</ul>` : NOTHING);
const taskList = (rows) => `<ul class="tasks">${rows.join("")}</ul>`;

// ---------- Abschnitte ----------
const briefing = (t, titles) => factsHtml(t) + points(t, "Worum geht es?", t.summary)
  + ["aufgabe", "scope"].map((key) => label(titles[key]) + list(t, condensed(t, key))).join("");

const dates = (t) => list(t, all(t, "termine"));

function criteria(t) {
  const items = all(t, "kriterien");
  return items.length ? `<ul class="bars">${items.map((i) => {
    const share = i.label.match(/(\d{1,3})(?:[.,]\d+)?\s*(?:%|Prozent)/)?.[1];
    return `<li>${itemHtml(t, i)}${share ? `<div class="bar"><i style="width:${Math.min(Number(share), 100)}%"></i></div>` : ""}</li>`;
  }).join("")}</ul>` : NOTHING;
}

const riskHtml = (t, c) => `<div class="evidence risk-${c.risk}"><span class="risk">Risiko ${c.risk}</span> <strong translate="no">${esc([c.clause, c.topic].filter(Boolean).join(" · "))}</strong>
  ${c.quote ? `<q translate="no">${esc(c.quote)}</q>` : ""}<span class="finding">${asIs(c.issue)} ${refs(t, c)}</span>
  ${c.measure ? `<span class="finding"><strong>Handlungsmöglichkeit:</strong> ${asIs(c.measure)}</span>` : ""}
  ${c.legal ? '<span class="finding">Legal hat Vergleichbares schon beanstandet.</span>' : ""}</div>`;

const contract = (t, titles) => (t.clauses.length ? t.clauses.map((c) => riskHtml(t, c)).join("") : hint("Keine ungünstigen Ziffern gefunden. Das ersetzt keine eigene Durchsicht."))
  + TERMS.map((key) => label(titles[key]) + list(t, condensed(t, key))).join("");

const risks = (t) => list(t, all(t, "risiken"));

const anatomy = (t) => t.parts.map((p) => `<details class="part"><summary>${esc(p.name)}</summary><div class="part-body">
  ${p.error ? hint(esc(p.error)) : points(t, "Zusammenfassung", p.summary) + points(t, "Deutung", p.interpretation) || NOTHING}</div></details>`).join("") || NOTHING;

const documents = (t) => `<ul>${t.documents.map((d) => `<li translate="no">${esc(d)}</li>`).join("")}</ul>`;

const SECTIONS = [
  ["auftrag", "Auftrag", briefing],
  ["spotter", "spotter-ARC", () => '<div id="spotter-entry"></div>'],   // Inhalt aus spotter.js
  ["termine", "Termine", dates],
  ["kriterien", "Bewertungskriterien", criteria],
  ["fragenkatalog", "Fragenkatalog", () => '<div id="catalog"></div>'],   // Inhalt aus catalog.js
  ["arbeitsliste", null, () => '<div id="worklist"></div>', true],   // Name aus den Einstellungen, Inhalt aus worklist/
  ["risiken", "Risiken", risks],
  ["risikokatalog", "Risikokatalog", () => '<div id="risk-catalog"></div>'],   // Inhalt aus risks.js
  ["vertrag", "Vertrag", contract],
  ["anatomie", "RFx-Anatomie", anatomy],
  ["unterlagen", "Ausgewertete Unterlagen", documents],
];

/** worklist: Name der Arbeitsliste, vom Admin einstellbar. */
export function sectionsHtml(t, titles, worklist) {
  const name = (title) => esc(title ?? worklist);
  return `<nav class="jump" aria-label="Abschnitte">${SECTIONS.map(([id, title]) => `<a href="#${id}">${name(title)}</a>`).join("")}</nav>`
    + SECTIONS.map(([id, title, render, counted]) => `<section id="${id}" class="panel op"><h2>${name(title)}${counted ? '<span class="progress" data-total></span>' : ""}</h2>${render(t, titles)}</section>`).join("");
}
