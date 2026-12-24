// Eigene Seite eines Opportunity Files: laden, anzeigen, Quellen öffnen und Bearbeitungsstände speichern
import { $, errorHtml, esc } from "../dom.js";
import { api } from "../api.js";
import { initTheme } from "../appearance.js";
import { initMenu } from "../menu.js";
import { mountChat } from "../chat.js";
import { hint, label, place } from "../viewer/html.js";
import { initCatalog } from "./catalog.js";
import { initCover } from "./cover.js";
import { headHtml, sectionsHtml } from "./sections.js";
import { initRisks } from "./risks.js";
import { loadProgress } from "./progress.js";
import { initWorklist } from "./worklist.js";

const CONTEXT = 2;   // so viele Absätze vor und nach der Textstelle

/** Rechts zwischen Chat und Textstelle wechseln. */
function openSide(name) {
  document.querySelectorAll("[data-side]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.side === name)));
  ["chat", "source"].forEach((x) => { $(`pane-${x}`).hidden = x !== name; });
}

/** Stelle des Referenzdokuments, das nur zu einer Frage des Fragenkatalogs gehört. */
function showReference({ location, text }) {
  openSide("source");
  $("pane-source").innerHTML = `${label(`Referenzdokument, ${esc(location)}`)}<p class="source-text hit">${esc(text)}</p>${hint("Diese Stelle stammt nicht aus der Ausschreibung.")}`;
  revealSide();
}

/** Auf schmalen Bildschirmen steht die Ansicht unter dem Inhalt. */
function revealSide() {
  if (getComputedStyle($("side")).position === "static") $("side").scrollIntoView({ block: "start" });
}

function showSource(t, number) {
  const found = t.passages[number - 1];
  if (!found) return;
  const near = t.passages.slice(Math.max(0, number - 1 - CONTEXT), number + CONTEXT).filter((p) => p.document === found.document);
  openSide("source");
  $("pane-source").innerHTML = label(`[${number}] ${esc(place(found))}`) + near.map((p) => `<p class="source-text${p === found ? " hit" : ""}">${esc(p.text)}</p>`).join("");
  const hit = $("pane-source").querySelector(".hit");
  $("pane-source").scrollTop = hit.offsetTop - $("pane-source").offsetTop - 20;
  revealSide();
}

async function start() {
  initTheme();
  $("print").addEventListener("click", () => window.print());
  const id = new URLSearchParams(location.search).get("id") || "";
  initMenu({ current: id, onRemove: (removed) => { if (removed === id) location.href = "./"; } });
  let file;
  let fields;
  let worklist;
  let catalog;
  let riskTemplate;
  try {
    if (!id) throw new Error("In der Adresse fehlt die Kennung des Opportunity Files.");
    [file, fields, worklist, catalog, riskTemplate] = await Promise.all([api.getOpportunity(id), api.getCoverFields(), api.getWorklist(), api.getCatalog(), api.getRiskTemplate()]);
  } catch (err) {
    $("cover").innerHTML = `<h1>Opportunity File</h1><p>${errorHtml(err.message)}</p>`;
    return;
  }
  const t = file.data;
  // Dieselbe Ausschreibung in der Form, die der Chat braucht
  const chatTender = { id, name: t.title, passages: t.passages, readable: t.passages.length > 0, chat: [],
    parts: t.parts.map((p) => ({ id: p.id, name: p.name, description: p.description, passages: p.numbers.map((number) => ({ number })) })) };
  initCover(id, t, fields, file.cover, chatTender);
  $("head").innerHTML = headHtml(t, file.saved_at);
  loadProgress(id, file.progress);
  $("sections").innerHTML = sectionsHtml(t, file.titles, worklist.text);
  $("side").hidden = false;
  initCatalog(id, t, catalog, file.answers, chatTender, showReference);
  initRisks(id, riskTemplate.fields, file.risks);
  initWorklist(id, t, file.titles, worklist, file);
  document.querySelector(".tabs").addEventListener("click", (e) => {
    const tab = e.target.closest("[data-side]");
    if (tab) openSide(tab.dataset.side);
  });
  mountChat($("pane-chat"), { onSource: (p) => showSource(t, p.number) }).show(chatTender);
  document.querySelector("main").addEventListener("click", (e) => {
    const ref = e.target.closest("[data-passage]");
    if (ref) showSource(t, Number(ref.dataset.passage));
  });
}

start();
