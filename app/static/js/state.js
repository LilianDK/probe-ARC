// Gemeinsamer Zustand der Oberfläche

export const VERDICTS = { RFI: "eher RFI", RFP: "eher RFP", unklar: "nicht eindeutig" };

export const state = {
  criteria: { text: "", default: "" },   // Kriterien für RFI und RFP
  anatomy: [],                           // Teile der RFx-Anatomie: {id, name, description, prompt, question_prompt, review_prompt}
  legal: { prompt: "", default: "", organisations: [] },   // frühere Legal-Kommentare
  reportSections: [],                    // Bestandteile des Management-Berichts: {key, kind, title, prompt}
  tenders: [],                           // ein Eintrag je Ausschreibung (siehe upload.js)
  selectedId: null,                      // Ausschreibung in der Ansicht rechts
};
