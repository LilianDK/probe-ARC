// Datei für spotter-ARC aus einer gespeicherten Ausschreibung. Formular und Download stehen in spotter-form.js.
import { $ } from "../dom.js";
import { amount } from "../report.js";
import { downloadEntry, entryHtml, fillEntry, suggestEntry } from "../spotter-form.js";

/** Angaben für den Bericht, die geprüften Werte kommen aus dem Formular. null = es gibt keinen Bericht. */
function reportOf(t, entry) {
  if (!Object.keys(t.content).length && !Object.keys(t.contract).length) return null;
  const { verdict, content, contract, clauses, passages } = t;
  return { title: entry.title || t.title, client: entry.client, deadline: entry.deadline || null, volume_eur: amount(entry.volume_eur),
    verdict, content, contract, clauses, passages };
}

/** title: Titel vom Deckblatt, falls er dort geändert wurde. */
export function initSpotter(t, title) {
  const root = $("spotter-entry");
  const s = { entry: suggestEntry({ ...t, title }) };
  const render = () => {
    root.innerHTML = entryHtml(s);
    fillEntry(root, s.entry);
  };
  root.addEventListener("input", (e) => { if (e.target.dataset.entry) s.entry[e.target.dataset.entry] = e.target.value; });
  root.addEventListener("submit", (e) => {
    e.preventDefault();
    downloadEntry(e.target, s, reportOf(t, s.entry), render);
  });
  render();
}
