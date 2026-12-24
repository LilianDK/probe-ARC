// Kriterien für RFI und RFP bearbeiten
import { api } from "../api.js";
import { textEditor } from "./editor.js";

export const { init: initCriteria, renderState: renderCriteriaState } = textEditor("criteria", "criteria", "criteria", api.saveCriteria);
