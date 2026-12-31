// Kleine Hilfsfunktionen für DOM, Texte und Browser-Speicher

export const $ = (id) => document.getElementById(id);

/** Text für die Ausgabe in HTML entschärfen. */
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Inhalte aus Unterlagen, KI oder Eingaben: Der Umschalter für Englisch lässt sie stehen (lang.js). */
export const asIs = (s) => `<span translate="no">${esc(s)}</span>`;

/** Base64 aus der API in Bytes umwandeln. */
export const base64ToBytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

// Meldungen in einem Meldungsfeld
export const errorHtml = (text) => `<span class="status-err">${esc(text)}</span>`;
export const okHtml = (text) => `<span class="status-ok">${esc(text)}</span>`;

/** Anzahl mit passendem Wort, z. B. count(2, "Absatz", "Absätze") -> "2 Absätze". */
export const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/** Datum für die Anzeige, z. B. "24.12.2026". */
export const dateText = (iso) => new Date(iso).toLocaleDateString(Lang.locale, { day: "2-digit", month: "2-digit", year: "numeric" });

/** Der Reihe nach auf Gruppen verteilen, deren Größe zusammen höchstens limit ist. */
export function split(items, sizeOf, limit) {
  const groups = [];
  let size = Infinity;
  for (const item of items) {
    if (size + sizeOf(item) > limit) { groups.push([]); size = 0; }
    groups.at(-1).push(item);
    size += sizeOf(item);
  }
  return groups;
}

/** Löschen erst beim zweiten Klick: Der erste ändert nur die Aufschrift und liefert false. */
export function isSure(button, question) {
  if (button.dataset.sure) return true;
  button.dataset.sure = "1";
  button.textContent = question;
  return false;
}

/** Eine Aktion erst beim zweiten Klick ausführen, weil dabei eigene Prompts verloren gehen. Nach vier Sekunden zurück auf Anfang. */
export function confirmClick(button, action) {
  const label = Lang.source(button);   // der deutsche Text, auch wenn gerade der englische dasteht
  let timer = null;
  const reset = () => { clearTimeout(timer); timer = null; button.textContent = label; };
  button.addEventListener("click", () => {
    if (timer) { reset(); action(); return; }
    button.textContent = "Wirklich? Eigene Prompts werden gelöscht";
    timer = setTimeout(reset, 4000);
  });
}

/** Datei im Browser speichern. */
export function saveBlob(blob, name) {
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// Einstellungen im Browser merken. Kann in privaten Fenstern fehlen, daher immer abgesichert.
// Texte werden unverändert gespeichert (das Farbschema liest index.html direkt), alles andere als JSON.
export const settings = {
  get(key, fallback = null) {
    let raw;
    try { raw = localStorage.getItem(key); } catch { return fallback; }
    if (raw === null) return fallback;
    try { return JSON.parse(raw); } catch { return raw; }
  },
  set(key, value) {
    try { localStorage.setItem(key, typeof value === "string" ? value : JSON.stringify(value)); } catch { /* ohne Speicher weiterarbeiten */ }
  },
};
