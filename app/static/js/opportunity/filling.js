// Gemeinsames von Deckblatt und Fragenkatalog: Felder, die die KI aus den Unterlagen füllt und das Team von Hand ändern kann
import { errorHtml, esc } from "../dom.js";
import { refs } from "../html.js";

/** Herkunft eines Werts. */
export function origin(t, value, empty) {
  if (!value) return `<span class="hint">${empty}</span>`;
  if (value.edited) return '<span class="hint">von Hand eingetragen</span>';
  return value.text ? refs(t, value) : '<span class="hint">in den Unterlagen nicht gefunden</span>';
}

/** Neuen Stand in ein Feld eintragen, außer jemand schreibt gerade darin. */
export function showValue(input, text, originHtml) {
  if (input === document.activeElement) return;
  input.value = text ?? "";
  input.parentElement.querySelector(".cover-origin").innerHTML = originHtml;
}

/** Liefert eine Funktion, die Felder von der KI füllen lässt, immer nur ein Lauf auf einmal.
    message(HTML) zeigt Fortschritt und Fehler, onBusy(läuft) sperrt die Knöpfe. fill(onStep) füllt und liefert die Fehler je Feld. */
export function filler({ message, onBusy }) {
  let busy = false;
  const setBusy = (value) => { busy = value; onBusy(value); };
  return async (fill) => {
    if (busy) return;
    setBusy(true);
    let result = "";
    try {
      const failed = await fill((text) => message(`${esc(text)} …`));
      result = failed.map((x) => errorHtml(x)).join("<br>");
    } catch (err) {
      result = errorHtml(err.message);
    }
    setBusy(false);
    message(result);
  };
}
