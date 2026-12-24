"""Opportunity Files anlegen, erneuern, laden, auflisten und löschen."""
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from storage.files import NotFound, read_json, write_json
from storage.opportunities.folder import GONE, OPPORTUNITY_DIR, existing, lock
from storage.opportunities.worklist import read_checks, read_progress


def create(data: dict, summary: dict) -> str:
    opportunity_id = uuid4().hex
    _write(OPPORTUNITY_DIR / opportunity_id, data, summary)
    return opportunity_id


def replace(opportunity_id: str, data: dict, summary: dict) -> None:
    """Auswertung erneuern. Was das Team eingetragen hat, bleibt."""
    _write(existing(opportunity_id), data, summary)


def _write(folder: Path, data: dict, summary: dict) -> None:
    write_json(folder / "data.json", data)
    # Kurzfassung für die Liste, damit sie nicht alle Unterlagen lesen muss. Zuletzt geschrieben: Erst dann ist die Datei vollständig
    write_json(folder / "summary.json", {**summary, "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})


def load(opportunity_id: str) -> dict:
    folder = existing(opportunity_id)
    if not (folder / "summary.json").exists():
        raise NotFound(GONE)
    return {"id": opportunity_id, "saved_at": read_json(folder / "summary.json", {})["saved_at"], "data": read_json(folder / "data.json", {}),
            "progress": read_progress(folder), "cover": read_json(folder / "cover.json", {}), "answers": read_json(folder / "answers.json", {}),
            "phase": read_json(folder / "phase.json", {}).get("phase", ""),
            "risks": read_json(folder / "risks.json", []), "categories": read_json(folder / "categories.json", {}), "checks": read_checks(folder)}


def listing() -> list[dict]:
    """Kurzfassungen, zuletzt gespeicherte zuerst."""
    found = [{"id": f.parent.name, **read_json(f, {}), **_own_title(f.parent)} for f in OPPORTUNITY_DIR.glob("*/summary.json")]
    return sorted(found, key=lambda x: x["saved_at"], reverse=True)


def _own_title(folder: Path) -> dict:
    """Auf dem Deckblatt geänderter Titel."""
    title = read_json(folder / "cover.json", {}).get("title")
    return {"title": title["text"]} if title else {}


def delete(opportunity_id: str) -> None:
    with lock:
        shutil.rmtree(existing(opportunity_id))
