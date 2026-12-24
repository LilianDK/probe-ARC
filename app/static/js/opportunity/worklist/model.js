// Stand der Arbeitsliste: ausgewählte Kategorien, alle Einträge und ihre Zuordnung
import { isActive } from "../../checks.js";
import { entryOf, isOwn } from "../progress.js";
import { CHECKS, checkKey, checkRows, ownRows, resultRows } from "./rows.js";

const NONE = "Ohne Kategorie";

const isTouched = (e) => Boolean(e.status || e.note);
export const statusOf = (r) => entryOf(r.section, r.text).status;

export class Worklist {
  /** available: Kategorien des Admins, choices: Entscheidungen des Teams dazu, checks: Prüfliste. */
  constructor(t, titles, available, statuses, { categories: choices, checks }) {
    Object.assign(this, { t, available, statuses, choices, checks });
    this.documents = [...new Set(t.passages.map((p) => p.document))];
    this.results = resultRows(t, titles);
    this.refresh();
  }

  /** Nach jeder Änderung an choices, checks oder eigenen Einträgen. */
  refresh() {
    this.categories = this.available.filter((c) => isActive(c, this.choices));   // in der Reihenfolge der Einstellungen
    // Aus entfernten Kategorien bleibt sichtbar, woran schon jemand gearbeitet hat
    const items = this.checks.items.filter((x) => this.isChosen(x.category) || x.edited || isTouched(entryOf(CHECKS, checkKey(x))));
    this.rows = [...checkRows(this.t, this.documents, items), ...this.results, ...ownRows((category) => this.entryName(category))];
  }

  isChosen(category) { return this.categories.some((c) => c.id === category); }

  /** Bezeichnung einer selbst ergänzten Zeile. */
  entryName(category) { return this.available.find((c) => c.id === category)?.entry || "Eintrag"; }

  /** Kategorien, die noch nicht in der Liste stehen. */
  others() { return this.available.filter((c) => !isActive(c, this.choices)); }

  /** Von Hand gewählt, sonst nach der Art des Eintrags, nach der Prüfliste und zuletzt nach dem Teil der Anatomie. */
  categoryOf(r) {
    const chosen = entryOf(r.section, r.text).category || r.category;
    if (this.isChosen(chosen)) return chosen;
    const bySource = (kind) => r.origins.filter((x) => x.startsWith("kind:") === kind).map((x) => this.categories.find((c) => c.sources.includes(x))?.id);
    return [...bySource(true), ...this.checkedIn(r.sources), ...bySource(false)].find(Boolean) || this.categories.find((c) => c.sources.includes("rest"))?.id || "";
  }

  /** Kategorien, deren Stellen in der Prüfliste dieselben Absätze nennen, die mit den meisten zuerst. */
  checkedIn(sources) {
    const hits = new Map(this.categories.map((c) => [c.id, 0]));
    for (const x of this.checks.items) {
      if (hits.has(x.category)) hits.set(x.category, hits.get(x.category) + x.sources.filter((n) => sources.includes(n)).length);
    }
    return [...hits].filter(([, n]) => n).sort((a, b) => b[1] - a[1]).map(([key]) => key);
  }

  /** [{id, name, rows}] in der Reihenfolge der Einstellungen, was nirgends passt am Ende. */
  groups() {
    const list = [...this.categories, { id: "", name: NONE }].map((c) => ({ ...c, rows: this.rows.filter((r) => this.categoryOf(r) === c.id) }));
    return list.filter((g) => g.id || g.rows.length);
  }

  /** Kategorien, für die die KI die Unterlagen durchsucht. */
  searchable() { return this.categories.filter((c) => c.task); }

  /** Davon die, deren Unterlagen noch nicht vollständig durchsucht sind. */
  unchecked() { return this.searchable().filter((c) => !this.documents.every((d) => this.checks.checked[c.id]?.includes(d))); }

  /** Zahl der Einträge einer Kategorie, an denen schon jemand gearbeitet hat. */
  worked(category) {
    return this.rows.filter((r) => this.categoryOf(r) === category && (isOwn(r.section) || r.check?.edited || isTouched(entryOf(r.section, r.text)))).length;
  }
}
