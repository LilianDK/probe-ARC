// Einstieg: alle Bereiche verdrahten und Daten laden
import { api } from "./api.js";
import { onChange, state } from "./state.js";
import { initAccordion } from "./panels/accordion.js";
import { initAccess } from "./panels/access.js";
import { initConnection, renderConnectionState } from "./panels/connection.js";
import { initCriteria, renderCriteriaState } from "./panels/criteria.js";
import { initAnatomy, renderAnatomyState } from "./panels/anatomy.js";
import { initLegal, renderLegal } from "./panels/legal.js";
import { initChatPrompt, renderChatPromptState } from "./panels/chat-prompt.js";
import { initCoverFields, renderCoverState } from "./panels/cover.js";
import { initWorklistSettings, renderWorklistState } from "./panels/worklist.js";
import { initCatalog, renderCatalogState } from "./panels/catalog.js";
import { initRiskTemplate, renderRiskTemplateState } from "./panels/risk-template.js";
import { initLanguages } from "./panels/languages.js";
import { initReportPrompts } from "./panels/report-prompts.js";
import { initUpload } from "./panels/upload.js";
import { initResults, renderResults } from "./results.js";
import { initViewer } from "./viewer/index.js";
import { initRoamer, initTheme } from "./appearance.js";
import { initMenu } from "./menu.js";
import { initNotes } from "./notes.js";
import { checkHealth } from "./health.js";

[initTheme, initRoamer, initNotes, initAccess, initConnection, initCriteria, initAnatomy, initLegal, initChatPrompt, initReportPrompts, initCoverFields,
  initWorklistSettings, initCatalog, initRiskTemplate, initUpload, initResults, initViewer].forEach((init) => init());
onChange(renderResults);
initMenu({ newTab: true, onRemove: (id) => {
  state.tenders.filter((t) => t.fileId === id).forEach((t) => { t.fileId = null; });
  renderResults();
} });

// Einstellungen des Admins: Feld in state -> Aufruf
const SETTINGS = { llm: api.getLlm, criteria: api.getCriteria, anatomy: api.getAnatomy, legal: api.getLegal, chatPrompt: api.getChatPrompt, reportSections: api.getReportPrompts,
  coverFields: api.getCoverFields, worklist: api.getWorklist, catalog: api.getCatalog, riskTemplate: api.getRiskTemplate };
await Promise.all(Object.entries(SETTINGS).map(async ([field, load]) => { state[field] = await load(); }));
[renderConnectionState, renderCriteriaState, renderAnatomyState, renderLegal, renderChatPromptState, renderCoverState, renderWorklistState, renderCatalogState,
  renderRiskTemplateState].forEach((render) => render());
initLanguages();
initAccordion();   // erst nach dem Laden, damit aufgeklappte Abschnitte gefüllt werden
renderResults();
checkHealth();
