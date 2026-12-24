"""Arbeitsliste: gewählte Kategorien, Prüfliste der KI und Bearbeitungsstände."""
from pathlib import Path

from storage.files import read_json, write_json
from storage.opportunities.folder import changing, existing, lock

OWN = "eigen:"        # Anfang des Bereichs von Einträgen, die das Team selbst ergänzt hat, danach die Kennung der Kategorie
CHECKS = "pruefung"   # Bereich der Dokumente und Stellen aus der Prüfliste


# ---------- Kategorien ----------
def set_category(opportunity_id: str, category: str, selected: bool) -> dict[str, bool]:
    """Kategorie hinzunehmen oder weglassen. Liefert alle Entscheidungen, für die übrigen gilt die Vorauswahl."""
    with changing(opportunity_id, "categories.json", dict) as chosen:
        chosen[category] = selected
    return chosen


# ---------- Prüfliste ----------
def _no_checks() -> dict:
    return {"items": [], "checked": {}}


def read_checks(folder: Path) -> dict:
    """items: Dokumente und Stellen mit Beschreibung, checked: je Kategorie die durchsuchten Dokumente."""
    return read_json(folder / "checks.json", _no_checks())


def _check_key(item: dict) -> str:
    """Daran hängen Status und Notiz. Gleich wie checkKey in static/js/opportunity/worklist/rows.js."""
    return f'{item["category"]}|{item["document"]}|{"*" if item["whole"] else item["location"]}'


def save_checks(opportunity_id: str, document: str, categories: list[str], items: list[dict]) -> dict:
    """Vorschläge der KI zu einem Dokument übernehmen. Von Hand geänderte Beschreibungen bleiben, ebenso Einträge mit Status oder Notiz."""
    with changing(opportunity_id, "checks.json", _no_checks) as checks:
        used = {x["text"] for x in read_progress(existing(opportunity_id)) if x["section"] == CHECKS}
        fresh = {_check_key(x): {**x, "edited": False} for x in items}
        others = []
        for x in checks["items"]:
            key = _check_key(x)
            if x["document"] != document or x["category"] not in categories:
                others.append(x)
            elif x["edited"]:
                fresh[key] = {**x, "sources": fresh.get(key, x)["sources"]}
            elif key in used:
                fresh.setdefault(key, x)
        for c in categories:
            checks["checked"][c] = sorted({*checks["checked"].get(c, []), document})
        checks["items"] = others + list(fresh.values())
    return checks


def edit_check(opportunity_id: str, item: dict) -> dict:
    """Beschreibung von Hand ändern. Eine geleerte darf die KI wieder füllen."""
    text = item["text"].strip()
    with changing(opportunity_id, "checks.json", _no_checks) as checks:
        for x in checks["items"]:
            if _check_key(x) == _check_key(item):
                x.update(text=text, edited=bool(text))
    return checks


# ---------- Bearbeitungsstände ----------
def read_progress(folder: Path) -> list[dict]:
    """Bis Version 0.6.0 gab es nur einen Haken (done), er zählt als fertig."""
    return [{"section": x["section"], "text": x["text"], "status": x.get("status", 100 if x.get("done") else 0), "note": x["note"],
             "category": x.get("category", "")} for x in read_json(folder / "progress.json", [])]


def set_progress(opportunity_id: str, entry: dict, remove: bool) -> None:
    """Stand zu einem Eintrag speichern. Er hängt an Bereich und Text, weil eine neue Auswertung andere Einträge liefern kann."""
    # Eigene Einträge gibt es nur hier, sie bleiben bis zum Löschen. Alles andere entsteht aus der Auswertung neu
    keep = not remove and (entry["section"].startswith(OWN) or entry["status"] or entry["note"] or entry["category"])
    key = entry["section"], entry["text"]
    with lock:
        folder = existing(opportunity_id)
        entries = {(x["section"], x["text"]): x for x in read_progress(folder)}
        if keep:
            entries[key] = entry   # ein vorhandener Eintrag behält seinen Platz
        else:
            entries.pop(key, None)
        write_json(folder / "progress.json", list(entries.values()))
