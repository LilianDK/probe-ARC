// Einstieg: alle Bereiche verdrahten und Daten laden
import { api } from "./api.js";
import { state } from "./state.js";
import { initAccordion } from "./accordion.js";
import { initCriteria, renderCriteriaState } from "./criteria.js";
import { initAnatomy, renderAnatomyState } from "./anatomy.js";
import { initLegal, renderLegal } from "./legal.js";
import { initReport } from "./report.js";
import { initUpload } from "./upload.js";
import { initResults, renderResults } from "./results.js";
import { initViewer } from "./viewer.js";
import { initTheme } from "./settings.js";
import { checkHealth } from "./health.js";
import { initLLM, loadLLM } from "./llm.js";

initTheme();
initCriteria();
initAnatomy();
initLegal();
initReport();
initLLM();
initUpload();
initResults();
initViewer();

[state.criteria, state.anatomy, state.legal, state.reportSections] = await Promise.all([api.getCriteria(), api.getAnatomy(), api.getLegal(), api.getReportPrompts(), loadLLM()]);
renderCriteriaState();
renderAnatomyState();
renderLegal();
initAccordion();   // erst nach dem Laden, damit aufgeklappte Abschnitte gefüllt werden
renderResults();
checkHealth();
