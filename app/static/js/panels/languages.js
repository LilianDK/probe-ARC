// Vorgaben des Admins in zwei Sprachen: Hinweis zur Sprache des Formulars, Herkunft der Übersetzungen und neu laden nach dem Umschalten
import { $ } from "../dom.js";
import { api, texts } from "../api.js";
import { state } from "../state.js";
import { showTranslations } from "../translations.js";
import { hasChanges, refresh } from "./accordion.js";
import { renderCatalogState } from "./catalog.js";
import { renderCoverState } from "./cover.js";
import { renderRiskTemplateState } from "./risk-template.js";
import { renderWorklistState } from "./worklist.js";

// Abschnitt, zugleich Name am Server und Anfang der Kennungen im HTML
const SECTIONS = {
  cover: { field: "coverFields", load: api.getCoverFields, render: renderCoverState },
  worklist: { field: "worklist", load: api.getWorklist, render: renderWorklistState },
  catalog: { field: "catalog", load: api.getCatalog, render: renderCatalogState },
  risks: { field: "riskTemplate", load: api.getRiskTemplate, render: renderRiskTemplateState },
};
const names = Object.keys(SECTIONS);
const HINT = {
  de: "Die Texte dieses Formulars sind deutsch. Was Sie ändern, wird ins Englische übersetzt und ersetzt dort die bisherige Fassung.",
  en: "Die Texte dieses Formulars sind englisch. Was Sie ändern, wird ins Deutsche übersetzt und ersetzt dort die bisherige Fassung.",
};

const lineage = (name) => showTranslations($(`${name}-translations`), () => api.getSettingTranslations(name));
const hints = () => names.forEach((name) => { $(`${name}-language`).textContent = HINT[texts.language]; });

/** Vorgaben in der gewählten Sprache holen. Solange in einem der Formulare Ungespeichertes steht, bleiben alle in der bisherigen. */
async function sync() {
  if (texts.language === Lang.current || names.some(hasChanges)) return;
  texts.language = Lang.current;
  try {
    const loaded = await Promise.all(names.map((name) => SECTIONS[name].load()));
    names.forEach((name, i) => { state[SECTIONS[name].field] = loaded[i]; SECTIONS[name].render(); refresh(name); });
  } catch { /* gilt dann ab dem nächsten Laden der Seite */ }
  hints();
}

export function initLanguages() {
  for (const name of names) {
    $(`${name}-msg`).insertAdjacentHTML("beforebegin", `<p id="${name}-language" class="hint"></p><div id="${name}-translations" hidden></div>`);
    lineage(name);
  }
  hints();
  document.addEventListener("lang:change", sync);
  document.addEventListener("section:settled", (e) => { if (names.includes(e.detail)) { lineage(e.detail); sync(); } });
}
