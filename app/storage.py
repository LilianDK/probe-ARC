"""Gespeicherte Einstellungen im Datenordner: Kriterien und RFx-Anatomie."""
import json
from pathlib import Path

import config
from anatomy import DEFAULT_PARTS
from llm import DEFAULT_CRITERIA

CRITERIA_FILE = Path(config.DATA_DIR) / "criteria.txt"
ANATOMY_FILE = Path(config.DATA_DIR) / "anatomy.json"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def remove_old_llm_settings() -> None:
    """Bis Version 0.2.0 lag hier die KI-Verbindung samt API-Schlüssel im Klartext. Sie wird nicht mehr gebraucht."""
    try:
        (Path(config.DATA_DIR) / "llm.json").unlink(missing_ok=True)
    except OSError as exc:  # die App soll deshalb nicht ausfallen
        print(f"Alte Datei llm.json ließ sich nicht löschen: {exc}", flush=True)


def load_criteria() -> str:
    if CRITERIA_FILE.exists():
        return CRITERIA_FILE.read_text(encoding="utf-8").strip() or DEFAULT_CRITERIA
    return DEFAULT_CRITERIA


def save_criteria(text: str) -> str:
    """Leerer Text setzt auf den Standard zurück."""
    _write(CRITERIA_FILE, text.strip())
    return load_criteria()


def load_anatomy() -> list[dict]:
    if ANATOMY_FILE.exists():
        return json.loads(ANATOMY_FILE.read_text(encoding="utf-8"))
    return DEFAULT_PARTS


def save_anatomy(parts: list[dict]) -> list[dict]:
    _write(ANATOMY_FILE, json.dumps(parts, ensure_ascii=False, indent=2))
    return parts


def reset_anatomy() -> list[dict]:
    ANATOMY_FILE.unlink(missing_ok=True)
    return DEFAULT_PARTS
