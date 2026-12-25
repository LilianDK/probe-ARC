"""Dateien im Datenordner lesen und schreiben."""
import json
from pathlib import Path

import config

DATA = Path(config.DATA_DIR)


class NotFound(Exception):
    """Etwas Gespeichertes gibt es nicht mehr. Der Text ist die Meldung für die Oberfläche."""


def read_text(path: Path) -> str:
    """Inhalt ohne Leerraum am Rand, leer, wenn es die Datei nicht gibt."""
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def read_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_text(path: Path, text: str, private: bool = False) -> None:
    """Erst vollständig schreiben, dann ersetzen: Ein Abbruch lässt den alten Stand stehen. private: nur für den Benutzer der App lesbar."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp")
    if private:
        tmp.unlink(missing_ok=True)
        tmp.touch(mode=0o600)
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def write_json(path: Path, data, private: bool = False) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2), private)


class TextFile:
    """Änderbarer Text mit Standard. Ein leerer Text setzt auf den Standard zurück."""
    def __init__(self, name: str, default: str):
        self.path, self.default = DATA / name, default

    def load(self) -> str:
        return read_text(self.path) or self.default

    def save(self, text: str) -> None:
        write_text(self.path, text.strip())


class ListFile:
    """Änderbare Liste mit Standard. empty_resets: Eine leere Liste setzt auf den Standard zurück, sonst ist sie ein gültiger Stand."""
    def __init__(self, name: str, default: list[dict], empty_resets: bool = False):
        self.path, self.default, self.empty_resets = DATA / name, default, empty_resets

    def load(self) -> list[dict]:
        return read_json(self.path, self.default)

    def save(self, items: list[dict]) -> None:
        if self.empty_resets and (not items or items == self.default):
            self.reset()   # ohne Datei gelten auch spätere Änderungen am Standard
        else:
            write_json(self.path, items)

    def reset(self) -> None:
        self.path.unlink(missing_ok=True)
