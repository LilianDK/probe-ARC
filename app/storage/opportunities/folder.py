"""Ordner eines Opportunity Files finden und eine Datei darin ändern."""
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

from storage.files import DATA, NotFound, read_json, write_json

OPPORTUNITY_DIR = DATA / "opportunities"
GONE = "Dieses Opportunity File gibt es nicht mehr."
lock = Lock()   # Lesen, Ändern und Schreiben gehören zusammen


def existing(opportunity_id: str, gone: str = GONE) -> Path:
    """Ordner zu einer Kennung. NotFound mit dem Text gone, wenn es ihn nicht gibt."""
    folder = OPPORTUNITY_DIR / opportunity_id
    if not re.fullmatch(r"[0-9a-f]{32}", opportunity_id) or not folder.is_dir():
        raise NotFound(gone)
    return folder


@contextmanager
def changing(opportunity_id: str, file: str, empty: Callable[[], dict | list], gone: str = GONE) -> Iterator:
    """Inhalt einer Datei zum Ändern, danach wird er gespeichert, bei einem Fehler nicht. empty: Inhalt, solange es die Datei nicht gibt."""
    with lock:
        path = existing(opportunity_id, gone) / file
        content = read_json(path, empty())
        yield content
        write_json(path, content)
