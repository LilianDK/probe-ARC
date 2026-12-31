// Ansicht rechts neben dem Opportunity File: Chat, die Textstelle zu einer Quelle oder das Deckblatt als A4-Blatt
import { $, esc } from "../dom.js";
import { hint, label, passage, place } from "../html.js";

const CONTEXT = 2;   // so viele Absätze vor und nach der Textstelle

export function openSide(name) {
  document.querySelectorAll("[data-side]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.side === name)));
  ["chat", "source", "cover"].forEach((x) => { $(`pane-${x}`).hidden = x !== name; });
}

/** Auf schmalen Bildschirmen steht die Ansicht unter dem Inhalt. */
function reveal() {
  if (getComputedStyle($("side")).position === "static") $("side").scrollIntoView({ block: "start" });
}

/** Stelle des Referenzdokuments, das nur zu einer Frage des Fragenkatalogs gehört. */
export function showReference({ location, text }) {
  openSide("source");
  $("pane-source").innerHTML = `${label(`Referenzdokument, ${esc(location)}`)}<p translate="no" class="source-text hit">${esc(text)}</p>${hint("Diese Stelle stammt nicht aus der Ausschreibung.")}`;
  reveal();
}

/** Absatz der Ausschreibung mit seinen Nachbarn. */
export function showSource(t, number) {
  const found = passage(t, number);
  if (!found) return;
  const near = t.passages.slice(Math.max(0, number - 1 - CONTEXT), number + CONTEXT).filter((p) => p.document === found.document);
  const pane = $("pane-source");
  openSide("source");
  pane.innerHTML = label(`[${number}] ${esc(place(found))}`) + near.map((p) => `<p translate="no" class="source-text${p === found ? " hit" : ""}">${esc(p.text)}</p>`).join("");
  pane.scrollTop = pane.querySelector(".hit").offsetTop - pane.offsetTop - 20;
  reveal();
}
