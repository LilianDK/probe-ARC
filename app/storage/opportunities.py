"""Opportunity Files: je Ausschreibung ein Ordner mit der Auswertung und den Bearbeitungsständen des Angebotsteams."""
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from storage.files import DATA, read_json, write_json

OPPORTUNITY_DIR = DATA / "opportunities"
OWN = "eigen:"        # Anfang des Bereichs von Einträgen, die das Team selbst ergänzt hat, danach die Kennung der Kategorie
CHECKS = "pruefung"   # Bereich der Dokumente und Stellen aus der Prüfliste
MAX_RISKS = 1000      # Einträge im Risikokatalog
_lock = Lock()   # Bearbeitungsstände werden gelesen, geändert und zurückgeschrieben


def _folder(opportunity_id: str) -> Path | None:
    folder = OPPORTUNITY_DIR / opportunity_id
    return folder if re.fullmatch(r"[0-9a-f]{32}", opportunity_id) and folder.is_dir() else None


def create(data: dict, summary: dict) -> str:
    opportunity_id = uuid4().hex
    _write(OPPORTUNITY_DIR / opportunity_id, data, summary)
    return opportunity_id


def replace(opportunity_id: str, data: dict, summary: dict) -> bool:
    """Auswertung erneuern, die Bearbeitungsstände bleiben. False, wenn es das Opportunity File nicht gibt."""
    folder = _folder(opportunity_id)
    if folder:
        _write(folder, data, summary)
    return folder is not None


