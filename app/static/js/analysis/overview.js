// Gesamtzusammenfassung und Vorschlag für spotter-ARC. Der Eintrag selbst entsteht erst nach OK (spotter-form.js).
import { api } from "../api.js";
import { verdictOf } from "../state.js";
import { suggestEntry } from "../spotter-form.js";
import { attempt } from "./job.js";

const START_CHARS = 4000;   // vom Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber

export async function summarize(t) {
  const start = [];
  let size = 0;
  for (const p of t.passages) {
    size += p.text.length;
    if (size > START_CHARS) break;
    start.push(p);
  }
  t.overview = await attempt(t, "Zusammenfassung", () => api.overview(t.name, verdictOf(t), t.parts.flatMap((p) => p.summary), start));
  if (t.overview && !t.spotter) t.entry = suggestEntry({ ...t.overview, title: t.overview.title || t.name, verdict: verdictOf(t) });
}
