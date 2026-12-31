// Aufklappbare Abschnitte (Kriterien, Anatomie, Legal, Chat, Bericht, Upload). Der Zustand wird im Browser gemerkt.
import { settings } from "../dom.js";

const openHandlers = {};
const closeHandlers = {};
const changed = new Set();   // Abschnitte mit Eingaben, die noch nicht gespeichert sind
const item = (name) => document.querySelector(`.acc-item[data-acc="${name}"]`);

/** Funktion registrieren, die beim Aufklappen eines Abschnitts läuft. */
export function onOpen(name, fn) { openHandlers[name] = fn; }

/** Dasselbe beim Zuklappen. */
export function onClose(name, fn) { closeHandlers[name] = fn; }

export function setOpen(name, open) {
  const el = item(name);
  if (!el) return;
  el.querySelector(".acc-head").setAttribute("aria-expanded", String(open));
  el.querySelector(".acc-body").hidden = !open;
  settled(name);
  (open ? openHandlers : closeHandlers)[name]?.();
  settings.set("acc", { ...settings.get("acc", {}), [name]: open });
}

const isOpen = (name) => !item(name).querySelector(".acc-body").hidden;

/** Der Abschnitt zeigt wieder den gespeicherten Stand. */
export function settled(name) {
  if (changed.delete(name)) document.dispatchEvent(new CustomEvent("section:settled", { detail: name }));
}
export const hasChanges = (name) => changed.has(name);
/** Einen Abschnitt neu füllen, falls er aufgeklappt ist. */
export function refresh(name) { if (isOpen(name)) openHandlers[name]?.(); }

/** Aufgeklappte Abschnitte neu füllen. */
export const refreshOpen = () => Object.entries(openHandlers)
  .forEach(([name, fn]) => { if (isOpen(name)) fn(); });

export function initAccordion() {
  document.querySelectorAll(".acc-item").forEach((el) => {
    const name = el.dataset.acc;
    const body = el.querySelector(".acc-body");
    body.addEventListener("input", () => changed.add(name));
    body.addEventListener("click", (e) => { if (e.target.closest("button") && !e.target.closest("[data-close]")) changed.add(name); });
    el.querySelector(".acc-head").addEventListener("click", () => setOpen(name, el.querySelector(".acc-body").hidden));
  });
  Object.entries(settings.get("acc", {})).forEach(([name, open]) => setOpen(name, open));
}
