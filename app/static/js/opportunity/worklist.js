// Arbeitsliste nach Kategorien oder als Tabelle, mit Export nach Excel. Je Kategorie: betroffene Dokumente und Stellen (Prüfliste),
// Anforderungen, Nachweise, Bieterfragen und Vertragsrisiken aus der Auswertung und eigene Einträge
import { $, errorHtml, esc, saveBlob, settings } from "../dom.js";
import { api } from "../api.js";
import { fillChecks, isActive } from "../checks.js";
import { hint, label, passage, place, refs } from "../viewer/html.js";
import { addEntry, checkHtml, entriesOf, entryOf, isOwn, MESSAGE, noteHtml, ownEntries, ownSection, removeEntry, renameEntry, renderCounts, rowAttributes, save, taskHtml } from "./progress.js";
import { all, itemHtml } from "./sections.js";

const KINDS = ["muss", "nachweise", "deliverables", "kompetenzen", "soll"];   // Bestandteile der Auswertung, die abzuarbeiten sind
const QUESTIONS = "fragen";
const CLAUSES = "klauseln";
const CHECKS = "pruefung";   // Dokumente und Stellen der Prüfliste, wie in storage/opportunities.py
const NONE = "Ohne Kategorie";
const VIEWS = { groups: "Kategorien", table: "Liste" };

/** Teile der Anatomie, aus denen die Quellen stammen, die mit den meisten zuerst. */
const partsOf = (t, sources) => t.parts.map((p) => [p.id, sources.filter((n) => p.numbers.includes(n)).length])
  .filter(([, n]) => n).sort((a, b) => b[1] - a[1]).map(([id]) => id);

/** Alle Einträge aus der Auswertung: {section, text, kind, html, origins, sources}.
    origins: Quellen (sources) der Kategorien, in die der Eintrag gehört, wichtigste zuerst. Einträge mit Stand aus einer früheren Auswertung stehen am Ende. */
function readRows(t, titles) {
  const kinds = { ...titles, [QUESTIONS]: "Bieterfragen", [CLAUSES]: "Vertragsrisiken" };
  const rows = [
    ...KINDS.flatMap((section) => all(t, section).map((i) => ({ section, text: [i.label, i.text].filter(Boolean).join(": "), html: itemHtml(t, i),
      origins: [`kind:${section}`, ...partsOf(t, i.sources)], sources: i.sources }))),
    ...t.clauses.map((c) => {
      const name = [c.clause, c.topic].filter(Boolean).join(" · ");
      return { section: CLAUSES, text: [name, c.issue].filter(Boolean).join(": "), sources: c.sources, origins: partsOf(t, c.sources),
        html: `<strong>${esc(name)}</strong> ${esc(c.issue)} ${refs(t, c)}` };
    }),
    ...t.parts.flatMap((p) => (p.questions || []).map((q) => ({ section: QUESTIONS, text: q.question, sources: q.sources, origins: [p.id],
      html: `<strong>${esc(q.question)}</strong> <span class="question-why">${esc([q.topic, q.issue].filter(Boolean).join(": "))} ${refs(t, q)}</span>` }))),
  ].map((r) => ({ ...r, kind: kinds[r.section] }));
  const unique = new Map(rows.map((r) => [`${r.section}|${r.text}`, r]));
  const old = entriesOf([...KINDS, QUESTIONS, CLAUSES]).filter((x) => !unique.has(`${x.section}|${x.text}`))
    .map((x) => ({ section: x.section, text: x.text, kind: `${kinds[x.section]}, frühere Auswertung`, html: esc(x.text), origins: [`kind:${x.section}`], sources: [] }));
  return [...unique.values(), ...old];
}

/** Daran hängen Haken und Notiz. Gleich wie _check_key in storage/opportunities.py. */
const checkKey = (x) => `${x.category}|${x.document}|${x.whole ? "*" : x.location}`;

const CHECK_LABEL = "Was zu prüfen und zu klären ist";

