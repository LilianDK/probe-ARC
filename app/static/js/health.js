// Statusmeldung oben: Extractor, KI-Server und Modell
import { $, esc } from "./dom.js";
import { api } from "./api.js";

const code = (s) => `<code>${esc(s)}</code>`;

/** Was dem Chat fehlt. Die Auswertung läuft auch ohne diese Modelle. */
function chatNotes({ embedding, embed_model, reranker, rerank_model, steering_problems }) {
  const notes = [];
  if (embedding === "model_missing") {
    notes.push(`Chat ohne Embeddings: Das Modell ${code(embed_model)} fehlt auf dem Server. Bitte einmal ${code(`ollama pull ${embed_model}`)} ausführen oder ${code("EMBED_MODEL")} ändern.`);
  } else if (embedding !== "ok" && embedding !== "off") notes.push(`Chat ohne Embeddings: Server ${esc(embedding)}.`);
  if (reranker === "model_missing") notes.push(`Chat ohne Reranker: Der Server unter ${code("RERANK_BASE_URL")} kennt ${code(rerank_model)} nicht.`);
  else if (reranker !== "ok" && reranker !== "off") notes.push(`Chat noch ohne Reranker: Server ${esc(reranker)}. Beim ersten Start lädt er sein Modell, das kann einige Minuten dauern.`);
  if (steering_problems.length) notes.push(`Steering-Datei: ${esc(steering_problems.join("; "))}.`);
  return notes;
}

/** Modelle des Chats, die bereit sind. */
const chatModels = ({ embedding, embed_model, reranker, rerank_model }) =>
  (embedding === "ok" ? ` · Embeddings ${code(embed_model)}` : "") + (reranker === "ok" ? ` · Reranker ${code(rerank_model)}` : "");

function message(h) {
  if (h.llm === "model_missing") {
    const available = (h.llm_models || []).map(code).join(", ") || "keine";
    return { warn: true, html: `Das Modell ${code(h.llm_model)} fehlt im LLM-Server. Bitte in der Admin-Sicht unter „KI-Verbindung“ ein vorhandenes Modell eintragen`
      + ` oder, bei Ollama, einmal ${code(`ollama pull ${h.llm_model}`)} ausführen. Verfügbar: ${available}.` };
  }
  if (h.extractor === "ok" && h.llm === "ok") {
    const notes = chatNotes(h.chat);
    return { warn: notes.length > 0, html: `Bereit: Extractor ok · LLM ${code(h.llm_model)} erreichbar${chatModels(h.chat)}${h.tracing ? " · Tracing: Langfuse" : ""}.`
      + notes.map((n) => `<br>${n}`).join("") };
  }
  return { warn: true, html: `Eingeschränkt: Extractor ${esc(h.extractor)} · LLM ${code(h.llm_model)} ${esc(h.llm)}.`
    + (h.llm === "ok" ? "" : " Bitte in der Admin-Sicht unter „KI-Verbindung“ Adresse und API-Key prüfen.") };
}

/** Liefert den Status, null ohne Antwort. */
export async function checkHealth() {
  const box = $("health");
  try {
    const h = await api.health();
    if (h.version) $("version").textContent = "v" + h.version;
    const { warn, html } = message(h);
    box.className = "notice" + (warn ? " warn" : "");
    box.innerHTML = html;
    return h;
  } catch {
    box.className = "notice warn";
    box.textContent = "Backend nicht erreichbar.";
    return null;
  }
}
