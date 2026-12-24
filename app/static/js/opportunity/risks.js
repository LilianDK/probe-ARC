// Risikokatalog: Das Team trägt Risiken nach dem Template des Admins ein. Jedes Feld wird einzeln gespeichert
import { $, count, errorHtml, esc } from "../dom.js";
import { api } from "../api.js";
import { hint } from "../viewer/html.js";

/** Passt ein gespeicherter Wert noch zum Feld? Gleiche Regeln wie _fits in api/opportunities.py. */
function fits(field, text) {
  if (field.type === "choice") return field.options.includes(text);
  if (field.type === "number") return /^-?\d+(\.\d+)?(e[+-]?\d+)?$/i.test(text);
  if (field.type === "date") return /^\d{4}-\d{2}-\d{2}$/.test(text);
  return true;
}

function inputHtml(field, id, text) {
  const attributes = `id="${id}" class="input" data-field="${esc(field.id)}"`;
  if (field.type === "choice") {
    return `<select ${attributes}><option value="">–</option>${field.options.map((x) => `<option${x === text ? " selected" : ""}>${esc(x)}</option>`).join("")}</select>`;
  }
  if (field.type === "long") return `<textarea ${attributes} rows="2" maxlength="5000">${esc(text)}</textarea>`;
  const type = { number: 'type="number" step="any"', date: 'type="date" max="9999-12-31"' }[field.type] || 'type="text" maxlength="5000"';
  return `<input ${attributes} ${type} value="${esc(text)}">`;
}

/** fields: Template, risks: [{id, values: {Feld: {name, text}}}]. */
export function initRisks(id, fields, risks) {
  const root = $("risk-catalog");
  let queue = Promise.resolve();   // nacheinander speichern, damit der letzte Stand gewinnt

  function fieldHtml(risk, field) {
    const value = risk.values[field.id];
    const valid = !value || fits(field, value.text);
    const input = `risk-${risk.id}-${field.id}`;
    return `<div class="risk-field${field.type === "long" ? " wide" : ""}"><label class="label" for="${esc(input)}">${esc(field.name)}</label>
      ${inputHtml(field, esc(input), valid ? value?.text ?? "" : "")}
      ${valid ? "" : `<span class="no-source" data-former>Früherer Wert: ${esc(value.text)}</span>`}</div>`;
  }

  /** Werte zu Feldern, die der Admin entfernt hat. */
  function formerHtml(risk) {
    const former = Object.entries(risk.values).filter(([key]) => !fields.some((f) => f.id === key));
    return former.length ? `<p class="hint">Nicht mehr im Template: ${former.map(([, v]) => `<strong>${esc(v.name)}</strong> ${esc(v.text)}`).join(" · ")}</p>` : "";
  }

  const riskHtml = (risk, i) => `<div class="risk-entry" data-risk="${esc(risk.id)}">
    <div class="risk-head"><strong>Risiko ${i + 1}</strong><button class="icon" type="button" data-delete title="Risiko löschen" aria-label="Risiko ${i + 1} löschen">✕</button></div>
    <div class="risk-fields">${fields.map((f) => fieldHtml(risk, f)).join("")}</div>${formerHtml(risk)}</div>`;

  const message = (html) => { $("risk-msg").innerHTML = html; };

  function render() {
    root.innerHTML = `${risks.length ? `<p class="hint">${count(risks.length, "Risiko", "Risiken")} eingetragen. Eingaben werden sofort gespeichert und gelten für alle.</p>` : hint("Noch keine Risiken eingetragen.")}
      ${risks.map(riskHtml).join("")}
      <div id="risk-msg" class="msg" role="status"></div>
      <div class="part-tools"><button class="secondary" type="button" data-add-risk>+ Risiko hinzufügen</button></div>`;
  }

  /** Nach allen laufenden Eingaben ausführen. Ein Fehler steht unter der Liste. */
  function run(action, errorText) {
    queue = queue.then(action).then(() => message(""), (err) => message(errorHtml(`${errorText}: ${err.message}`)));
    return queue;
  }

  const add = () => run(async () => {
    risks.push(await api.addRisk(id));
    render();
    [...root.querySelectorAll(".risk-entry")].at(-1).querySelector("[data-field]").focus();
  }, "Nicht angelegt");

  const remove = (risk) => run(async () => {
    await api.removeRisk(id, risk);
    risks = risks.filter((r) => r.id !== risk);
    render();
  }, "Nicht gelöscht");

  function save(input) {
    const { risk } = input.closest("[data-risk]").dataset;
    const text = input.value.trim();
    run(async () => {
      const saved = await api.saveRisk(id, risk, input.dataset.field, text);
      Object.assign(risks.find((r) => r.id === risk), saved);
      input.parentElement.querySelector("[data-former]")?.remove();
    }, "Nicht gespeichert");
  }

  root.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    if ("addRisk" in button.dataset) add();
    if ("delete" in button.dataset) {
      if (!button.dataset.sure) { button.dataset.sure = "1"; button.textContent = "Löschen?"; return; }   // erst der zweite Klick löscht
      remove(button.closest("[data-risk]").dataset.risk);
    }
  });
  root.addEventListener("change", (e) => {
    if (!e.target.matches("[data-field]")) return;
    if (e.target.validity.badInput) { message(errorHtml("Nicht gespeichert: Bitte eine vollständige Angabe machen.")); return; }
    save(e.target);
  });
  render();
}
