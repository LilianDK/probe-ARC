// Arbeitsliste: Anforderungen und Nachweise nach Kategorien oder als Tabelle, mit Export nach Excel
import { $, errorHtml, esc, saveBlob, settings } from "../dom.js";
import { api } from "../api.js";
import { hint, passage, place } from "../viewer/html.js";
import { checkHtml, entriesOf, entryOf, MESSAGE, noteHtml, renderCounts, rowAttributes, save, taskHtml } from "./progress.js";
import { all, itemHtml } from "./sections.js";

const KINDS = ["muss", "nachweise", "deliverables", "kompetenzen", "soll"];   // Bestandteile der Auswertung, die abzuarbeiten sind
const NONE = "Ohne Kategorie";
const VIEWS = { groups: "Kategorien", table: "Liste" };

/** Teil der Anatomie, aus dem die meisten Quellen stammen. Zählt nur, wenn es ihn als Kategorie gibt. */
function categoryBySources(t, item, categories) {
  let best = "";
  let most = 0;
  for (const p of t.parts) {
    const n = item.sources.filter((x) => p.numbers.includes(x)).length;
    if (n > most && categories.some((c) => c.id === p.id)) { best = p.id; most = n; }
  }
  return best;
}

/** Alle Einträge: {section, text, kind, html, auto, sources}. Einträge mit Stand aus einer früheren Auswertung stehen am Ende. */
function readRows(t, titles, categories) {
  const rows = KINDS.flatMap((section) => all(t, section).map((i) => ({
    section, text: [i.label, i.text].filter(Boolean).join(": "), kind: titles[section], html: itemHtml(t, i),
    auto: categoryBySources(t, i, categories), sources: i.sources })));
  const known = new Set(rows.map((r) => `${r.section}|${r.text}`));
  const old = entriesOf(KINDS).filter((x) => !known.has(`${x.section}|${x.text}`))
    .map((x) => ({ section: x.section, text: x.text, kind: `${titles[x.section]}, frühere Auswertung`, html: esc(x.text), auto: "", sources: [] }));
  return [...rows, ...old];
}

export function initWorklist(t, titles, { text: name, categories }) {
  const root = $("worklist");
  const rows = readRows(t, titles, categories);
  let view = settings.get("worklist-view") === "table" ? "table" : "groups";
  let onlyOpen = false;
  let filter = "*";   // Kategorie in der Listenansicht, * = alle

  const categoryOf = (r) => {
    const chosen = entryOf(r.section, r.text).category;
    return categories.some((c) => c.id === chosen) ? chosen : r.auto;
  };

  /** [{id, name, rows}] in der Reihenfolge der Einstellungen, was nirgends passt am Ende. */
  function groups() {
    const found = [...categories, { id: "", name: NONE }].map((c) => ({ ...c, rows: rows.filter((r) => categoryOf(r) === c.id) }));
    return found.filter((g) => g.rows.length);
  }

  const kindHtml = (r) => `<span class="acc-meta label">${esc(r.kind)}</span>`;

  const groupsHtml = () => groups().map((g) => `<details class="part" data-group open><summary>${esc(g.name)} <span class="acc-meta label" data-tasks></span></summary>
    <ul class="tasks">${g.rows.map((r) => taskHtml(r.section, r.text, `${r.html} ${kindHtml(r)}`)).join("")}</ul></details>`).join("");

  const options = (list, chosen) => list.map(([id, title]) => `<option value="${esc(id)}"${id === chosen ? " selected" : ""}>${esc(title)}</option>`).join("");

  function rowHtml(r, category) {
    const e = entryOf(r.section, r.text);
    const choices = [...categories.map((c) => [c.id, c.name]), ...(category ? [] : [["", NONE]])];
    return `<tr ${rowAttributes(r.section, r.text)} data-category="${esc(category)}"><td>${checkHtml(e)}</td>
      <td><select class="input" data-choose aria-label="Kategorie">${options(choices, category)}</select></td><td>${esc(r.kind)}</td>
      <td>${r.html}${MESSAGE}</td><td>${noteHtml(e)}</td></tr>`;
  }

  const tableHtml = () => `<div class="table-wrap"><table class="worklist"><thead><tr><th><span class="sr-only">Erledigt</span>✓</th><th>Kategorie</th><th>Art</th><th>Eintrag</th><th>Zuständig, Notiz</th></tr></thead>
    <tbody>${groups().flatMap((g) => g.rows.map((r) => rowHtml(r, g.id))).join("")}</tbody></table></div>`;

  function toolsHtml() {
    const views = Object.entries(VIEWS).map(([id, title]) => `<button class="tab" type="button" data-view="${id}" aria-pressed="${id === view}">${title}</button>`).join("");
    const found = groups();
    if (!found.some((g) => g.id === filter)) filter = "*";
    return `<div class="worklist-tools"><div class="switch" role="group" aria-label="Ansicht">${views}</div>
      ${view === "table" ? `<select class="input" data-filter aria-label="Nach Kategorie filtern">${options([["*", "Alle Kategorien"], ...found.map((g) => [g.id, g.name])], filter)}</select>` : ""}
      <label class="check"><input type="checkbox" data-open${onlyOpen ? " checked" : ""}> nur offene</label>
      <span class="spacer"></span><button class="secondary" type="button" data-excel>Als Excel exportieren</button></div><div id="worklist-msg" class="msg"></div>`;
  }

  /** Ausblenden statt neu zeichnen, damit laufende Eingaben erhalten bleiben. */
  function applyFilter() {
    root.querySelectorAll("[data-section]").forEach((el) => {
      el.hidden = (onlyOpen && el.querySelector("[data-done]").checked) || (view === "table" && filter !== "*" && el.dataset.category !== filter);
    });
  }

  function render() {
    root.innerHTML = rows.length ? toolsHtml() + (view === "table" ? tableHtml() : groupsHtml()) : hint("In den Unterlagen nichts gefunden.");
    applyFilter();
    renderCounts();
  }

  /** Immer die ganze Liste, unabhängig vom Filter. */
  async function exportExcel() {
    try {
      const data = groups().flatMap((g) => g.rows.map((r) => {
        const { done, note } = entryOf(r.section, r.text);
        return { category: g.name, kind: r.kind, text: r.text, done, note, source: r.sources.map((n) => place(passage(t, n))).join("; ") };
      }));
      saveBlob(await api.exportWorklist({ name, title: document.querySelector(".cover-title").value, rows: data }), `${name.replace(/[\\/:*?"<>|]+/g, "_")}.xlsx`);
      $("worklist-msg").textContent = "";
    } catch (err) {
      $("worklist-msg").innerHTML = errorHtml(err.message);
    }
  }

  root.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (button?.dataset.view) { view = button.dataset.view; settings.set("worklist-view", view); render(); }
    if (button && "excel" in button.dataset) exportExcel();
  });
  root.addEventListener("change", (e) => {
    const { dataset } = e.target;
    if ("open" in dataset) onlyOpen = e.target.checked;
    if ("filter" in dataset) filter = e.target.value;
    if ("choose" in dataset) { save(e.target.closest("tr"), { category: e.target.value }); render(); }
    if (!("note" in dataset)) applyFilter();
  });
  render();
}
