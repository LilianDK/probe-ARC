// Arbeitsliste nach Kategorien oder als Tabelle, mit Export nach Excel. Je Kategorie: betroffene Dokumente und Stellen (Prüfliste),
// Anforderungen, Nachweise, Bieterfragen und Vertragsrisiken aus der Auswertung und eigene Einträge
import { $, count, errorHtml, esc, saveBlob, settings } from "../dom.js";
import { api } from "../api.js";
import { fillChecks, isActive } from "../checks.js";
import { hint, label, passage, place, refs } from "../viewer/html.js";
import { addEntry, entriesOf, entryOf, isOwn, MESSAGE, noteHtml, ownEntries, ownSection, removeEntry, renameEntry, rowAttributes, save, statusHtml } from "./progress.js";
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

/** Daran hängen Status und Notiz. Gleich wie _check_key in storage/opportunities.py. */
const checkKey = (x) => `${x.category}|${x.document}|${x.whole ? "*" : x.location}`;

const CHECK_LABEL = "Was zu prüfen und zu klären ist";

/** file: Antwort von api.getOpportunity. */
export function initWorklist(id, t, titles, { text: name, categories: available, statuses, chunk_chars: limit }, file) {
  const root = $("worklist");
  const found = readRows(t, titles);
  const documents = [...new Set(t.passages.map((p) => p.document))];
  let { categories: choices, checks } = file;
  let rows;         // alle Einträge
  let categories;   // ausgewählte Kategorien in der Reihenfolge der Einstellungen
  let view = settings.get("worklist-view") === "table" ? "table" : "groups";
  let stage = null;           // nur Einträge mit diesem Status zeigen, null = alle
  const opened = new Set();   // aufgeklappte Kategorien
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
    // Aus entfernten Kategorien bleibt sichtbar, woran schon jemand gearbeitet hat
    const list = checks.items.filter((x) => categories.some((c) => c.id === x.category) || x.edited || touched(entryOf(CHECKS, checkKey(x))))
      .map((x) => ({ ...x, sources: x.sources.filter((n) => passage(t, n)?.document === x.document) }))   // eine neue Auswertung kann anders zählen
      .sort((a, b) => { const [x, y] = [order(a), order(b)]; return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; });
    return list.map((x) => ({ section: CHECKS, text: checkKey(x), category: x.category, origins: [], sources: x.sources, check: x,
      kind: x.whole ? "Dokument" : "Dokumentstelle", exportText: `${place(x)}: ${x.text}`,
      html: `<strong>${esc(x.whole ? x.document : place(x))}</strong> ${x.sources.length ? refs(t, x) : ""}
        <textarea class="input" rows="1" maxlength="5000" data-check placeholder="${CHECK_LABEL}" aria-label="${CHECK_LABEL}">${esc(x.text)}</textarea>` }));
  }

  const touched = (e) => Boolean(e.status || e.note);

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

  /** Kategorien, die noch nicht in der Liste stehen, zum Hinzufügen. */
  function moreHtml() {
    const others = available.filter((c) => !isActive(c, choices));
    return `<details class="more"><summary>+ Kategorie hinzufügen</summary>${others.map((c) => `<button class="offer" type="button" data-include="${esc(c.id)}">
      <strong>${esc(c.name)}</strong><span>${esc(c.description)}</span></button>`).join("") || hint("Alle Kategorien stehen schon in der Liste. Neue legt der Admin auf der Hauptseite an.")}</details>`;
  }

  // ---------- Fortschritt ----------
  const statusOf = (r) => entryOf(r.section, r.text).status;

  /** Mittelwert der Einträge und ein Balken mit dem Anteil jeder Stufe. */
  function progressHtml(list) {
    if (!list.length) return '<span class="hint">leer</span>';
    const shares = statuses.map((x) => [x, list.filter((row) => statusOf(row) === x.value).length]).filter(([, n]) => n).reverse();
    const average = Math.round(list.reduce((sum, row) => sum + statusOf(row), 0) / list.length);
    return `<span class="hint">${count(list.length, "Eintrag", "Einträge")}</span><span class="stack" title="${shares.map(([x, n]) => `${n} × ${x.value} % ${esc(x.name)}`).join(", ")}">${shares
      .map(([x, n]) => `<i data-status="${x.value}" style="flex-grow:${n}"></i>`).join("")}</span><strong>${average} %</strong>`;
  }

  /** Stufen mit ihrer Anzahl, zugleich Legende und Filter. */
  const stagesHtml = () => statuses.map((x) => `<button class="status" type="button" data-only="${x.value}" data-status="${x.value}" aria-pressed="${stage === x.value}" title="${esc(x.description)}">${x.value} % ${esc(x.name)} <b>${rows.filter((row) => statusOf(row) === x.value).length}</b></button>`).join("");

  function renderProgress() {
    document.querySelector("[data-total]").innerHTML = progressHtml(rows);
    $("stages").innerHTML = stagesHtml();
    for (const g of groups()) {
      const el = root.querySelector(`[data-group="${CSS.escape(g.id)}"] .progress`);
      if (el) el.innerHTML = progressHtml(g.rows);
    }
  }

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

  function taskHtml(r, nested) {
    const e = entryOf(r.section, r.text);
    return `<li class="task${nested ? " nested" : ""}" ${rowAttributes(r.section, r.text)}><div>${r.html} ${kindHtml(r)}</div>
      <div class="task-side">${statusHtml(e, statuses)}${removeHtml(r)}${noteHtml(e)}</div>${MESSAGE}</li>`;
  }

  function groupHtml(g) {
    const described = new Set(g.rows.filter((r) => r.check?.whole).map((r) => r.check.document));
    const item = (r) => taskHtml(r, r.check && !r.check.whole && described.has(r.check.document));
    const block = (title, list) => (list.length ? `${title ? label(title) : ""}<ul class="tasks">${list.map(item).join("")}</ul>` : "");
    const [toCheck, own] = [g.rows.filter((r) => r.check), g.rows.filter((r) => isOwn(r.section))];
    return `<details class="part group" data-group="${esc(g.id)}"${opened.has(g.id) || stage !== null ? " open" : ""}><summary><span class="group-name">${esc(g.name)}</span><span class="progress"></span></summary>
      ${g.rows.length ? "" : hint(emptyText(g))}
      ${block("Betroffene Dokumente und Stellen", toCheck)}${block(toCheck.length ? "Weitere Einträge aus der Auswertung" : "", g.rows.filter((r) => !r.check && !isOwn(r.section)))}
      ${block("Selbst ergänzt", own)}
      ${g.id ? `<div class="group-foot"><button class="secondary" type="button" data-add="${esc(g.id)}">+ ${esc(entryName(g.id))}</button>
        <button class="ghost" type="button" data-exclude="${esc(g.id)}">Kategorie entfernen</button></div>` : ""}</details>`;
  }

  const groupsHtml = () => groups().map(groupHtml).join("");

  const options = (list, chosen) => list.map(([id, title]) => `<option value="${esc(id)}"${id === chosen ? " selected" : ""}>${esc(title)}</option>`).join("");

  function rowHtml(r, category) {
    const e = entryOf(r.section, r.text);
    const targets = [...categories.map((c) => [c.id, c.name]), ...(category ? [] : [["", NONE]])];
    return `<tr ${rowAttributes(r.section, r.text)} data-category="${esc(category)}"><td>${statusHtml(e, statuses)}</td>
      <td><select class="input" data-choose aria-label="Kategorie">${options(targets, category)}</select></td>
      <td><span class="kind">${esc(r.kind)}</span>${r.html} ${removeHtml(r)}${MESSAGE}</td><td>${noteHtml(e)}</td></tr>`;
  }

  const tableHtml = () => `<div class="table-wrap"><table class="worklist"><thead><tr><th>Status</th><th>Kategorie</th><th>Eintrag</th><th>Zuständig, Notiz</th></tr></thead>
    <tbody>${groups().flatMap((g) => g.rows.map((r) => rowHtml(r, g.id))).join("")}</tbody></table></div>`;

  function toolsHtml() {
    const views = Object.entries(VIEWS).map(([id, title]) => `<button class="tab" type="button" data-view="${id}" aria-pressed="${id === view}">${title}</button>`).join("");
    const list = groups();
    if (!list.some((g) => g.id === filter)) filter = "*";
    return `<div class="worklist-tools"><div class="switch" role="group" aria-label="Ansicht">${views}</div>
      ${view === "table" ? `<select class="input" data-filter aria-label="Nach Kategorie filtern">${options([["*", "Alle Kategorien"], ...list.map((g) => [g.id, g.name])], filter)}</select>` : ""}
      <span class="spacer"></span><button class="secondary" type="button" data-excel>Als Excel exportieren</button></div>
      <div id="stages" class="stages" role="group" aria-label="Nach Status filtern"></div><div id="worklist-msg" class="msg"></div>`;
  }

  /** Ausblenden statt neu zeichnen, damit laufende Eingaben erhalten bleiben. */
  function applyFilter() {
    root.querySelectorAll("[data-section]").forEach((el) => {
      el.hidden = (stage !== null && Number(el.querySelector("[data-stage]").value) !== stage) || (view === "table" && filter !== "*" && el.dataset.category !== filter);
    });
    root.querySelectorAll("[data-group]").forEach((el) => { el.hidden = stage !== null && !el.querySelector("[data-section]:not([hidden])"); });
  }

  const typing = () => root.contains(document.activeElement) && document.activeElement.matches("input.input, textarea");

  function render() {
    if (typing()) document.activeElement.blur();   // löst change aus, sonst ginge die laufende Eingabe verloren
    refresh();
    root.innerHTML = toolsHtml() + missingHtml() + (view === "table" ? tableHtml() + addHtml() : groupsHtml()) + moreHtml() + scanHtml();
    applyFilter();
    renderProgress();
  }

  /** Immer die ganze Liste, unabhängig vom Filter. */
  async function exportExcel() {
    try {
      const data = groups().flatMap((g) => g.rows.map((r) => {
        const { status, note } = entryOf(r.section, r.text);
        return { category: g.name, kind: r.kind, text: r.exportText || r.text, status, note, source: r.sources.map((n) => place(passage(t, n))).join("; ") };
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

  async function choose(category, selected) {
    const worked = rows.filter((r) => categoryOf(r) === category && (isOwn(r.section) || r.check?.edited || touched(entryOf(r.section, r.text)))).length;
    let saved = false;
    await act(async () => { choices = await api.saveCategory(id, category, selected); saved = true; if (selected) opened.add(category); });
    if (!saved) return;
    if (selected) { root.querySelector(`[data-group="${CSS.escape(category)}"]`)?.scrollIntoView({ block: "center" }); return; }
    const moved = worked ? ` ${count(worked, "bearbeiteter Eintrag steht", "bearbeitete Einträge stehen")} jetzt in anderen Kategorien.` : "";
    $("worklist-msg").innerHTML = `„${esc(available.find((c) => c.id === category).name)}“ entfernt.${moved} <button class="secondary" type="button" data-include="${esc(category)}">Rückgängig</button>`;
    $("worklist-msg").scrollIntoView({ block: "center" });
  }

  async function scan() {
    if (scanning) return;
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
    button.parentElement.insertAdjacentHTML("beforebegin", `<input class="input new-row" data-new="${esc(category)}" maxlength="2000" placeholder="${esc(entry)} eintragen" aria-label="${esc(entry)} eintragen">`);
    button.parentElement.previousElementSibling.focus();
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
    const group = e.target.closest("summary")?.parentElement.dataset.group;
    if (group !== undefined && stage === null) { if (opened.has(group)) opened.delete(group); else opened.add(group); }
    const button = e.target.closest("button");
    if (!button) return;
    const { dataset } = button;
    if (dataset.view) { view = dataset.view; settings.set("worklist-view", view); render(); }
    if (dataset.include) choose(dataset.include, true);
    if (dataset.exclude) choose(dataset.exclude, false);
    if (dataset.only) { stage = stage === Number(dataset.only) ? null : Number(dataset.only); render(); }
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
    const row = e.target.closest("[data-section]");
    if ("stage" in dataset) {
      save(row, { status: Number(e.target.value) });
      dataset.status = e.target.value;
      renderProgress();
    }
    if ("note" in dataset) save(row, { note: e.target.value.trim() });
    if ("filter" in dataset) filter = e.target.value;
    if ("choose" in dataset) { save(row, { category: e.target.value }); render(); }
    if ("check" in dataset) editCheck(e.target);
    if ("own" in dataset) renameOwn(e.target);
    if ("new" in dataset && e.target.value.trim()) addOwn(dataset.new, e.target.value.trim());
    if ("stage" in dataset || "filter" in dataset) applyFilter();
  });
  // Gedruckt wird auch, was zugeklappt ist
  window.addEventListener("beforeprint", () => root.querySelectorAll("[data-group]").forEach((el) => { el.open = true; }));
  window.addEventListener("afterprint", render);
  render();
}
