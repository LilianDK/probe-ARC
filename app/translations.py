"""Was Menschen eintragen, auf Deutsch und Englisch: Opportunity Files und die Vorgaben des Admins, die alle lesen.

Regeln und Prompt stehen in bilingual.py, die Ablage in bilingual_texts.py. Gespeichert bleibt immer der Wortlaut, den jemand geschrieben hat,
und nur er geht an die KI. Die Übersetzung ist für die Anzeige. Texte der KI, Kriterien, Anatomie und Prompts werden nicht übersetzt.
"""
import logging

import httpx

import bilingual
import bilingual_texts
from llm import connection
from storage import settings
from storage.files import read_json
from storage.opportunities.folder import OPPORTUNITY_DIR, existing
from storage.opportunities.worklist import read_checks, read_progress

LIST = ("*",)
# Vorgaben des Admins: Name -> (laden, Felder mit Texten)
SETTINGS = {
    "cover": (settings.load_cover_fields, ("*.name", "*.question")),
    "catalog": (settings.catalog.load, ("*.topic", "*.question")),
    "worklist": (settings.categories.load, ("*.name", "*.description")),
    "risks": (settings.risk_template.load, ("*.name",)),
}
# Teile eines Opportunity Files -> Felder mit Texten
FILE = {"cover": ("*.text",), "answers": ("*.text",), "risks": ("*.values.*.text",), "progress": ("*.note",), "checks": ("items.*.text",)}
TIMEOUT = 300   # Sekunden je Text
_log = logging.getLogger("translation")


def _by_hand(folder) -> list[str]:
    """Texte eines Opportunity Files, die ein Mensch geschrieben hat."""
    cover, answers, risks = (read_json(folder / name, empty) for name, empty in (("cover.json", {}), ("answers.json", {}), ("risks.json", [])))
    return [text for text in (
        *(x["text"] for x in (*cover.values(), *answers.values(), *read_checks(folder)["items"]) if x.get("edited")),
        *(value["text"] for risk in risks for value in risk["values"].values()),
        *(x["note"] for x in read_progress(folder))) if text]


def _documents():
    for name, (load, patterns) in SETTINGS.items():
        yield f"settings/{name}", load(), patterns
    for file in OPPORTUNITY_DIR.glob("*/summary.json"):
        yield f"file/{file.parent.name}", _by_hand(file.parent), LIST


texts = bilingual_texts.Texts(lambda: OPPORTUNITY_DIR.parent / "translations.db", _documents)


def _ask(prompt: str) -> str | None:
    server = connection.current()
    payload = {"model": server.model, "messages": [{"role": "user", "content": prompt}], "stream": False}
    try:
        r = httpx.post(f"{server.base_url}/chat/completions", json=payload, headers=server.headers, timeout=httpx.Timeout(TIMEOUT, connect=10))
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"] or ""
    except Exception as exc:   # noqa: BLE001  egal warum: Die Übersetzung bleibt ausstehend und wird später nachgeholt
        _log.warning("model not usable for translations: %s", type(exc).__name__)
        return None


worker = bilingual.Worker(texts, _ask, lambda: connection.current().model)


# ---------- Vorgaben des Admins ----------
def setting(name: str, content: list[dict], lang: str) -> list[dict]:
    return texts.shown(f"settings/{name}", content, SETTINGS[name][1], lang)


def accept_setting(name: str, new: list[dict], lang: str) -> list[dict]:
    """Die Vorgaben so, wie sie gespeichert werden."""
    load, patterns = SETTINGS[name]
    return texts.accept(f"settings/{name}", new, load(), patterns, lang)


def original_question(question: str) -> str:
    """Frage im Wortlaut des Admins. Für die Antwort hängt die Oberfläche in einer neuen Zeile Hinweise zum Stil an."""
    first, line, style = question.partition("\nAntworte")
    for place in ("settings/cover", "settings/catalog"):
        found = texts.original(place, first)
        if found != first:
            return found + line + style
    return question


# ---------- Opportunity Files ----------
def part(opportunity_id: str, name: str, content, lang: str):
    """Ein Teil eines Opportunity Files in der Sprache der Oberfläche."""
    content = texts.shown(f"file/{opportunity_id}", content, FILE[name], lang)
    if name == "answers":   # Die Frage steht im Katalog und hängt an dessen Übersetzung
        content = texts.shown("settings/catalog", content, ("*.question",), lang)
    return content


def file(content: dict, lang: str) -> dict:
    return {**content, **{name: part(content["id"], name, content[name], lang) for name in FILE}}


def title(entry: dict, lang: str) -> dict:
    """Eintrag der Liste: Der Titel kann auf dem Deckblatt von Hand geändert sein."""
    return texts.shown(f"file/{entry['id']}", entry, ("title",), lang)


def accept(opportunity_id: str, text: str, lang: str) -> str:
    """Eine Eingabe so, wie sie gespeichert wird. Vor dem Speichern aufrufen, danach worker.wake()."""
    return texts.accept(f"file/{opportunity_id}", [text], _by_hand(existing(opportunity_id)), LIST, lang)[0]


# ---------- Herkunft ----------
def of_setting(name: str) -> dict:
    load, patterns = SETTINGS[name]
    return {"waiting": texts.waiting(f"settings/{name}", load(), patterns), "log": texts.log(f"settings/{name}")}


def of_file(opportunity_id: str) -> dict:
    place = f"file/{opportunity_id}"
    return {"waiting": texts.waiting(place, _by_hand(existing(opportunity_id)), LIST), "log": texts.log(place)}
