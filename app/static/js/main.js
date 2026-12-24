// Einstieg: alle Bereiche verdrahten und Daten laden
import { api } from "./api.js";
import { onChange, state } from "./state.js";
import { initAccordion } from "./panels/accordion.js";
import { initAccess } from "./panels/access.js";
import { initCriteria, renderCriteriaState } from "./panels/criteria.js";
import { initAnatomy, renderAnatomyState } from "./panels/anatomy.js";
import { initLegal, renderLegal } from "./panels/legal.js";
import { initChatPrompt, renderChatPromptState } from "./panels/chat-prompt.js";
import { initCoverFields, renderCoverState } from "./panels/cover.js";
import { initCatalog, renderCatalogState } from "./panels/catalog.js";
import { initRiskTemplate, renderRiskTemplateState } from "./panels/risk-template.js";
import { initReportPrompts } from "./panels/report-prompts.js";
import { initUpload } from "./panels/upload.js";
import { initResults, renderResults } from "./results.js";
import { initViewer } from "./viewer/index.js";
import { initRoamer, initTheme } from "./appearance.js";
import { initMenu } from "./menu.js";
import { initNotes } from "./notes.js";
import { checkHealth } from "./health.js";

initTheme();
initRoamer();
initNotes();
initAccess();
initCriteria();
initAnatomy();
initLegal();
initChatPrompt();
initReportPrompts();
initCoverFields();
initCatalog();
initRiskTemplate();
initUpload();
initResults();
initViewer();
onChange(renderResults);
initMenu({ newTab: true, onRemove: (id) => {
  state.tenders.filter((t) => t.fileId === id).forEach((t) => { t.fileId = null; });
  renderResults();
} });

[state.criteria, state.anatomy, state.legal, state.chatPrompt, state.reportSections, state.coverFields, state.worklist, state.catalog, state.riskTemplate] = await Promise.all([
  api.getCriteria(), api.getAnatomy(), api.getLegal(), api.getChatPrompt(), api.getReportPrompts(), api.getCoverFields(), api.getWorklist(), api.getCatalog(), api.getRiskTemplate(),
]);
renderCriteriaState();
renderAnatomyState();
renderLegal();
renderChatPromptState();
renderCoverState();
renderCatalogState();
renderRiskTemplateState();
initAccordion();   // erst nach dem Laden, damit aufgeklappte Abschnitte gefüllt werden
renderResults();
checkHealth();
