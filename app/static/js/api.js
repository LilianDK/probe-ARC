// Alle Aufrufe an das Backend an einer Stelle

async function request(path, options = {}) {
  let r;
  try { r = await fetch(path, options); } catch { throw Object.assign(new Error("Backend nicht erreichbar."), { fatal: true }); }
  const body = await r.json().catch(() => ({}));
  // fatal: Backend oder KI-Server fällt aus, weitere Aufrufe haben keinen Sinn
  if (!r.ok) throw Object.assign(new Error(detailText(body.detail) || `Fehler ${r.status}`), { fatal: r.status >= 500 });
  return body;
}

// FastAPI liefert Fehler als Text oder als Liste von Prüffehlern
function detailText(detail) {
  if (Array.isArray(detail)) return detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
  return detail;
}

const json = (method, data) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });

function form(file) {
  const fd = new FormData();
  fd.append("file", file);
  return { method: "POST", body: fd };
}

export const api = {
  health: () => request("api/health"),
  getCriteria: () => request("api/criteria"),
  saveCriteria: (text) => request("api/criteria", json("PUT", { text })),
  getAnatomy: () => request("api/anatomy"),
  saveAnatomy: (parts) => request("api/anatomy", json("PUT", parts)),
  resetAnatomy: () => request("api/anatomy", { method: "DELETE" }),
  getLLM: () => request("api/llm-settings"),
  saveLLM: (settings) => request("api/llm-settings", json("PUT", settings)),
  resetLLM: () => request("api/llm-settings", { method: "DELETE" }),
  testLLM: (settings) => request("api/llm-settings/test", json("POST", settings)),
  unzip: (file) => request("api/unzip", form(file)),
  extract: (file) => request("api/extract", form(file)),
  signals: (document, sections) => request("api/signals", json("POST", { document, sections })),
  classify: (name, signals) => request("api/classify", json("POST", { name, signals })),
  assign: (document, sections, parts) => request("api/assign", json("POST", { document, sections, parts })),
  writePart: (name, verdict, part, passages) => request("api/part", json("POST", { name, verdict, part, passages })),
  mergePart: (name, verdict, part, results) => request("api/part/merge", json("POST", { name, verdict, part, results })),
  review: (name, verdict, part, passages) => request("api/review", json("POST", { name, verdict, part, passages })),
  getLegal: () => request("api/legal"),
  saveLegalPrompt: (text) => request("api/legal/prompt", json("PUT", { text })),
  extractLegal: (file) => request("api/legal/extract", form(file)),
  legalPoints: (document, sections) => request("api/legal/points", json("POST", { document, sections })),
  addLegal: (organisation, name, points) => request("api/legal/documents", json("POST", { organisation, name, points })),
  removeLegal: (id) => request(`api/legal/documents/${encodeURIComponent(id)}`, { method: "DELETE" }),
  predict: (name, part, passages, points) => request("api/legal/predict", json("POST", { name, part, passages, points })),
  questions: (name, verdict, part, passages, known) => request("api/questions", json("POST", { name, verdict, part, passages, known })),
  mergeQuestions: (name, part, questions) => request("api/questions/merge", json("POST", { name, part, questions })),
  overview: (name, verdict, points, passages) => request("api/overview", json("POST", { name, verdict, points, passages })),
  getReportPrompts: () => request("api/report/prompts"),
  saveReportPrompts: (prompts) => request("api/report/prompts", json("PUT", prompts)),
  collectAnalysis: (name, kind, passages) => request("api/report/collect", json("POST", { name, kind, passages })),
  condense: (name, key, items, passages) => request("api/report/condense", json("POST", { name, key, items, passages })),
  saveReport: (data) => request("api/reports", json("POST", data)),
  async previewReport(data) {
    const r = await fetch("api/report", json("POST", data));
    if (!r.ok) throw new Error(`Der Bericht konnte nicht erstellt werden (${r.status}).`);
    return r.blob();
  },
  createSpotter: (entry) => request("api/spotter", json("POST", entry)),

  async exportZip(data) {
    const r = await fetch("api/export", json("POST", data));
    if (!r.ok) throw new Error(`Export fehlgeschlagen (${r.status})`);
    const name = (r.headers.get("Content-Disposition") || "").match(/filename="(.+)"/)?.[1] || "rfx-anatomie.zip";
    return { blob: await r.blob(), name };
  },
};
