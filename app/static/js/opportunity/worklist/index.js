// Arbeitsliste nach Kategorien oder als Tabelle, mit Export nach Excel. Je Kategorie: betroffene Dokumente und Stellen (Prüfliste),
// Anforderungen, Nachweise, Bieterfragen und Vertragsrisiken aus der Auswertung und eigene Einträge.
// Hier stehen Zeichnen, Klicks und Speichern, die Zuordnung in model.js, die Einträge in rows.js und das Aussehen in html.js
import { $, count, errorHtml, esc, isSure, saveBlob, settings } from "../../dom.js";
import { api } from "../../api.js";
import { fillChecks } from "../../checks.js";
import { passage, place } from "../../html.js";
import { addEntry, entryOf, ownSection, removeEntry, renameEntry, save } from "../progress.js";
import { addHtml, groupsHtml, missingHtml, moreHtml, newRowHtml, progressHtml, scanHtml, stagesHtml, tableHtml, toolsHtml } from "./html.js";
import { Worklist } from "./model.js";
import { checkKey } from "./rows.js";

/** file: Antwort von api.getOpportunity. */
export function initWorklist(id, t, titles, { text: name, categories: available, statuses, chunk_chars: limit }, file) {
  const root = $("worklist");
  const list = new Worklist(t, titles, available, statuses, file);
  const ui = {
    view: settings.get("worklist-view") === "table" ? "table" : "groups",
    stage: null,         // nur Einträge mit diesem Status zeigen, null = alle
    filter: "*",         // Kategorie in der Tabelle, * = alle
    opened: new Set(),   // aufgeklappte Kategorien
    scanning: "",        // Fortschritt, solange die KI die Unterlagen durchsucht
  };
  const message = (html) => { $("worklist-msg").innerHTML = html; };
  const groupElement = (category) => root.querySelector(`[data-group="${CSS.escape(category)}"]`);

  // ---------- Zeichnen ----------
  const typing = () => root.contains(document.activeElement) && document.activeElement.matches("input.input, textarea");

  function render() {
    if (typing()) document.activeElement.blur();   // löst change aus, sonst ginge die laufende Eingabe verloren
    list.refresh();
    if (!list.groups().some((g) => g.id === ui.filter)) ui.filter = "*";
    root.innerHTML = toolsHtml(list, ui) + missingHtml(t) + (ui.view === "table" ? tableHtml(list) + addHtml(list) : groupsHtml(list, ui)) + moreHtml(list) + scanHtml(list, ui);
    applyFilter();
    renderProgress();
  }

  /** Ausblenden statt neu zeichnen, damit laufende Eingaben erhalten bleiben. */
  function applyFilter() {
    const { view, stage, filter } = ui;
    root.querySelectorAll("[data-section]").forEach((el) => {
      el.hidden = (stage !== null && Number(el.querySelector("[data-stage]").value) !== stage) || (view === "table" && filter !== "*" && el.dataset.category !== filter);
    });
    root.querySelectorAll("[data-group]").forEach((el) => { el.hidden = stage !== null && !el.querySelector("[data-section]:not([hidden])"); });
  }

  function renderProgress() {
    document.querySelector("[data-total]").innerHTML = progressHtml(list.rows, statuses);
    $("stages").innerHTML = stagesHtml(list, ui);
    for (const g of list.groups()) {
      const el = groupElement(g.id)?.querySelector(".progress");
      if (el) el.innerHTML = progressHtml(g.rows, statuses);
    }
  }

  // ---------- Kategorien ----------
  /** Aktion mit Speichern: danach neu zeichnen, ein Fehler steht über der Liste. Liefert, ob es geklappt hat. */
  async function act(action) {
    let error = "";
    try { await action(); } catch (err) { error = errorHtml(`Nicht gespeichert: ${err.message}`); }
    render();
    message(error);
    return !error;
  }

  async function include(category) {
    const saved = await act(async () => { list.choices = await api.saveCategory(id, category, true); ui.opened.add(category); });
    if (saved) groupElement(category)?.scrollIntoView({ block: "center" });
  }

  async function exclude(category) {
    const worked = list.worked(category);
    if (!await act(async () => { list.choices = await api.saveCategory(id, category, false); })) return;
    const moved = worked ? ` ${count(worked, "bearbeiteter Eintrag steht", "bearbeitete Einträge stehen")} jetzt in anderen Kategorien.` : "";
    message(`„${esc(available.find((c) => c.id === category).name)}“ entfernt.${moved} <button class="secondary" type="button" data-include="${esc(category)}">Rückgängig</button>`);
    $("worklist-msg").scrollIntoView({ block: "center" });
  }

  // ---------- Prüfliste ----------
  async function scan() {
    if (ui.scanning) return;
    const open = list.unchecked();
    let failed;
    ui.scanning = "Unterlagen durchsuchen";
    render();
    try {
      failed = await fillChecks(id, { name: t.title, passages: t.passages }, open.length ? open : list.searchable(), { limit,
        onStep: (text) => { ui.scanning = text; $("scan-msg").textContent = `${text} …`; },
        onChecks: (next) => { list.checks = next; if (!typing()) render(); } });
    } catch (err) {
      failed = [err.message];
    }
    ui.scanning = "";
    render();
    message(failed.map(errorHtml).join("<br>"));
  }

  async function editCheck(input) {
    const row = input.closest("[data-section]");
    const item = list.checks.items.find((x) => checkKey(x) === row.dataset.text);
    let error = "";
    item.text = input.value.trim();
    try { await api.editCheck(id, item); } catch (err) { error = errorHtml(`Nicht gespeichert: ${err.message}`); }
    row.querySelector(".task-msg").innerHTML = error;
  }

  // ---------- Eigene Einträge ----------
  /** Leere Zeile zum Ausfüllen. Gespeichert wird sie, sobald etwas darin steht. */
  function newRow(button) {
    const foot = button.parentElement;
    foot.insertAdjacentHTML("beforebegin", newRowHtml(button.dataset.add, list.entryName(button.dataset.add)));
    foot.previousElementSibling.focus();
  }

  const addOwn = (category, text) => act(() => addEntry(ownSection(category), text, category));

  function renameOwn(input) {
    const { section, text } = input.closest("[data-section]").dataset;
    const next = input.value.trim();
    if (!next) input.value = text;
    else if (next !== text) act(() => renameEntry(section, text, next));
  }

  function removeOwn(button) {
    if (!isSure(button, "Löschen?")) return;
    const { section, text } = button.closest("[data-section]").dataset;
    act(() => removeEntry(section, text));
  }

  // ---------- Export ----------
  function exportRow(g, r) {
    const { status, note } = entryOf(r.section, r.text);
    return { category: g.name, kind: r.kind, text: r.exportText || r.text, status, note, source: r.sources.map((n) => place(passage(t, n))).join("; ") };
  }

  /** Immer die ganze Liste, unabhängig vom Filter. */
  async function exportExcel() {
    try {
      const rows = list.groups().flatMap((g) => g.rows.map((r) => exportRow(g, r)));
      saveBlob(await api.exportWorklist({ name, title: document.querySelector(".cover-title").value, rows }), `${name.replace(/[\\/:*?"<>|]+/g, "_")}.xlsx`);
      message("");
    } catch (err) {
      message(errorHtml(err.message));
    }
  }

  // ---------- Bedienung ----------
  // data-Attribut eines Knopfs -> Aktion
  const CLICKS = {
    view: (b) => { ui.view = b.dataset.view; settings.set("worklist-view", ui.view); render(); },
    include: (b) => include(b.dataset.include),
    exclude: (b) => exclude(b.dataset.exclude),
    only: (b) => { const stage = Number(b.dataset.only); ui.stage = ui.stage === stage ? null : stage; render(); },
    add: newRow,
    scan,
    delete: removeOwn,
    excel: exportExcel,
  };
  // data-Attribut eines Eingabefelds -> Aktion mit Feld und Zeile
  const CHANGES = {
    stage: (input, row) => { save(row, { status: Number(input.value) }); input.dataset.status = input.value; renderProgress(); applyFilter(); },
    note: (input, row) => save(row, { note: input.value.trim() }),
    filter: (input) => { ui.filter = input.value; applyFilter(); },
    choose: (input, row) => { save(row, { category: input.value }); render(); },
    check: editCheck,
    own: renameOwn,
    new: (input) => { if (input.value.trim()) addOwn(input.dataset.new, input.value.trim()); },
  };
  const actionOf = (actions, el) => actions[Object.keys(actions).find((key) => key in el.dataset)];

  root.addEventListener("click", (e) => {
    const group = e.target.closest("summary")?.parentElement.dataset.group;
    if (group !== undefined && ui.stage === null) ui.opened[ui.opened.has(group) ? "delete" : "add"](group);
    const button = e.target.closest("button");
    if (button) actionOf(CLICKS, button)?.(button);
  });
  root.addEventListener("change", (e) => actionOf(CHANGES, e.target)?.(e.target, e.target.closest("[data-section]")));
  root.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches("[data-new], [data-own]")) e.target.blur(); });
  root.addEventListener("submit", (e) => {
    e.preventDefault();
    const [select, input] = e.target.elements;
    const text = input.value.trim();
    input.value = "";
    if (text) addOwn(select.value, text);
  });
  // Gedruckt wird auch, was zugeklappt ist
  window.addEventListener("beforeprint", () => root.querySelectorAll("[data-group]").forEach((el) => { el.open = true; }));
  window.addEventListener("afterprint", render);
  render();
}
