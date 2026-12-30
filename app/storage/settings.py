"""Einstellungen des Admins: Kriterien, RFx-Anatomie, Prompts, Deckblatt, Arbeitsliste, Fragenkatalog und Risikokatalog.
Jede liegt in einer eigenen Datei, ohne Datei gilt der Standard aus defaults.py."""
import defaults
from storage.files import DATA, ListFile, TextFile, read_json, write_json

criteria = TextFile("criteria.txt", defaults.CRITERIA)
anatomy = ListFile("anatomy.json", defaults.PARTS)
legal_prompt = TextFile("legal_prompt.txt", defaults.LEGAL_PROMPT)
chat_prompt = TextFile("chat_prompt.txt", defaults.CHAT_PROMPT)
cover_fields = ListFile("cover_fields.json", [])   # ohne Vorgaben, die Felder legt der Admin an
worklist_name = TextFile("worklist_name.txt", defaults.WORKLIST_NAME)
categories = ListFile("worklist_categories.json", defaults.WORKLIST_CATEGORIES, empty_resets=True)
catalog = ListFile("question_catalog.json", defaults.CATALOG)
risk_template = ListFile("risk_template.json", defaults.RISK_TEMPLATE, empty_resets=True)

REPORT_PROMPTS_FILE = DATA / "report_prompts.json"
OLD_LLM_FILE = DATA / "llm.json"
LLM_FILE = DATA / "llm_connection.json"


def load_cover_fields() -> list[dict]:
    """Felder aus Versionen vor 0.12.0 haben noch keinen Platz und stehen abwechselnd links und rechts."""
    return [{"column": 1 + i % 2, **field} for i, field in enumerate(cover_fields.load())]


def load_report_prompts() -> dict[str, str]:
    """Bestandteile des Management-Berichts: Schlüssel -> Prompt."""
    saved = read_json(REPORT_PROMPTS_FILE, {})
    return {key: saved.get(key) or prompt for sections in defaults.REPORT_SECTIONS.values() for key, (_, prompt) in sections.items()}


def save_report_prompts(prompts: dict[str, str]) -> None:
    """Ein leerer Prompt setzt diesen Bestandteil auf den Standard zurück."""
    write_json(REPORT_PROMPTS_FILE, {key: prompts.get(key, "").strip() for key in defaults.REPORT_TITLES})


def load_llm_connection() -> dict | None:
    """In der Oberfläche eingetragene Verbindung zum Sprachmodell. None = es gilt die Konfiguration."""
    return read_json(LLM_FILE, None)


def save_llm_connection(connection: dict) -> None:
    write_json(LLM_FILE, connection, private=True)   # enthält den API-Schlüssel


def reset_llm_connection() -> None:
    LLM_FILE.unlink(missing_ok=True)


def remove_old_llm_settings() -> None:
    """Bis Version 0.2.0 lag hier die KI-Verbindung samt API-Schlüssel im Klartext. Sie gilt nicht mehr, die heutige steht in LLM_FILE."""
    try:
        OLD_LLM_FILE.unlink(missing_ok=True)
    except OSError as exc:  # die App soll deshalb nicht ausfallen
        print(f"Alte Datei llm.json ließ sich nicht löschen: {exc}", flush=True)
