// Auswertung einer Ausschreibung: Text auslesen -> einstufen -> Absätze zuordnen -> je Teil Dokument und Fragenkatalog -> Überblick
import { api } from "./api.js";
import { state } from "./state.js";
import { renderResults } from "./results.js";
import { selectedPoints } from "./legal.js";
import { clauses } from "./report.js";
import { suggestEntry } from "./spotter.js";

let queue = Promise.resolve();
const gone = (t) => !state.tenders.includes(t);
class Cancelled extends Error {}

function progress(t, text) {
  if (gone(t)) throw new Cancelled();
  t.progress = text;
  renderResults();
}

/** Aufruf ausführen; unbrauchbare KI-Antworten als Hinweis sammeln, bei Ausfall des Servers abbrechen. */
async function attempt(t, what, call) {
  try {
    return await call();
  } catch (err) {
    if (err.fatal) throw err;
    t.warnings.push(`${what}: ${err.message}`);
    return null;
  }
}

async function run(t) {
  Object.assign(t, { result: null, overview: null, analysis: null, parts: [], passages: [], error: null, warnings: [...t.skipped], rejected: 0 });
  const packets = [];
  for (const [i, d] of t.docs.entries()) {
    progress(t, `Text auslesen ${i + 1}/${t.docs.length}`);
    d.blocks = [];
    const r = await attempt(t, d.name, () => api.extract(d.file));
    if (!r) continue;
    t.chunkChars = r.chunk_chars;
    for (const blocks of r.chunks) {
      const passages = blocks.map((b) => ({ number: t.passages.push(null), document: d.name, location: b.label, text: b.text }));
      passages.forEach((p) => { t.passages[p.number - 1] = p; });
      d.blocks.push(...passages);
      packets.push({ name: d.name, blocks });
      packets.at(-1).passages = passages;
    }
  }
  if (!packets.length) throw new Error("Aus keinem Dokument konnte Text gelesen werden.");

  // 1) Einstufung RFI / RFP
  const signals = [];
  for (const [i, p] of packets.entries()) {
    progress(t, `Textstellen suchen ${i + 1}/${packets.length}`);
    const r = await attempt(t, `${p.name}, Einstufung, Textpaket ${i + 1}`, () => api.signals(p.name, p.blocks));
    if (r) { signals.push(...r.signals); t.rejected += r.rejected; }
  }
  progress(t, "Einstufen");
  t.result = await attempt(t, "Einstufung", () => api.classify(t.name, signals));

  // 2) RFx-Anatomie
  const parts = state.anatomy.map((p) => ({ ...p }));
  t.parts = parts.map((p) => ({ id: p.id, name: p.name, passages: [], summary: [], interpretation: [], questions: null, findings: null, reviewFailed: false, predictions: null, predictFailed: false, error: null, state: "wartet" }));
  for (const [i, p] of packets.entries()) {
    progress(t, `Abschnitte zuordnen ${i + 1}/${packets.length}`);
    const r = await attempt(t, `${p.name}, Zuordnung, Textpaket ${i + 1}`, () => api.assign(p.name, p.blocks, parts));
    r?.parts.forEach((ids, k) => t.parts.forEach((x) => { if (ids.includes(x.id)) x.passages.push(p.passages[k]); }));
  }
  const used = new Set(t.parts.flatMap((x) => x.passages));
  t.unassigned = t.passages.filter((p) => !used.has(p));
  for (const [i, part] of parts.entries()) {
    progress(t, `Dokument ${i + 1}/${parts.length}: ${part.name}`);
    await write(t, t.parts[i], part);
  }
  for (const [i, part] of parts.entries()) {
    await review(t, t.parts[i], part);
    await predict(t, t.parts[i], part);
  }
  // Erst wenn alle Teile gelesen sind: Was anderswo beantwortet wird, muss nicht gefragt werden
  for (const [i, part] of parts.entries()) {
    progress(t, `Bieterfragen ${i + 1}/${parts.length}: ${part.name}`);
    await question(t, t.parts[i], part);
  }
  progress(t, "Zusammenfassen");
  await summarize(t);
  await report(t);
}

/** Gesamtzusammenfassung und Vorschlag für spotter-ARC. Der Eintrag selbst entsteht erst nach OK (spotter.js). */
async function summarize(t) {
  const first = [];
  let size = 0;
  for (const p of t.passages) {
    size += p.text.length;
    if (size > 4000) break;
    first.push(p);
  }
  const verdict = t.result?.verdict || "unklar";
  t.overview = await attempt(t, "Zusammenfassung", () => api.overview(t.name, verdict, t.parts.flatMap((p) => p.summary), first));
  if (t.overview && !t.spotter) t.entry = suggestEntry(t);
}

