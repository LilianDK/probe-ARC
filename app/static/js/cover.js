// Deckblatt eines Opportunity Files befüllen: Jedes Feld hat eine Frage, die der Chat aus den Unterlagen beantwortet
import { api } from "./api.js";
import { askOnce } from "./chat.js";

// Gilt nur für die Antwort, die Suche läuft mit der Frage selbst
const STYLE = "\nAntworte so knapp wie auf einem Deckblatt: nur die gesuchte Angabe in Stichworten, kein ganzer Satz.";

/** Alle Felder befüllen, die nicht von Hand eingetragen sind. t wie bei mountChat (chat.js).
    onStep(Text) meldet den Fortschritt, onCover(Deckblatt) jeden neuen Stand. Liefert die Fehler je Feld. */
export async function fillCover(id, t, { onStep, onCover = () => {} }) {
  const fields = await api.getCoverFields();
  if (!fields.length) return [];
  const cover = await api.getCover(id);
  const open = fields.filter((f) => !cover[f.id]?.edited);
  const failed = [];
  for (const [i, f] of open.entries()) {
    onStep(`Deckblatt ${i + 1}/${open.length}: ${f.name}`);
    const { error, fatal, answer } = await askOnce(t, f.question, STYLE);
    if (error) failed.push(`Deckblatt, ${f.name}: ${error}`);
    if (fatal) break;
    if (error) continue;
    const points = answer.found ? answer.points : [];
    onCover(await api.saveCover(id, { field: f.id, text: points.map((p) => p.text).join("; ").slice(0, 5000),
      sources: [...new Set(points.flatMap((p) => p.sources))] }));
  }
  return failed;
}