def _write(folder: Path, data: dict, summary: dict) -> None:
    write_json(folder / "data.json", data)
    # Kurzfassung für die Liste, damit sie nicht alle Unterlagen lesen muss. Zuletzt geschrieben: Erst dann ist die Datei vollständig
    write_json(folder / "summary.json", {**summary, "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})


def load(opportunity_id: str) -> dict | None:
    folder = _folder(opportunity_id)
    if folder is None or not (folder / "summary.json").exists():
        return None
    return {"id": opportunity_id, "saved_at": read_json(folder / "summary.json", {})["saved_at"],
            "data": read_json(folder / "data.json", {}), "progress": _progress(folder), "cover": read_json(folder / "cover.json", {}),
            "answers": read_json(folder / "answers.json", {}),
            "risks": read_json(folder / "risks.json", []),
            "categories": read_json(folder / "categories.json", {}), "checks": _checks(folder)}


def listing() -> list[dict]:
    """Kurzfassungen, zuletzt gespeicherte zuerst."""
    found = [{"id": f.parent.name, **read_json(f, {}), **_own_title(f.parent)} for f in OPPORTUNITY_DIR.glob("*/summary.json")]
    return sorted(found, key=lambda x: x["saved_at"], reverse=True)


def _own_title(folder: Path) -> dict:
    """Auf dem Deckblatt geänderter Titel."""
    title = read_json(folder / "cover.json", {}).get("title")
    return {"title": title["text"]} if title else {}


def set_category(opportunity_id: str, category: str, selected: bool) -> dict[str, bool] | None:
    """Kategorie der Arbeitsliste hinzunehmen oder weglassen. Liefert alle Entscheidungen, für die übrigen gilt die Vorauswahl."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return None
        chosen = {**read_json(folder / "categories.json", {}), category: selected}
        write_json(folder / "categories.json", chosen)
        return chosen


def _progress(folder: Path) -> list[dict]:
    """Bearbeitungsstände. Bis Version 0.6.0 gab es nur einen Haken (done), er zählt als fertig."""
    return [{"section": x["section"], "text": x["text"], "status": x.get("status", 100 if x.get("done") else 0), "note": x["note"],
             "category": x.get("category", "")} for x in read_json(folder / "progress.json", [])]


def _checks(folder: Path) -> dict:
    """items: Dokumente und Stellen mit Beschreibung, checked: je Kategorie die durchsuchten Dokumente."""
    return read_json(folder / "checks.json", {"items": [], "checked": {}})


def _check_key(item: dict) -> str:
    """Daran hängen Status und Notiz. Gleich wie checkKey in static/js/opportunity/worklist.js."""
    return f'{item["category"]}|{item["document"]}|{"*" if item["whole"] else item["location"]}'


def save_checks(opportunity_id: str, document: str, categories: list[str], items: list[dict]) -> dict | None:
    """Vorschläge der KI zu einem Dokument übernehmen. Von Hand geänderte Beschreibungen bleiben, ebenso Einträge mit Status oder Notiz."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return None
        checks = _checks(folder)
        used = {x["text"] for x in _progress(folder) if x["section"] == CHECKS}
        fresh = {_check_key(x): {**x, "edited": False} for x in items}
        others = []
        for x in checks["items"]:
            if x["document"] != document or x["category"] not in categories:
                others.append(x)
            elif x["edited"]:
                fresh[_check_key(x)] = {**x, "sources": fresh.get(_check_key(x), x)["sources"]}
            elif _check_key(x) in used:
                fresh.setdefault(_check_key(x), x)
        for c in categories:
            checks["checked"][c] = sorted({*checks["checked"].get(c, []), document})
        checks["items"] = others + list(fresh.values())
        write_json(folder / "checks.json", checks)
        return checks


def edit_check(opportunity_id: str, item: dict) -> dict | None:
    """Beschreibung von Hand ändern. Eine geleerte darf die KI wieder füllen."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return None
        checks = _checks(folder)
        for x in checks["items"]:
            if _check_key(x) == _check_key(item):
                x.update(text=item["text"].strip(), edited=bool(item["text"].strip()))
        write_json(folder / "checks.json", checks)
        return checks


def set_cover(opportunity_id: str, value: dict) -> dict | None:
    return _set_value(opportunity_id, "cover.json", value)


def set_answer(opportunity_id: str, value: dict) -> dict | None:
    return _set_value(opportunity_id, "answers.json", value)


def _set_value(opportunity_id: str, file: str, value: dict) -> dict | None:
    """Wert auf dem Deckblatt oder Antwort im Fragenkatalog speichern und alle Werte der Datei liefern. Von Hand Eingetragenes ersetzt nur eine neue Eingabe von Hand.
    Ein von Hand geleertes Feld ist wieder unbefüllt."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return None
        values = read_json(folder / file, {})
        field = value.pop("field")
        if value["edited"] and not value["text"].strip():
            values.pop(field, None)
        elif value["edited"] or not values.get(field, {}).get("edited"):
            values[field] = value
        write_json(folder / file, values)
        return values


def set_progress(opportunity_id: str, entry: dict) -> bool:
    """Stand zu einem Eintrag speichern. Er hängt an Bereich und Text, weil eine neue Auswertung andere Einträge liefern kann."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return False
        # Eigene Einträge gibt es nur hier, sie bleiben bis zum Löschen. Alles andere entsteht aus der Auswertung neu
        keep = not entry.pop("remove") and (entry["section"].startswith(OWN) or entry["status"] or entry["note"] or entry["category"])
        entries = {(x["section"], x["text"]): x for x in _progress(folder)}
        entries[entry["section"], entry["text"]] = entry   # ein vorhandener Eintrag behält seinen Platz
        if not keep:
            del entries[entry["section"], entry["text"]]
        write_json(folder / "progress.json", list(entries.values()))
        return True


def add_risk(opportunity_id: str) -> dict | None:
    """Leeren Eintrag am Ende des Risikokatalogs anlegen. None ohne Opportunity File, {} wenn der Katalog voll ist."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return None
        risks = read_json(folder / "risks.json", [])
        if len(risks) >= MAX_RISKS:
            return {}
        risks.append({"id": uuid4().hex, "values": {}})
        write_json(folder / "risks.json", risks)
        return risks[-1]


def set_risk(opportunity_id: str, risk_id: str, field: dict, text: str) -> dict | None:
    """Ein Feld speichern und den Eintrag liefern. Der Name des Feldes steht beim Wert, weil der Admin es später entfernen kann."""
    with _lock:
        folder = _folder(opportunity_id)
        risks = read_json(folder / "risks.json", []) if folder else []
        risk = next((r for r in risks if r["id"] == risk_id), None)
        if risk is None:
            return None
        if text:
            risk["values"][field["id"]] = {"name": field["name"], "text": text}
        else:
            risk["values"].pop(field["id"], None)
        write_json(folder / "risks.json", risks)
        return risk


def delete_risk(opportunity_id: str, risk_id: str) -> bool:
    with _lock:
        folder = _folder(opportunity_id)
        risks = read_json(folder / "risks.json", []) if folder else []
        keep = [r for r in risks if r["id"] != risk_id]
        if len(keep) == len(risks):
            return False
        write_json(folder / "risks.json", keep)
        return True


def delete(opportunity_id: str) -> bool:
    with _lock:
        folder = _folder(opportunity_id)
        if folder:
            shutil.rmtree(folder)
        return folder is not None