/** Inhaltliche und vertragliche Analyse für den Management-Bericht: sammeln, dann je Bestandteil verdichten. */
async function report(t) {
  const open = new Set(t.unassigned);
  const assigned = t.passages.filter((p) => !open.has(p));
  const passages = assigned.length ? assigned : t.passages;
  const batches = portions(t, passages);
  const analysis = {};
  for (const [kind, title] of [["content", "Inhaltliche Analyse"], ["contract", "Vertragliche Analyse"]]) {
    const sections = state.reportSections.filter((s) => s.kind === kind);
    const collected = Object.fromEntries(sections.map((s) => [s.key, []]));
    let answered = 0;
    for (const [i, b] of batches.entries()) {
      progress(t, `${title} ${i + 1}/${batches.length}`);
      const r = await attempt(t, `${title}, Portion ${i + 1}`, () => api.collectAnalysis(t.name, kind, b));
      if (!r) continue;
      answered += 1;
      sections.forEach((s) => collected[s.key].push(...(r[s.key] || [])));
    }
    if (!answered) continue;
    // Was Fragenkatalog und Vertragsprüfung schon gefunden haben, fließt ein
    collected.offene_punkte?.push(...t.parts.flatMap((p) => (p.questions || []).map((q) => ({ label: q.topic, text: q.issue || q.question, sources: q.sources }))));
    collected.ungewoehnlich?.push(...clauses(t).map((c) => ({ label: c.clause || c.topic, text: `${c.issue} (Risiko ${c.risk})`, sources: c.sources })));
    analysis[kind] = {};
    for (const s of sections) {
      const items = collected[s.key];
      progress(t, `${title}: ${s.title}`);
      analysis[kind][s.key] = items.length
        ? (await attempt(t, `Bericht, ${s.title} (zeigt nur die ersten Angaben)`, () => api.condense(t.name, s.key, items, passages))) || items.slice(0, 5)
        : [];
    }
  }
  t.analysis = analysis;
}

/** Nur den Bericht mit den gespeicherten Prompts neu erstellen. */
export const rebuildReport = (t) => enqueue(t, () => report(t));

/** Absätze in Portionen teilen, die in das Kontextfenster passen. */
function portions(t, passages) {
  const batches = [];
  let size = Infinity;
  for (const p of passages) {
    if (size + p.text.length > (t.chunkChars || 12000)) { batches.push([]); size = 0; }
    batches.at(-1).push(p);
    size += p.text.length;
  }
  return batches;
}

/** Zusammenfassung und Deutung eines Teils erstellen, lange Teile in Portionen. */
async function write(t, out, part) {
  Object.assign(out, { name: part.name, summary: [], interpretation: [], questions: null, findings: null, reviewFailed: false, predictions: null, predictFailed: false, error: null, state: "läuft" });
  renderResults();
  try {
    if (out.passages.length) {
      const verdict = t.result?.verdict || "unklar";
      const results = [];
      for (const b of portions(t, out.passages)) {
        if (gone(t)) throw new Cancelled();
        results.push(await api.writePart(t.name, verdict, part, b));
      }
      let final = { summary: results.flatMap((r) => r.summary), interpretation: results.flatMap((r) => r.interpretation) };
      if (results.length > 1) {
        // Scheitert das Zusammenführen, bleiben die Teilergebnisse stehen
        final = (await attempt(t, `${part.name}, Zusammenführen`, () => api.mergePart(t.name, verdict, part, results))) || final;
      }
      Object.assign(out, final);
    }
  } catch (err) {
    out.error = err.message;
    if (err.fatal || err instanceof Cancelled) throw err;
  } finally {
    out.state = "fertig";
  }
}

const RISK = { hoch: 0, mittel: 1, niedrig: 2 };

/** Ziffern kritisch prüfen, wenn der Teil einen Prüf-Prompt hat. findings bleibt sonst null. */
async function review(t, out, part) {
  if (!part.review_prompt || !out.passages.length) return;
  const found = [];
  let answered = 0;
  const batches = portions(t, out.passages);
  for (const [i, b] of batches.entries()) {
    progress(t, `Kritische Prüfung ${part.name} ${i + 1}/${batches.length}`);
    const r = await attempt(t, `${part.name}, kritische Prüfung${batches.length > 1 ? `, Portion ${i + 1}` : ""}`,
      () => api.review(t.name, t.result?.verdict || "unklar", part, b));
    if (!r) continue;
    answered += 1;
    found.push(...r.findings);
    if (r.rejected) t.warnings.push(`${part.name}, kritische Prüfung: ${r.rejected} Befunde ohne nachweisbares Zitat verworfen.`);
  }
  out.reviewFailed = answered < batches.length;
  if (answered) out.findings = found.sort((a, b) => RISK[a.risk] - RISK[b.risk]);
}

