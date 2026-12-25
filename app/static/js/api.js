// Alle Aufrufe an das Backend an einer Stelle

async function request(path, options = {}) {
  let r;
  try { r = await fetch(path, options); } catch { throw Object.assign(new Error("Backend nicht erreichbar."), { fatal: true }); }
  const body = await r.json().catch(() => ({}));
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
const put = (path, data) => request(path, json("PUT", data));
const remove = (path) => request(path, { method: "DELETE" });

function upload(path, file) {
  const body = new FormData();
  body.append("file", file);
  return request(path, { method: "POST", body });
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
  health: () => request("api/health"),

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

  // Unterlagen
  unzip: (file) => upload("api/unzip", file),
  extract: (file) => upload("api/extract", file),

  // Auswertung
  signals: (document, sections) => post("api/signals", { document, sections }),
  classify: (name, signals) => post("api/classify", { name, signals }),
  assign: (document, sections, parts) => post("api/assign", { document, sections, parts }),
  writePart: (name, verdict, part, passages) => post("api/part", { name, verdict, part, passages }),
  mergePart: (name, verdict, part, results) => post("api/part/merge", { name, verdict, part, results }),
  review: (name, verdict, part, passages) => post("api/review", { name, verdict, part, passages }),
  questions: (name, verdict, part, passages, known) => post("api/questions", { name, verdict, part, passages, known }),
  mergeQuestions: (name, part, questions) => post("api/questions/merge", { name, part, questions }),
  overview: (name, verdict, points, passages) => post("api/overview", { name, verdict, points, passages }),

  // Chat mit den Unterlagen
  getChatPrompt: () => request("api/chat/prompt"),
  saveChatPrompt: (text) => put("api/chat/prompt", { text }),
  chatIndex: (passages) => post("api/chat/index", { passages }),
  chatSearch: (data) => post("api/chat/search", data),
  chatAnswer: (data) => post("api/chat/answer", data),

  // Frühere Legal-Kommentare
  getLegal: () => request("api/legal"),
  saveLegalPrompt: (text) => put("api/legal/prompt", { text }),
  extractLegal: (file) => upload("api/legal/extract", file),
  legalPoints: (document, sections) => post("api/legal/points", { document, sections }),
  addLegal: (organisation, name, points) => post("api/legal/documents", { organisation, name, points }),
  removeLegal: (id) => remove(`api/legal/documents/${encodeURIComponent(id)}`),
  predict: (name, part, passages, points) => post("api/legal/predict", { name, part, passages, points }),

  // Management-Bericht
  getReportPrompts: () => request("api/report/prompts"),
  saveReportPrompts: (prompts) => put("api/report/prompts", prompts),
  collectAnalysis: (name, kind, passages) => post("api/report/collect", { name, kind, passages }),
  condense: (name, key, items, passages) => post("api/report/condense", { name, key, items, passages }),
  saveReport: (data) => post("api/reports", data),
  async previewReport(data) {
    return (await download("api/report", data, (status) => `Der Bericht konnte nicht erstellt werden (${status}).`)).blob();
  },

  // Opportunity Files
  getOpportunities: () => request("api/opportunities"),
  getOpportunity: (id) => request(opportunityUrl(id)),
  addOpportunity: (data) => post("api/opportunities", data),
  saveOpportunity: (id, data) => put(opportunityUrl(id), data),
  removeOpportunity: (id) => remove(opportunityUrl(id)),
  getCover: (id) => request(opportunityUrl(id, "/cover")),
  saveCover: (id, value) => put(opportunityUrl(id, "/cover"), value),
  saveAnswer: (id, value) => put(opportunityUrl(id, "/answers"), value),
  addRisk: (id) => post(opportunityUrl(id, "/risks")),
  saveRisk: (id, risk, field, text) => put(opportunityUrl(id, `/risks/${encodeURIComponent(risk)}`), { field, text }),
  removeRisk: (id, risk) => remove(opportunityUrl(id, `/risks/${encodeURIComponent(risk)}`)),

  // Arbeitsliste eines Opportunity Files
  saveCategory: (id, category, selected) => put(opportunityUrl(id, "/categories"), { id: category, selected }),
  saveProgress: (id, entry) => put(opportunityUrl(id, "/progress"), entry),
  findChecks: (name, categories, passages) => post("api/checks/find", { name, categories, passages }),
  describeChecks: (name, document, categories) => post("api/checks/describe", { name, document, categories }),
  saveChecks: (id, document, categories, items) => put(opportunityUrl(id, "/checks"), { document, categories, items }),
  editCheck: (id, item) => put(opportunityUrl(id, "/checks/item"), item),
  async exportWorklist(data) {
    return (await download("api/opportunities/worklist", data, (status) => `Export fehlgeschlagen (${status})`)).blob();
  },

  // Ergebnis weitergeben
  createSpotter: (entry) => post("api/spotter", entry),
  async exportZip(data) {
    const r = await download("api/export", data, (status) => `Export fehlgeschlagen (${status})`);
    const name = (r.headers.get("Content-Disposition") || "").match(/filename="(.+)"/)?.[1] || "rfx-anatomie.zip";
    return { blob: await r.blob(), name };
  },
};
