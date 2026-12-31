// Release Notes: zeigt release-notes.md in einem Fenster, auf Englisch release-notes.en.md.
// Unterstützt "## Überschrift", "- Punkt", **fett**, [Text](https://…) und normale Absätze.
import { $, esc, errorHtml } from "./dom.js";

const inline = (s) => esc(s)
  .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
  .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

function render(text) {
  let html = "";
  let list = false;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    const item = line.match(/^[-*]\s+(.*)/);
    if (list && !item) { html += "</ul>"; list = false; }
    if (item) {
      if (!list) { html += "<ul>"; list = true; }
      html += `<li>${inline(item[1])}</li>`;
    } else if (/^#+\s/.test(line)) html += `<h3>${inline(line.replace(/^#+\s+/, ""))}</h3>`;
    else if (line) html += `<p>${inline(line)}</p>`;
  }
  return html + (list ? "</ul>" : "");
}

async function open() {
  $("notes").showModal();
  try {
    const r = await fetch(Lang.current === "en" ? "release-notes.en.md" : "release-notes.md", { cache: "no-cache" });
    if (!r.ok) throw new Error();
    $("notes-body").innerHTML = render(await r.text()) || '<p class="hint">Noch keine Einträge.</p>';
  } catch {
    $("notes-body").innerHTML = errorHtml("Die Release Notes konnten nicht geladen werden.");
  }
}

export function initNotes() {
  $("notes-open").addEventListener("click", open);
  $("notes-close").addEventListener("click", () => $("notes").close());
  $("notes").addEventListener("click", (e) => { if (e.target === $("notes")) $("notes").close(); });  // Klick daneben
}
