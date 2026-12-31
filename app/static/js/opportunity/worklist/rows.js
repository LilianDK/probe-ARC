// Einträge der Arbeitsliste: {section, text, kind, html, origins, sources}, dazu category, check und exportText, wo es passt.
// section und text kennzeichnen den Eintrag, daran hängen Status und Notiz (progress.js).
// origins: Quellen (sources) der Kategorien, in die der Eintrag gehört, wichtigste zuerst
import { asIs, esc } from "../../dom.js";
import { passage, place, refs } from "../../html.js";
import { entriesOf, ownEntries } from "../progress.js";
import { all, itemHtml } from "../sections.js";

const KINDS = ["muss", "nachweise", "deliverables", "kompetenzen", "soll"];   // Bestandteile der Auswertung, die abzuarbeiten sind
const QUESTIONS = "fragen";
const CLAUSES = "klauseln";
export const CHECKS = "pruefung";   // Dokumente und Stellen der Prüfliste, wie in storage/opportunities/worklist.py
const CHECK_LABEL = "Was zu prüfen und zu klären ist";

const joined = (list, separator) => list.filter(Boolean).join(separator);

/** Teile der Anatomie, aus denen die Quellen stammen, die mit den meisten zuerst. */
const partsOf = (t, sources) => t.parts.map((p) => [p.id, sources.filter((n) => p.numbers.includes(n)).length])
  .filter(([, n]) => n).sort((a, b) => b[1] - a[1]).map(([id]) => id);

// ---------- Aus der Auswertung ----------
const itemRow = (t, section, i) => ({ section, text: joined([i.label, i.text], ": "), sources: i.sources, html: itemHtml(t, i),
  origins: [`kind:${section}`, ...partsOf(t, i.sources)] });

function clauseRow(t, c) {
  const name = joined([c.clause, c.topic], " · ");
  return { section: CLAUSES, text: joined([name, c.issue], ": "), sources: c.sources, origins: partsOf(t, c.sources),
    html: `<strong translate="no">${esc(name)}</strong> ${asIs(c.issue)} ${refs(t, c)}` };
}

const questionRow = (t, part, q) => ({ section: QUESTIONS, text: q.question, sources: q.sources, origins: [part.id],
  html: `<strong translate="no">${esc(q.question)}</strong> <span class="question-why">${asIs(joined([q.topic, q.issue], ": "))} ${refs(t, q)}</span>` });

/** Alle Einträge aus der Auswertung. Einträge mit Stand aus einer früheren Auswertung stehen am Ende. */
export function resultRows(t, titles) {
  const kinds = { ...titles, [QUESTIONS]: "Bieterfragen", [CLAUSES]: "Vertragsrisiken" };
  const rows = [
    ...KINDS.flatMap((section) => all(t, section).map((i) => itemRow(t, section, i))),
    ...t.clauses.map((c) => clauseRow(t, c)),
    ...t.parts.flatMap((p) => (p.questions || []).map((q) => questionRow(t, p, q))),
  ].map((r) => ({ ...r, kind: kinds[r.section] }));
  const unique = new Map(rows.map((r) => [`${r.section}|${r.text}`, r]));
  const old = entriesOf([...KINDS, QUESTIONS, CLAUSES]).filter((x) => !unique.has(`${x.section}|${x.text}`))
    .map((x) => ({ section: x.section, text: x.text, kind: `${kinds[x.section]}, frühere Auswertung`, html: asIs(x.text), origins: [`kind:${x.section}`], sources: [] }));
  return [...unique.values(), ...old];
}

// ---------- Aus der Prüfliste ----------
/** Daran hängen Status und Notiz. Gleich wie _check_key in storage/opportunities/worklist.py. */
export const checkKey = (x) => `${x.category}|${x.document}|${x.whole ? "*" : x.location}`;

const checkHtml = (t, x) => `<strong translate="no">${esc(x.whole ? x.document : place(x))}</strong> ${x.sources.length ? refs(t, x) : ""}
        <textarea class="input" rows="1" maxlength="5000" data-check placeholder="${CHECK_LABEL}" aria-label="${CHECK_LABEL}">${esc(x.text)}</textarea>`;

/** Dokumente und Stellen in der Reihenfolge der Unterlagen. */
export function checkRows(t, documents, items) {
  const order = (x) => [documents.indexOf(x.document), x.whole ? 0 : 1, x.sources[0] || 0];
  return items
    .map((x) => ({ ...x, sources: x.sources.filter((n) => passage(t, n)?.document === x.document) }))   // eine neue Auswertung kann anders zählen
    .sort((a, b) => { const [x, y] = [order(a), order(b)]; return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; })
    .map((x) => ({ section: CHECKS, text: checkKey(x), category: x.category, origins: [], sources: x.sources, check: x,
      kind: x.whole ? "Dokument" : "Dokumentstelle", exportText: `${place(x)}: ${x.text}`, html: checkHtml(t, x) }));
}

// ---------- Vom Team ergänzt ----------
/** entryName(Kategorie): Bezeichnung ihrer eigenen Zeilen. */
export const ownRows = (entryName) => ownEntries().map((x) => ({ section: x.section, text: x.text, category: x.category, origins: [], sources: [], kind: entryName(x.category),
  html: `<input class="input own" data-own maxlength="2000" value="${esc(x.text)}" aria-label="${esc(entryName(x.category))}">` }));
