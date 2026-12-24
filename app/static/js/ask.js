// Eine Frage an die Unterlagen stellen: einlesen, Textstellen suchen, Antwort holen. t wie bei mountChat (chat.js).
import { api } from "./api.js";
import { indexPassages } from "./embed.js";

const HISTORY = 20;   // so viele beantwortete Fragen gehen höchstens mit, wie viele davon zählen, steht in der Steering-Datei

// Wo gesucht wird, sonst die Kennung eines Teils der Anatomie
export const AUTO = "";
export const EVERYWHERE = "*";

/** Teile mit Absätzen. Vor der Zuordnung der Absätze gibt es noch keine. */
export const usedParts = (t) => t.parts.filter((p) => p.passages.length);

/** Absätze mit den Teilen der Anatomie, denen die KI sie bei der Auswertung zugeordnet hat. */
function withParts(t) {
  const parts = new Map();
  for (const x of t.parts) x.passages.forEach((p) => parts.set(p.number, [...(parts.get(p.number) || []), x.id]));
  return t.passages.map((p) => ({ ...p, parts: parts.get(p.number) || [] }));
}

/** Beantwortete Fragen für Rückfragen. */
const historyOf = (t) => t.chat.filter((c) => c.answer?.found).slice(-HISTORY)
  .map((c) => ({ question: c.question, answer: c.answer.points.map((p) => p.text).join(" ").slice(0, 2000) }));

/** Eintrag im Verlauf: {question, progress | error | answer, passages, names, only, widened, numbers} und die Angaben der Suche
    (app/llm/retrieval.py, Found). choice: AUTO, EVERYWHERE oder die Kennung eines Teils.
    style: Zusatz zur Frage, der nur für die Antwort gilt und nicht für die Suche.
    reference: Absätze eines Referenzdokuments, das nur für diese Frage zählt, nummeriert im Anschluss an t.passages.
    phase: RFI oder RFP, damit die KI bei einem RFI auch sagt, ob die Frage dort passt (answer.unsuitable). */
export async function ask(t, question, choice, redraw, { style = "", reference = [], phase = "" } = {}) {
  const history = historyOf(t);
  const tagged = withParts(t);
  // passages merken: „Neu auswerten“ legt für die Ausschreibung eine neue Liste an
  const entry = { question, passages: t.passages, names: Object.fromEntries(t.parts.map((x) => [x.id, x.name])),
    only: [AUTO, EVERYWHERE].includes(choice) ? "" : choice };
  const half = reference.length > 0;
  let extra = [];   // passende Absätze des Referenzdokuments
  const step = (text) => { entry.progress = text; redraw(); };

  async function search(parts) {
    step("Passende Textstellen werden gesucht");
    Object.assign(entry, await api.chatSearch({ name: t.name, question, history, passages: tagged, parts, only: entry.only, half }));
    step("Antwort wird formuliert");
    entry.answer = entry.numbers.length
      ? await api.chatAnswer({ name: t.name, question: question + style, history, passages: [...entry.numbers.map((n) => entry.passages[n - 1]), ...extra], phase })
      : { found: false, points: [] };
  }

  t.chat.push(entry);
  try {
    if (!t.indexed) {   // z. B. eine geladene Ausschreibung: erst einbetten, damit die Suche nicht alles auf einmal berechnen muss
      step("Unterlagen werden eingelesen");
      try { await indexPassages(t.passages, step); t.indexed = true; } catch { /* die Suche nennt den Grund */ }
    }
    if (half) {   // getrennt suchen, damit weder die Ausschreibung noch das Referenzdokument zu kurz kommt
      step("Referenzdokument wird durchsucht");
      try { await indexPassages(reference, () => {}); } catch { /* die Suche geht dann nur über Wörter */ }
      const { numbers } = await api.chatSearch({ name: t.name, question, history, passages: reference, half });
      extra = reference.filter((p) => numbers.includes(p.number));
    }
    await search(choice === AUTO ? usedParts(t).map(({ id, name, description = "" }) => ({ id, name, description })) : []);
    if (!entry.answer.found && !entry.only && entry.filtered.length) {   // Filter war zu eng: noch einmal überall suchen
      entry.widened = entry.filtered;
      await search([]);
    }
  } catch (err) {
    entry.error = err.message;
    entry.fatal = Boolean(err.fatal);
  }
  entry.progress = null;
  redraw();
}

/** Eine einzelne Frage ohne Gespräch stellen, z. B. für das Deckblatt. options wie bei ask(), das auch den Eintrag liefert. */
export async function askOnce(t, question, options) {
  const single = { ...t, chat: [] };
  await ask(single, question, AUTO, () => {}, options);
  t.indexed = single.indexed;
  return single.chat[0];
}
