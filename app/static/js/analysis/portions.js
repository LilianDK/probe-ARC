// Lange Texte in Portionen teilen, die in das Kontextfenster passen, und Portion für Portion abarbeiten
import { split } from "../dom.js";
import { attempt } from "./job.js";

/** Absätze einer Ausschreibung in Portionen für die KI. */
export const portions = (t, passages) => split(passages, (p) => p.text.length, t.chunkChars || 12000);

/** call(Portion) für jede Portion ausführen und onResult mit jeder brauchbaren Antwort aufrufen.
    before(i, Anzahl) läuft vor jeder Portion. Liefert die Zahl der beantworteten Portionen. */
export async function eachPortion(t, batches, { what, before, call, onResult }) {
  let answered = 0;
  for (const [i, batch] of batches.entries()) {
    before(i, batches.length);
    const result = await attempt(t, batches.length > 1 ? `${what}, Portion ${i + 1}` : what, () => call(batch));
    if (!result) continue;
    answered += 1;
    onResult(result);
  }
  return answered;
}
