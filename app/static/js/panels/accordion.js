// Aufklappbare Abschnitte (Kriterien, Anatomie, Legal, Chat, Bericht, Upload). Der Zustand wird im Browser gemerkt.
import { settings } from "../dom.js";

const openHandlers = {};
const closeHandlers = {};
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
  (open ? openHandlers : closeHandlers)[name]?.();
  settings.set("acc", { ...settings.get("acc", {}), [name]: open });
}

/** Aufgeklappte Abschnitte neu füllen. */
export const refreshOpen = () => Object.entries(openHandlers)
  .forEach(([name, fn]) => { if (!item(name).querySelector(".acc-body").hidden) fn(); });

export function initAccordion() {
  document.querySelectorAll(".acc-item").forEach((el) => {
    const name = el.dataset.acc;
    el.querySelector(".acc-head").addEventListener("click", () => setOpen(name, el.querySelector(".acc-body").hidden));
  });
  Object.entries(settings.get("acc", {})).forEach(([name, open]) => setOpen(name, open));
}
