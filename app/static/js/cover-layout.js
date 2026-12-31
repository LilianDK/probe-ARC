// Aussehen des Bid-Deckblatts: Anordnung der Felder und Vorschau als A4-Blatt.
// 1 = linke Spalte, 2 = rechte Spalte, 3 = über beide Spalten
import { esc } from "./dom.js";

export const COLUMNS = { 1: "linke Spalte", 2: "rechte Spalte", 3: "über beide Spalten" };

/** Platz je Feld als Attribut style, in der Reihenfolge der Felder (.cover-grid in components.css).
    Jede Spalte füllt sich von oben, ein Feld über beide Spalten beginnt unter allem davor. */
export function placed(fields) {
  const next = { 1: 1, 2: 1 };   // nächste freie Zeile je Spalte
  return fields.map(({ column }) => {
    if (column !== 3) return `style="--row:${next[column]++};--column:${column}"`;
    const row = Math.max(next[1], next[2]);
    next[1] = next[2] = row + 1;
    return `style="--row:${row};--column:1 / -1"`;
  });
}

/** Das Deckblatt, wie es gedruckt aussieht (.sheet in components.css). fields: [{name, column, text, note}], note ist HTML für die Herkunft. */
export function sheetHtml(title, fields) {
  const places = placed(fields);
  return `<div class="sheet"><div class="sheet-page"><span class="label">Opportunity File</span><strong>${esc(title)}</strong>
    <div class="cover-grid">${fields.map((f, i) => `<div ${places[i]}><span class="label">${esc(f.name) || "Name des Feldes"}</span>
      <p translate="no">${esc(f.text)}</p><small>${f.note}</small></div>`).join("")}</div></div></div>`;
}
