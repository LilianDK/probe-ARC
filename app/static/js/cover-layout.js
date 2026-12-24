// Anordnung der Felder auf dem Bid-Deckblatt: 1 = linke Spalte, 2 = rechte Spalte, 3 = über beide Spalten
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