/** file: Antwort von api.getOpportunity. */
export function initWorklist(id, t, titles, { text: name, categories: available, chunk_chars: limit }, file) {
  const root = $("worklist");
  const found = readRows(t, titles);
  const documents = [...new Set(t.passages.map((p) => p.document))];
  let { categories: choices, checks } = file;
  let rows;         // alle Einträge
  let categories;   // ausgewählte Kategorien in der Reihenfolge der Einstellungen
  let view = settings.get("worklist-view") === "table" ? "table" : "groups";
  let onlyOpen = false;
  let filter = "*";    // Kategorie in der Listenansicht, * = alle
  let scanning = "";   // Fortschritt, solange die KI die Unterlagen durchsucht

  /** Kategorien, deren Stellen in der Prüfliste dieselben Absätze nennen, die mit den meisten zuerst. */
  function checkedIn(sources) {
    const hits = new Map(categories.map((c) => [c.id, 0]));
    for (const x of checks.items) {
      if (hits.has(x.category)) hits.set(x.category, hits.get(x.category) + x.sources.filter((n) => sources.includes(n)).length);
    }
    return [...hits].filter(([, n]) => n).sort((a, b) => b[1] - a[1]).map(([key]) => key);
  }

  /** Von Hand gewählt, sonst nach der Art des Eintrags, nach der Prüfliste und zuletzt nach dem Teil der Anatomie. */
  function categoryOf(r) {
    const chosen = entryOf(r.section, r.text).category || r.category;
    if (categories.some((c) => c.id === chosen)) return chosen;
    const bySource = (kind) => r.origins.filter((x) => x.startsWith("kind:") === kind).map((x) => categories.find((c) => c.sources.includes(x))?.id);
    return [...bySource(true), ...checkedIn(r.sources), ...bySource(false)].find(Boolean) || categories.find((c) => c.sources.includes("rest"))?.id || "";
  }

  function checkRows() {
    const order = (x) => [documents.indexOf(x.document), x.whole ? 0 : 1, x.sources[0] || 0];
    const list = checks.items.filter((x) => categories.some((c) => c.id === x.category))
      .map((x) => ({ ...x, sources: x.sources.filter((n) => passage(t, n)?.document === x.document) }))   // eine neue Auswertung kann anders zählen
      .sort((a, b) => { const [x, y] = [order(a), order(b)]; return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; });
    return list.map((x) => ({ section: CHECKS, text: checkKey(x), category: x.category, origins: [], sources: x.sources, check: x,
      kind: x.whole ? "Dokument" : "Dokumentstelle", exportText: `${place(x)}: ${x.text}`,
      html: `<strong>${esc(x.whole ? x.document : place(x))}</strong> ${x.sources.length ? refs(t, x) : ""}
        <textarea class="input" rows="1" maxlength="5000" data-check placeholder="${CHECK_LABEL}" aria-label="${CHECK_LABEL}">${esc(x.text)}</textarea>` }));
  }

  const entryName = (category) => available.find((c) => c.id === category)?.entry || "Eintrag";

  const ownRows = () => ownEntries().map((x) => ({ section: x.section, text: x.text, category: x.category, origins: [], sources: [], kind: entryName(x.category),
    html: `<input class="input own" data-own maxlength="2000" value="${esc(x.text)}" aria-label="${esc(entryName(x.category))}">` }));

  function refresh() {
    categories = available.filter((c) => isActive(c, choices));
    rows = [...checkRows(), ...found, ...ownRows()];
  }

  /** Ausgewählte Kategorien, deren Unterlagen noch nicht vollständig durchsucht sind. */
  const unchecked = () => categories.filter((c) => c.task && !documents.every((d) => checks.checked[c.id]?.includes(d)));

  /** [{id, name, rows}] in der Reihenfolge der Einstellungen, was nirgends passt am Ende. */
  function groups() {
    const list = [...categories, { id: "", name: NONE }].map((c) => ({ ...c, rows: rows.filter((r) => categoryOf(r) === c.id) }));
    return list.filter((g) => g.id || g.rows.length);
  }

  const kindHtml = (r) => (r.check || isOwn(r.section) ? "" : `<span class="acc-meta label">${esc(r.kind)}</span>`);

  const removeHtml = (r) => (isOwn(r.section) ? '<button class="icon" type="button" data-delete title="Eintrag löschen" aria-label="Eintrag löschen">✕</button>' : "");

  const pickerHtml = () => `<div class="picker" role="group" aria-label="Kategorien auswählen"><span class="hint">Kategorien an- und abwählen:</span>${available.map((c) => {
    const on = isActive(c, choices);
    return `<button class="chip" type="button" data-pick="${esc(c.id)}" aria-pressed="${on}">${on ? "✓" : "+"} ${esc(c.name)}</button>`;
  }).join("")}</div>`;

  /** Unterlagen durchsuchen: für alles, was noch offen ist, sonst alles neu. */
  function scanHtml() {
    if (!categories.some((c) => c.task) || !documents.length) return "";
    const open = unchecked();
    return `<div class="scan"><button class="secondary" type="button" data-scan${scanning ? " disabled" : ""}>${open.length ? "Unterlagen durchsuchen" : "Unterlagen neu durchsuchen"}</button>
      <span id="scan-msg" class="hint">${scanning ? `${esc(scanning)} …` : open.length ? `Noch nicht durchsucht für: ${esc(open.map((c) => c.name).join(", "))}` : "Von Hand geänderte Beschreibungen bleiben erhalten."}</span></div>`;
  }

  /** Eintrag ergänzen, in der Tabelle mit Wahl der Kategorie. In der Ansicht nach Kategorien hat jede ihren eigenen Knopf. */
  const addHtml = () => (categories.length ? `<form class="add-entry"><select class="input" aria-label="Kategorie des Eintrags">${options(categories.map((c) => [c.id, c.name]), null)}</select>
    <input class="input" maxlength="2000" required placeholder="Eigene Zeile" aria-label="Eigene Zeile"><button class="secondary" type="submit">Hinzufügen</button></form>` : "");

  const missingHtml = () => t.parts.filter((p) => !p.questions && (p.summary.length || p.error))
    .map((p) => hint(`${esc(p.name)}: Der Fragenkatalog konnte nicht erstellt werden.`)).join("");

  const emptyText = (g) => (categories.some((c) => c.id === g.id && c.task) && !unchecked().some((c) => c.id === g.id) ? "In den Unterlagen wurde dazu nichts gefunden." : "Noch keine Einträge.");

  function groupHtml(g) {
    const described = new Set(g.rows.filter((r) => r.check?.whole).map((r) => r.check.document));
    const item = (r) => taskHtml(r.section, r.text, `${r.html} ${kindHtml(r)}`, removeHtml(r), r.check && !r.check.whole && described.has(r.check.document) ? "nested" : "");
    const block = (title, list) => (list.length ? `${title ? label(title) : ""}<ul class="tasks">${list.map(item).join("")}</ul>` : "");
    const [toCheck, own] = [g.rows.filter((r) => r.check), g.rows.filter((r) => isOwn(r.section))];
    return `<details class="part" data-group open><summary>${esc(g.name)} <span class="acc-meta label" data-tasks></span></summary>
      ${g.rows.length ? "" : hint(emptyText(g))}
      ${block("Betroffene Dokumente und Stellen", toCheck)}${block(toCheck.length ? "Weitere Einträge aus der Auswertung" : "", g.rows.filter((r) => !r.check && !isOwn(r.section)))}
      ${block("Selbst ergänzt", own)}
      ${g.id ? `<button class="secondary add-row" type="button" data-add="${esc(g.id)}">+ ${esc(entryName(g.id))}</button>` : ""}</details>`;
  }

  const groupsHtml = () => groups().map(groupHtml).join("");

  const options = (list, chosen) => list.map(([id, title]) => `<option value="${esc(id)}"${id === chosen ? " selected" : ""}>${esc(title)}</option>`).join("");

  function rowHtml(r, category) {
    const e = entryOf(r.section, r.text);
    const targets = [...categories.map((c) => [c.id, c.name]), ...(category ? [] : [["", NONE]])];
    return `<tr ${rowAttributes(r.section, r.text)} data-category="${esc(category)}"><td>${checkHtml(e)}</td>
      <td><select class="input" data-choose aria-label="Kategorie">${options(targets, category)}</select></td><td>${esc(r.kind)}</td>
      <td>${r.html} ${removeHtml(r)}${MESSAGE}</td><td>${noteHtml(e)}</td></tr>`;
  }

  const tableHtml = () => `<div class="table-wrap"><table class="worklist"><thead><tr><th><span class="sr-only">Erledigt</span>✓</th><th>Kategorie</th><th>Art</th><th>Eintrag</th><th>Zuständig, Notiz</th></tr></thead>
    <tbody>${groups().flatMap((g) => g.rows.map((r) => rowHtml(r, g.id))).join("")}</tbody></table></div>`;

  function toolsHtml() {
    const views = Object.entries(VIEWS).map(([id, title]) => `<button class="tab" type="button" data-view="${id}" aria-pressed="${id === view}">${title}</button>`).join("");
    const list = groups();
    if (!list.some((g) => g.id === filter)) filter = "*";
    return `<div class="worklist-tools"><div class="switch" role="group" aria-label="Ansicht">${views}</div>
      ${view === "table" ? `<select class="input" data-filter aria-label="Nach Kategorie filtern">${options([["*", "Alle Kategorien"], ...list.map((g) => [g.id, g.name])], filter)}</select>` : ""}
      <label class="check"><input type="checkbox" data-open${onlyOpen ? " checked" : ""}> nur offene</label>
      <span class="spacer"></span><button class="secondary" type="button" data-excel>Als Excel exportieren</button></div><div id="worklist-msg" class="msg"></div>`;
  }

  /** Ausblenden statt neu zeichnen, damit laufende Eingaben erhalten bleiben. */
  function applyFilter() {
    root.querySelectorAll("[data-section]").forEach((el) => {
      el.hidden = (onlyOpen && el.querySelector("[data-done]").checked) || (view === "table" && filter !== "*" && el.dataset.category !== filter);
    });
  }

  const typing = () => root.contains(document.activeElement) && document.activeElement.matches("input.input, textarea");

  function render() {
    if (typing()) document.activeElement.blur();   // löst change aus, sonst ginge die laufende Eingabe verloren
    refresh();
    root.innerHTML = pickerHtml() + scanHtml() + toolsHtml() + missingHtml() + (view === "table" ? tableHtml() + addHtml() : groupsHtml());
    applyFilter();
    renderCounts();
  }

  /** Immer die ganze Liste, unabhängig vom Filter. */
  async function exportExcel() {
    try {
      const data = groups().flatMap((g) => g.rows.map((r) => {
        const { done, note } = entryOf(r.section, r.text);
        return { category: g.name, kind: r.kind, text: r.exportText || r.text, done, note, source: r.sources.map((n) => place(passage(t, n))).join("; ") };
      }));
      saveBlob(await api.exportWorklist({ name, title: document.querySelector(".cover-title").value, rows: data }), `${name.replace(/[\\/:*?"<>|]+/g, "_")}.xlsx`);
      $("worklist-msg").textContent = "";
    } catch (err) {
      $("worklist-msg").innerHTML = errorHtml(err.message);
    }
  }

  /** Aktion mit Speichern: danach neu zeichnen, ein Fehler steht über der Liste. */
  async function act(action) {
    let error = "";
    try { await action(); } catch (err) { error = errorHtml(`Nicht gespeichert: ${err.message}`); }
    render();
    $("worklist-msg").innerHTML = error;
  }

  async function scan() {
    const targets = unchecked().length ? unchecked() : categories.filter((c) => c.task);
    let failed;
    scanning = "Unterlagen durchsuchen";
    render();
    try {
      failed = await fillChecks(id, { name: t.title, passages: t.passages }, targets, { limit,
        onStep: (text) => { scanning = text; $("scan-msg").textContent = `${text} …`; },
        onChecks: (next) => { checks = next; if (!typing()) render(); } });
    } catch (err) {
      failed = [err.message];
    }
    scanning = "";
    render();
    $("worklist-msg").innerHTML = failed.map(errorHtml).join("<br>");
  }

  /** Leere Zeile zum Ausfüllen. Gespeichert wird sie, sobald etwas darin steht. */
  function newRow(button) {
    const category = button.dataset.add;
    const entry = entryName(category);
    button.insertAdjacentHTML("beforebegin", `<input class="input new-row" data-new="${esc(category)}" maxlength="2000" placeholder="${esc(entry)} eintragen" aria-label="${esc(entry)} eintragen">`);
    button.previousElementSibling.focus();
  }

  const addOwn = (category, text) => act(() => addEntry(ownSection(category), text, category));

  function renameOwn(input) {
    const { section, text } = input.closest("[data-section]").dataset;
    const next = input.value.trim();
    if (!next) input.value = text;
    else if (next !== text) act(() => renameEntry(section, text, next));
  }

  async function editCheck(input) {
    const row = input.closest("[data-section]");
    const item = checks.items.find((x) => checkKey(x) === row.dataset.text);
    item.text = input.value.trim();
    try {
      await api.editCheck(id, item);
      row.querySelector(".task-msg").innerHTML = "";
    } catch (err) {
      row.querySelector(".task-msg").innerHTML = errorHtml(`Nicht gespeichert: ${err.message}`);
    }
  }

  root.addEventListener("submit", (e) => {
    e.preventDefault();
    const [select, input] = e.target.elements;
    const text = input.value.trim();
    input.value = "";
    if (text) addOwn(select.value, text);
  });
  root.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches("[data-new], [data-own]")) e.target.blur(); });
  root.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    const { dataset } = button;
    if (dataset.view) { view = dataset.view; settings.set("worklist-view", view); render(); }
    if (dataset.pick) act(async () => { choices = await api.saveCategory(id, dataset.pick, button.getAttribute("aria-pressed") !== "true"); });
    if (dataset.add) newRow(button);
    if ("scan" in dataset) scan();
    if ("delete" in dataset) {
      if (!dataset.sure) { dataset.sure = "1"; button.textContent = "Löschen?"; return; }   // erst der zweite Klick löscht
      const { section, text } = button.closest("[data-section]").dataset;
      act(() => removeEntry(section, text));
    }
    if ("excel" in dataset) exportExcel();
  });
  root.addEventListener("change", (e) => {
    const { dataset } = e.target;
    if ("open" in dataset) onlyOpen = e.target.checked;
    if ("filter" in dataset) filter = e.target.value;
    if ("choose" in dataset) { save(e.target.closest("tr"), { category: e.target.value }); render(); }
    if ("check" in dataset) editCheck(e.target);
    if ("own" in dataset) renameOwn(e.target);
    if ("new" in dataset && e.target.value.trim()) addOwn(dataset.new, e.target.value.trim());
    if ("done" in dataset || "open" in dataset || "filter" in dataset) applyFilter();
  });
  render();
}
