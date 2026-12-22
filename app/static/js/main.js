// Einstieg: alle Bereiche verdrahten und Daten laden
import { api } from "./api.js";
import { onChange, state } from "./state.js";
import { initAccordion } from "./panels/accordion.js";
import { initAccess, renderAccess } from "./panels/access.js";
import { initCriteria, renderCriteriaState } from "./panels/criteria.js";
import { initAnatomy, renderAnatomyState } from "./panels/anatomy.js";
import { initLegal, renderLegal } from "./panels/legal.js";
import { initReportPrompts } from "./panels/report-prompts.js";
import { initUpload } from "./panels/upload.js";
import { initResults, renderResults } from "./results.js";
import { initViewer } from "./viewer/index.js";
import { initRoamer, initTheme } from "./appearance.js";
import { initNotes } from "./notes.js";
import { checkHealth } from "./health.js";

initTheme();
initRoamer();
initNotes();
initAccess();
initCriteria();
initAnatomy();
initLegal();
initReportPrompts();
initUpload();
initResults();
initViewer();
onChange(renderResults);

[state.me, state.criteria, state.anatomy, state.legal, state.reportSections] = await Promise.all([
  api.getMe(), api.getCriteria(), api.getAnatomy(), api.getLegal(), api.getReportPrompts(),
]);
renderAccess();
renderCriteriaState();
renderAnatomyState();
renderLegal();
initAccordion();   // erst nach dem Laden, damit aufgeklappte Abschnitte gefüllt werden
renderResults();
checkHealth();
