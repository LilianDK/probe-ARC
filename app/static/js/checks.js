// Prüfliste eines Opportunity Files: Die KI liest alle Unterlagen und listet je Kategorie die betroffenen Dokumente und Stellen
import { api } from "./api.js";

/** Ist die Kategorie in diesem Opportunity File ausgewählt? choices: Entscheidungen des Teams, sonst gilt die Vorauswahl. */
export const isActive = (category, choices) => choices[category.id] ?? category.preset;

/** Absätze in Portionen von höchstens limit Zeichen. */
function portions(passages, limit) {
  const result = [];
  let size = Infinity;
  for (const p of passages) {
    if (size + p.text.length > limit) { result.push([]); size = 0; }
    result.at(-1).push(p);
    size += p.text.length;
  }
  return result;
}

/** Funde an derselben Fundstelle zu einem Eintrag zusammenfassen. */
function mergeByPlace(t, document, found) {
  const items = new Map();
  for (const { category, text, sources } of found) {
    const location = t.passages[sources[0] - 1].location;
    const key = JSON.stringify([category, location]);
    const item = items.get(key) || { category, document, whole: false, location, text: "", sources: [] };
    item.text = [item.text, text].filter(Boolean).join(" ").slice(0, 5000);
    item.sources = [...new Set([...item.sources, ...sources])];
    items.set(key, item);
  }
  return [...items.values()];
}

/** Beschreibung des ganzen Dokuments für Kategorien mit mehreren Stellen. Bei nur einer sagt sie schon alles. */
async function describe(t, document, categories, items) {
  const groups = categories.map((c) => ({ id: c.id, name: c.name, items: items.filter((x) => x.category === c.id) })).filter((g) => g.items.length > 1);
  if (!groups.length) return [];
  const texts = await api.describeChecks(t.name, document, groups.map(({ id, name, items: list }) => ({ id, name, texts: list.map((x) => x.text) })));
  return groups.filter((g) => texts[g.id]).map((g) => ({ category: g.id, document, whole: true, location: "", text: texts[g.id].slice(0, 5000), sources: [] }));
}

/** Alle Dokumente für diese Kategorien durchsuchen. t: {name, passages}, limit: Zeichen je Anfrage an die KI.
    onStep(Text) meldet den Fortschritt, onChecks(Prüfliste) jeden neuen Stand. Liefert die Fehler. Ein Dokument mit Fehler behält seinen alten Stand. */
export async function fillChecks(id, t, categories, { limit, onStep, onChecks = () => {} }) {
  if (!categories.length) return [];
  const tasks = categories.map(({ id: key, name, task }) => ({ id: key, name, task }));
  const documents = [...new Set(t.passages.map((p) => p.document))];
  const failed = [];
  for (const [i, document] of documents.entries()) {
    const step = `Unterlagen prüfen ${i + 1}/${documents.length}: ${document}`;
    try {
      const found = [];
      const batches = portions(t.passages.filter((p) => p.document === document), limit);
      for (const [k, batch] of batches.entries()) {
        onStep(batches.length > 1 ? `${step}, Portion ${k + 1}/${batches.length}` : step);
        found.push(...await api.findChecks(t.name, tasks, batch));
      }
      const items = mergeByPlace(t, document, found);
      let whole = [];
      try {
        whole = await describe(t, document, categories, items);
      } catch (err) {   // die Stellen sind auch ohne sie brauchbar
        if (err.fatal) throw err;
        failed.push(`Prüfliste, Beschreibung von ${document}: ${err.message}`);
      }
      onChecks(await api.saveChecks(id, document, categories.map((c) => c.id), [...whole, ...items]));
    } catch (err) {
      if (err.fatal) throw err;
      failed.push(`Prüfliste, ${document}: ${err.message}`);
    }
  }
  return failed;
}
