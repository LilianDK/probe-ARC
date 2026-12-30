// Eigene Seite eines Opportunity Files: laden und alle Abschnitte verdrahten
import { $, errorHtml } from "../dom.js";
import { api } from "../api.js";
import { initTheme } from "../appearance.js";
import { initMenu } from "../menu.js";
import { initAccess } from "../panels/access.js";
import { mountChat } from "../chat.js";
import { initCatalog } from "./catalog.js";
import { initCover } from "./cover.js";
import { loadProgress } from "./progress.js";
import { initRisks } from "./risks.js";
import { headHtml, sectionsHtml } from "./sections.js";
import { openSide, showReference, showSource } from "./side.js";
import { initSpotter } from "./spotter.js";
import { initWorklist } from "./worklist/index.js";

/** Opportunity File und die Einstellungen des Admins. */
async function load(id) {
  if (!id) throw new Error("In der Adresse fehlt die Kennung des Opportunity Files.");
  const [file, fields, worklist, catalog, riskTemplate] = await Promise.all(
    [api.getOpportunity(id), api.getCoverFields(), api.getWorklist(), api.getCatalog(), api.getRiskTemplate()]);
  return { file, fields, worklist, catalog, riskTemplate };
}

/** Dieselbe Ausschreibung in der Form, die der Chat braucht (chat.js). */
const chatTenderOf = (id, t) => ({ id, name: t.title, passages: t.passages, readable: t.passages.length > 0, chat: [],
  parts: t.parts.map((p) => ({ id: p.id, name: p.name, description: p.description, passages: p.numbers.map((number) => ({ number })) })) });

function show(id, { file, fields, worklist, catalog, riskTemplate }) {
  const t = file.data;
  const chatTender = chatTenderOf(id, t);
  initAccess(initCover(id, t, fields, file.cover, chatTender));
  $("head").innerHTML = headHtml(t, file.saved_at);
  loadProgress(id, file.progress);
  $("sections").innerHTML = sectionsHtml(t, file.titles, worklist.text);
  $("view-toggle").hidden = false;
  $("side").hidden = false;
  initSpotter(t, file.cover.title?.text || t.title);
  initCatalog(id, t, catalog, file.answers, chatTender, showReference);
  initRisks(id, riskTemplate.fields, file.risks);
  initWorklist(id, t, file.titles, worklist, file);
  mountChat($("pane-chat"), { onSource: (p) => showSource(t, p.number) }).show(chatTender);
  document.querySelector(".tabs").addEventListener("click", (e) => {
    const tab = e.target.closest("[data-side]");
    if (tab) openSide(tab.dataset.side);
  });
  document.querySelector("main").addEventListener("click", (e) => {
    const ref = e.target.closest("[data-passage]");
    if (ref) showSource(t, Number(ref.dataset.passage));
  });
}

async function start() {
  initTheme();
  $("print").addEventListener("click", () => window.print());
  const id = new URLSearchParams(location.search).get("id") || "";
  initMenu({ current: id, onRemove: (removed) => { if (removed === id) location.href = "./"; } });
  let loaded;
  try {
    loaded = await load(id);
  } catch (err) {
    $("cover").innerHTML = `<h1>Opportunity File</h1><p>${errorHtml(err.message)}</p>`;
    return;
  }
  show(id, loaded);
}

start();
