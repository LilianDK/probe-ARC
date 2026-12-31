// Alle Aufrufe an das Backend an einer Stelle
import { withRestart } from "./restart.js";

/** Sprache, in der die Seite eingetragene Texte geladen hat. In ihr gehen Änderungen zurück, auch wenn inzwischen umgeschaltet wurde. */
export const texts = { language: Lang.current };

/** repeat: Der Aufruf darf nach einem Neustart der App wiederholt werden, weil er nichts neu anlegt und nichts Neueres überschreibt. */
async function request(path, options = {}, repeat = !options.method) {
  const { r, body } = await withRestart(async () => {
    let r;
    try { r = await fetch(path, { ...options, headers: { ...options.headers, "X-Language": texts.language } }); } catch { throw Object.assign(new Error("Backend nicht erreichbar."), { fatal: true }); }
    return { r, body: await r.json().catch(() => ({})) };
  }, repeat);
  // fatal: Backend oder KI-Server fällt aus, weitere Aufrufe haben keinen Sinn
  if (!r.ok) throw Object.assign(new Error(detailText(body.detail) || statusText(r.status)), { fatal: r.status >= 500 });
  return body;
}

// FastAPI liefert Fehler als Text oder als Liste von Prüffehlern
function detailText(detail) {
  if (Array.isArray(detail)) return detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
  return detail;
}

// Antwort ohne Fehlertext der App: Sie kommt vom Gateway davor
const statusText = (status) => (status === 504
  ? "Fehler 504: Die KI hat länger gebraucht, als das Gateway vor probe-ARC wartet. Abhilfe: ein schnelleres Modell unter „KI-Verbindung“ oder ein höheres Zeitlimit am Gateway."
  : `Fehler ${status}`);

const json = (method, data) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
const post = (path, data) => request(path, json("POST", data));
const put = (path, data, repeat) => request(path, json("PUT", data), repeat);
/** Etwas berechnen lassen, ohne dass der Server etwas speichert. */
const compute = (path, data) => request(path, json("POST", data), true);
const remove = (path) => request(path, { method: "DELETE" });

function upload(path, file) {
  const body = new FormData();
  body.append("file", file);
  return request(path, { method: "POST", body }, true);   // liest die Datei nur aus
}

/** Antwort als Datei statt als JSON. */
async function download(path, data, errorText) {
  const r = await fetch(path, json("POST", data));
  if (!r.ok) throw new Error(errorText(r.status));
  return r;
}

/** Adresse eines Opportunity Files oder von etwas darin. */
const opportunityUrl = (id, path = "") => `api/opportunities/${encodeURIComponent(id)}${path}`;