const MAX_POINT_CHARS = 6000;

/** Abgleich mit früheren Legal-Kommentaren für Teile mit Prüf-Prompt. predictions bleibt ohne Kommentare null. */
async function predict(t, out, part) {
  const points = selectedPoints();
  if (!part.review_prompt || !out.passages.length || !points.length) return;
  const groups = [];
  let size = Infinity;
  for (const p of points) {
    const length = p.topic.length + p.objection.length + p.position.length;
    if (size + length > MAX_POINT_CHARS) { groups.push([]); size = 0; }
    groups.at(-1).push(p);
    size += length;
  }
  const jobs = portions(t, out.passages).flatMap((b) => groups.map((g) => [b, g]));
  const byQuote = new Map();
  let answered = 0;
  for (const [i, [b, g]] of jobs.entries()) {
    progress(t, `Abgleich mit Legal-Kommentaren ${i + 1}/${jobs.length}`);
    const r = await attempt(t, `${part.name}, Abgleich mit Legal-Kommentaren${jobs.length > 1 ? `, Portion ${i + 1}` : ""}`,
      () => api.predict(t.name, part, b, g));
    if (!r) continue;
    answered += 1;
    if (r.rejected) t.warnings.push(`${part.name}, Abgleich: ${r.rejected} Vorhersagen ohne nachweisbares Zitat oder früheren Einwand verworfen.`);
    for (const x of r.predictions) {   // dieselbe Stelle aus mehreren Portionen nur einmal zeigen
      const key = `${x.sources[0]}|${x.quote}`;
      const known = byQuote.get(key);
      if (!known) { byQuote.set(key, x); continue; }
      known.precedents.push(...x.precedents);
      known.measures.push(...x.measures);
      if (RISK[x.risk] < RISK[known.risk]) known.risk = x.risk;
    }
  }
  out.predictFailed = answered < jobs.length;
  if (answered) out.predictions = [...byQuote.values()].sort((a, b) => RISK[a.risk] - RISK[b.risk]);
}

/** Fragenkatalog eines Teils erstellen. Bleibt null, wenn er nicht erstellt werden konnte. */
async function question(t, out, part) {
  if (!out.passages.length || out.error) return;
  const known = t.parts.flatMap((p) => p.summary.map((x) => x.text));
  const found = [];
  let answered = 0;
  const batches = portions(t, out.passages);
  for (const [i, b] of batches.entries()) {
    if (gone(t)) throw new Cancelled();
    const r = await attempt(t, `${part.name}, Fragenkatalog${batches.length > 1 ? `, Portion ${i + 1}` : ""}`,
      () => api.questions(t.name, t.result?.verdict || "unklar", part, b, known));
    if (r) { answered += 1; found.push(...r); }
  }
  if (!answered) return;
  out.questions = batches.length > 1 && found.length > 1
    ? (await attempt(t, `${part.name}, Fragen zusammenfassen`, () => api.mergeQuestions(t.name, part, found))) || found
    : found;
  renderResults();
}

function enqueue(t, job) {
  t.running = true;
  t.error = null;
  t.progress = "wartet";
  renderResults();
  queue = queue.then(async () => {
    if (gone(t)) return;
    try {
      await job();
    } catch (err) {
      if (err instanceof Cancelled) return;
      t.error = err.message;
    }
    t.running = false;
    renderResults();
  });
  return queue;
}

/** Ausschreibungen nacheinander auswerten, damit das lokale LLM nicht überlastet wird. */
export const analyze = (t) => enqueue(t, () => run(t));

/** Nur einen Teil mit dem aktuell gespeicherten Prompt neu erstellen. */
export function rewritePart(t, id) {
  const part = state.anatomy.find((p) => p.id === id);
  const out = t.parts.find((p) => p.id === id);
  if (!part || !out) return;
  enqueue(t, async () => {
    progress(t, `Dokument: ${part.name}`);
    await write(t, out, { ...part });
    await review(t, out, { ...part });
    await predict(t, out, { ...part });
    progress(t, `Bieterfragen: ${part.name}`);
    await question(t, out, { ...part });
  });
}
