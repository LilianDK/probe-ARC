// Fragen an die Unterlagen für ein Opportunity File beantworten: Felder des Deckblatts und Fragenkatalog. Beide nutzen den Chat.
import { api } from "./api.js";
import { askOnce } from "./ask.js";

// Gelten nur für die Antwort, die Suche läuft mit der Frage selbst
const COVER_STYLE = "\nAntworte so knapp wie auf einem Deckblatt: nur die gesuchte Angabe in Stichworten, kein ganzer Satz.";
const CATALOG_STYLE = "\nAntworte in höchstens drei kurzen Sätzen.";
const REFERENCE_STYLE = `${CATALOG_STYLE} Absätze mit der Fundstelle „Referenzdokument“ stammen nicht aus der Ausschreibung, sie sind ein eigener Text `
  + "zum Abgleich. Mache deutlich, was aus der Ausschreibung und was aus dem Referenzdokument stammt.";

/** Fragen nacheinander stellen. questions: [{id, name, question, needs_reference}], store(Frage, {field, text, sources, references, unsuitable})
    speichert eine Antwort, leer heißt nicht gefunden. unsuitable: Grund, warum die Frage nicht in die Phase passt. references: benutzte Stellen des Referenzdokuments. t wie bei mountChat (chat.js). Liefert die Fehler je Frage. */
async function answerAll(t, what, questions, style, separator, { phase, onStep, store }) {
  const failed = [];
  for (const [i, q] of questions.entries()) {
    onStep(`${what} ${i + 1}/${questions.length}: ${q.name}`);
    let reference = [];
    if (q.needs_reference) {
      try {
        // Nummern schließen an die Ausschreibung an, so bleibt die Herkunft jeder Quelle eindeutig
        reference = (await api.getReference(q.id)).map((p) => ({ ...p, number: p.number + t.passages.length }));
      } catch (err) {
        if (err.fatal) throw err;
        failed.push(`${what}, ${q.name}: ${err.message}`);
        continue;
      }
    }
    const { error, fatal, answer } = await askOnce(t, q.question, { style: reference.length ? REFERENCE_STYLE : style, reference, phase });
    if (error) failed.push(`${what}, ${q.name}: ${error}`);
    if (fatal) break;
    if (error) continue;
    const points = answer.found ? answer.points : [];
    const used = [...new Set(points.flatMap((p) => p.sources))];
    await store(q, { field: q.id, text: points.map((p) => p.text).join(separator).slice(0, 5000), sources: used.filter((n) => n <= t.passages.length),
      references: reference.filter((p) => used.includes(p.number)).map(({ location, text }) => ({ location, text })), unsuitable: answer.unsuitable || "" });
  }
  return failed;
}

/** Alle Felder befüllen, die nicht von Hand eingetragen sind.
    onStep(Text) meldet den Fortschritt, onCover(Deckblatt) jeden neuen Stand. Liefert die Fehler je Feld. */
export async function fillCover(id, t, { onStep, onCover = () => {} }) {
  const fields = await api.getCoverFields();
  if (!fields.length) return [];
  const cover = await api.getCover(id);
  return answerAll(t, "Deckblatt", fields.filter((f) => !cover[f.id]?.edited), COVER_STYLE, "; ",
    { onStep, store: async (f, { references, unsuitable, ...value }) => onCover(await api.saveCover(id, value)) });
}

/** Phase laut Einstufung der KI, leer bei „nicht eindeutig“. */
export const verdictPhase = (verdict) => (["RFI", "RFP"].includes(verdict) ? verdict : "");

/** Liefert answerOf(Frage, Antworten): die gespeicherte Antwort zu einer Frage oder null. Eine Antwort der KI gilt nur, solange Frage,
    Referenzdokument und Phase gleich sind. Antworten aus Versionen vor 0.15.0 kennen keine Phase, für sie zählt die Einstufung. */
export const answersFor = (phase, verdict) => (q, answers) => {
  const found = answers[q.id];
  if (!found || found.edited) return found || null;
  return found.question === q.question && found.reference_key === q.reference_key && (found.phase ?? verdictPhase(verdict)) === phase ? found : null;
};

/** Fehlt noch der Text des Referenzdokuments? Dann wird die Frage nicht gestellt. */
export const isWaiting = (q) => Boolean(q.needs_reference && !q.reference);

/** Fragenkatalog beantworten, außer was von Hand eingetragen ist. missing: nur Fragen, die noch nicht gestellt wurden. */
export async function fillCatalog(id, t, { missing = false, onStep, onAnswers = () => {} }) {
  const catalog = await api.getCatalog();
  if (!catalog.length) return [];
  const { answers, phase: chosen, data } = await api.getOpportunity(id);
  const phase = chosen || verdictPhase(data.verdict);
  const answerOf = answersFor(phase, data.verdict);
  const open = catalog.filter((q) => { const a = answerOf(q, answers); return !isWaiting(q) && (!a || (!missing && !a.edited)); });
  return answerAll(t, "Fragenkatalog", open.map((q) => ({ ...q, name: q.question.length > 80 ? `${q.question.slice(0, 80)}…` : q.question })), CATALOG_STYLE, " ",
    { phase, onStep, store: async ({ topic, question, reference_key }, value) => onAnswers(await api.saveAnswer(id, { ...value, topic, question, reference_key, phase })) });
}