export const api = {
  // Status
  health: () => request("api/health", {}, false),
  /** Wartet, falls die App gerade neu startet. Vor Aufrufen, die nicht wiederholt werden dürfen. */
  ready: () => request("healthz"),

  // Einstellungen
  getLlm: () => request("api/llm"),
  saveLlm: (data) => put("api/llm", data),
  resetLlm: () => remove("api/llm"),
  getCriteria: () => request("api/criteria"),
  saveCriteria: (text) => put("api/criteria", { text }),
  getAnatomy: () => request("api/anatomy"),
  saveAnatomy: (parts) => put("api/anatomy", parts),
  resetAnatomy: () => remove("api/anatomy"),
  getCoverFields: () => request("api/cover"),
  saveCoverFields: (fields) => put("api/cover", fields),
  getWorklist: () => request("api/worklist"),
  saveWorklist: (text, categories) => put("api/worklist", { text, categories }),

  // Fragenkatalog
  getCatalog: () => request("api/catalog"),
  saveCatalog: (questions) => put("api/catalog", questions),
  getReference: (id) => request(`api/catalog/${encodeURIComponent(id)}/reference`),
  readCatalog: (file) => upload("api/catalog/read", file),

  // Template des Risikokatalogs
  getRiskTemplate: () => request("api/risk-template"),
  saveRiskTemplate: (fields) => put("api/risk-template", fields),

  // Herkunft der Übersetzungen
  getSettingTranslations: (name) => request(`api/translations/${name}`),
  getFileTranslations: (id) => request(opportunityUrl(id, "/translations")),

  // Unterlagen
  unzip: (file) => upload("api/unzip", file),
  extract: (file) => upload("api/extract", file),

  // Auswertung
  signals: (document, sections) => compute("api/signals", { document, sections }),
  classify: (name, signals) => compute("api/classify", { name, signals }),
  assign: (document, sections, parts) => compute("api/assign", { document, sections, parts }),
  writePart: (name, verdict, part, passages) => compute("api/part", { name, verdict, part, passages }),
  mergePart: (name, verdict, part, results) => compute("api/part/merge", { name, verdict, part, results }),
  review: (name, verdict, part, passages) => compute("api/review", { name, verdict, part, passages }),
  questions: (name, verdict, part, passages, known) => compute("api/questions", { name, verdict, part, passages, known }),
  mergeQuestions: (name, part, questions) => compute("api/questions/merge", { name, part, questions }),
  overview: (name, verdict, points, passages) => compute("api/overview", { name, verdict, points, passages }),

  // Chat mit den Unterlagen
  getChatPrompt: () => request("api/chat/prompt"),
  saveChatPrompt: (text) => put("api/chat/prompt", { text }),
  chatIndex: (passages) => compute("api/chat/index", { passages }),
  chatSearch: (data) => compute("api/chat/search", data),
  chatAnswer: (data) => compute("api/chat/answer", data),

  // Frühere Legal-Kommentare
  getLegal: () => request("api/legal"),
  saveLegalPrompt: (text) => put("api/legal/prompt", { text }),
  extractLegal: (file) => upload("api/legal/extract", file),
  legalPoints: (document, sections) => compute("api/legal/points", { document, sections }),
  addLegal: (organisation, name, points) => post("api/legal/documents", { organisation, name, points }),
  removeLegal: (id) => remove(`api/legal/documents/${encodeURIComponent(id)}`),
  predict: (name, part, passages, points) => compute("api/legal/predict", { name, part, passages, points }),

  // Management-Bericht
  getReportPrompts: () => request("api/report/prompts"),
  saveReportPrompts: (prompts) => put("api/report/prompts", prompts),
  collectAnalysis: (name, kind, passages) => compute("api/report/collect", { name, kind, passages }),
  condense: (name, key, items, passages) => compute("api/report/condense", { name, key, items, passages }),
  saveReport: (data) => post("api/reports", data),
  async previewReport(data) {
    return (await download("api/report", data, (status) => `Der Bericht konnte nicht erstellt werden (${status}).`)).blob();
  },

  // Opportunity Files
  getOpportunities: () => request("api/opportunities"),
  getOpportunity: (id) => request(opportunityUrl(id)),
  addOpportunity: (data) => post("api/opportunities", data),
  saveOpportunity: (id, data) => put(opportunityUrl(id), data, true),
  removeOpportunity: (id) => remove(opportunityUrl(id)),
  getCover: (id) => request(opportunityUrl(id, "/cover")),
  saveCover: (id, value) => put(opportunityUrl(id, "/cover"), value, !value.edited),
  saveAnswer: (id, value) => put(opportunityUrl(id, "/answers"), value, !value.edited),
  addRisk: (id) => post(opportunityUrl(id, "/risks")),
  saveRisk: (id, risk, field, text) => put(opportunityUrl(id, `/risks/${encodeURIComponent(risk)}`), { field, text }),
  removeRisk: (id, risk) => remove(opportunityUrl(id, `/risks/${encodeURIComponent(risk)}`)),

  // Arbeitsliste eines Opportunity Files
  saveCategory: (id, category, selected) => put(opportunityUrl(id, "/categories"), { id: category, selected }),
  saveProgress: (id, entry) => put(opportunityUrl(id, "/progress"), entry),
  findChecks: (name, categories, passages) => compute("api/checks/find", { name, categories, passages }),
  describeChecks: (name, document, categories) => compute("api/checks/describe", { name, document, categories }),
  saveChecks: (id, document, categories, items) => put(opportunityUrl(id, "/checks"), { document, categories, items }, true),
  editCheck: (id, item) => put(opportunityUrl(id, "/checks/item"), item),
  async exportWorklist(data) {
    return (await download("api/opportunities/worklist", data, (status) => `Export fehlgeschlagen (${status})`)).blob();
  },

  // Ergebnis weitergeben
  async exportZip(data) {
    const r = await download("api/export", data, (status) => `Export fehlgeschlagen (${status})`);
    const name = (r.headers.get("Content-Disposition") || "").match(/filename="(.+)"/)?.[1] || "rfx-anatomie.zip";
    return { blob: await r.blob(), name };
  },
};
