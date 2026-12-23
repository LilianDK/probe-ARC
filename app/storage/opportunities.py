"""Opportunity Files: je Ausschreibung ein Ordner mit der Auswertung und den Bearbeitungsständen des Angebotsteams."""
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from storage.files import DATA, read_json, write_json

OPPORTUNITY_DIR = DATA / "opportunities"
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
            "data": read_json(folder / "data.json", {}), "progress": read_json(folder / "progress.json", []), "cover": read_json(folder / "cover.json", {})}


def listing() -> list[dict]:
    """Kurzfassungen, zuletzt gespeicherte zuerst."""
    found = [{"id": f.parent.name, **read_json(f, {}), **_own_title(f.parent)} for f in OPPORTUNITY_DIR.glob("*/summary.json")]
    return sorted(found, key=lambda x: x["saved_at"], reverse=True)


def _own_title(folder: Path) -> dict:
    """Auf dem Deckblatt geänderter Titel."""
    title = read_json(folder / "cover.json", {}).get("title")
    return {"title": title["text"]} if title else {}


def set_cover(opportunity_id: str, value: dict) -> dict | None:
    """Wert auf dem Deckblatt speichern und das ganze Deckblatt liefern. Von Hand Eingetragenes ersetzt nur eine neue Eingabe von Hand.
    Ein von Hand geleertes Feld ist wieder unbefüllt."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return None
        cover = read_json(folder / "cover.json", {})
        field = value.pop("field")
        if value["edited"] and not value["text"].strip():
            cover.pop(field, None)
        elif value["edited"] or not cover.get(field, {}).get("edited"):
            cover[field] = value
        write_json(folder / "cover.json", cover)
        return cover


def set_progress(opportunity_id: str, entry: dict) -> bool:
    """Stand zu einem Eintrag speichern. Er hängt an Bereich und Text, weil eine neue Auswertung andere Einträge liefern kann."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return False
        others = [x for x in read_json(folder / "progress.json", []) if (x["section"], x["text"]) != (entry["section"], entry["text"])]
        write_json(folder / "progress.json", others + ([entry] if entry["done"] or entry["note"] or entry["category"] else []))
        return True


def delete(opportunity_id: str) -> bool:
    with _lock:
        folder = _folder(opportunity_id)
        if folder:
            shutil.rmtree(folder)
        return folder is not None
