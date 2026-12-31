// Eigene Seite eines Opportunity Files: laden und alle Abschnitte verdrahten
import { $, errorHtml } from "../dom.js";
import { api, texts } from "../api.js";
import { showTranslations } from "../translations.js";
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

/** Herkunft der Übersetzungen unter den Abschnitten, kurz nach jeder Eingabe neu. */
function initTranslations(id) {
  $("sections").insertAdjacentHTML("beforeend", '<div id="file-translations" class="panel" hidden></div>');
  const load = () => showTranslations($("file-translations"), () => api.getFileTranslations(id));
  let timer;
  document.querySelector("main").addEventListener("change", () => { clearTimeout(timer); timer = setTimeout(load, 3000); });
  load();
}

/** Nach dem Umschalten die Eingaben in der anderen Sprache holen. Gespeichert ist alles, nur der Chat steht allein auf der Seite. */
function initLanguage(chatTender) {
  document.addEventListener("lang:change", () => {
    $("language-note")?.remove();
    if (texts.language === Lang.current) return;
    document.activeElement?.blur();   // speichert, was gerade eingegeben wird
    const busy = chatTender.chat.length || document.querySelector("[data-new], [data-save]");
    if (!busy) { setTimeout(() => location.reload(), 600); return; }
    $("head").insertAdjacentHTML("beforebegin", `<p id="language-note" class="hint">Die Eingaben auf dieser Seite stehen noch in der bisherigen Sprache, damit der Chat und offene Formulare erhalten bleiben.
      <button class="secondary" type="button">Seite neu laden</button></p>`);
    $("language-note").querySelector("button").addEventListener("click", () => location.reload());
  });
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
  initTranslations(id);
  initLanguage(chatTender);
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
