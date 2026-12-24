// Prompts der Bestandteile des Management-Berichts bearbeiten
import { $, confirmClick, esc } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { locked } from "./access.js";
import { initEditor, saving } from "./editor.js";

const PAGES = { content: "Seite 1: Inhaltliche Analyse", contract: "Seite 2: Vertragliche Analyse" };

function fill() {
  $("report-list").innerHTML = Object.entries(PAGES).map(([kind, title]) => `<span class="label">${title}</span>
    ${state.reportSections.filter((s) => s.kind === kind).map((s) => `<div class="part-edit"><label for="rp-${s.key}"><strong>${esc(s.title)}</strong></label>
      <textarea id="rp-${s.key}" class="input mono" data-key="${s.key}" rows="3" maxlength="5000" spellcheck="false"${locked()}>${esc(s.prompt)}</textarea></div>`).join("")}`).join("");
  $("report-msg").textContent = "";
}

const save = (prompts) => saving("report-msg", async () => {
  state.reportSections = await api.saveReportPrompts(prompts);
  fill();
});

const read = () => Object.fromEntries([...document.querySelectorAll("#report-list [data-key]")].map((el) => [el.dataset.key, el.value]));

export function initReportPrompts() {
  initEditor("report", "report", { fill, save: () => save(read()) });
  confirmClick($("report-reset"), () => save({}));
}
