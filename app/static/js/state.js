// Gemeinsamer Zustand der Oberfläche

export const VERDICTS = { RFI: "eher RFI", RFP: "eher RFP", unklar: "nicht eindeutig" };

export const state = {
  admin: false,                          // Sicht: Admin kann Prompts ändern, Standard ist Nicht-Admin (panels/access.js)
  llm: { base_url: "", model: "", has_key: false, custom: false },   // Verbindung zum Sprachmodell, der Schlüssel bleibt auf dem Server
  criteria: { text: "", default: "" },   // Kriterien für RFI und RFP
  anatomy: [],                           // Teile der RFx-Anatomie: {id, name, description, prompt, question_prompt, review_prompt}
  legal: { prompt: "", default: "", organisations: [] },   // frühere Legal-Kommentare
  chatPrompt: { text: "", default: "" }, // System-Prompt für den Chat mit den Unterlagen
  reportSections: [],                    // Bestandteile des Management-Berichts: {key, kind, title, prompt}
  coverFields: [],                       // Felder auf dem Deckblatt der Opportunity Files: {id, name, question}
  catalog: [],                           // Fragenkatalog: {id, topic, question, needs_reference, reference}
  riskTemplate: { fields: [], default: [] },   // Felder des Risikokatalogs: {id, name, type, options}
  worklist: { text: "", default: "", categories: [], default_categories: [] },   // Name und Kategorien der Arbeitsliste im Opportunity File
  tenders: [],                           // ein Eintrag je Ausschreibung (siehe newTender)
  selectedId: null,                      // Ausschreibung in der Ansicht rechts
};

let seq = 0;

/** Neue Ausschreibung. docs: [{name, file}], skipped: übersprungene Dateien aus dem ZIP. Den Rest füllt analysis/. */
export const newTender = (name, docs, skipped = []) => (
  { id: `rfx-${String(++seq).padStart(4, "0")}`, name, docs, skipped, warnings: [], parts: [], passages: [], unassigned: [], chat: [] });

/** Einstufung einer Ausschreibung: RFI, RFP oder unklar. */
export const verdictOf = (t) => t.result?.verdict || "unklar";

// Wer den Zustand einer Ausschreibung ändert, ruft changed() auf. Was dann neu gezeichnet wird, legt main.js fest.
let listener = () => {};
export const onChange = (fn) => { listener = fn; };
export const changed = () => listener();
