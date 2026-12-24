"""Kriterien, RFx-Anatomie und Prompts. Ein leerer Text setzt jeweils auf den Standard aus defaults.py zurück."""
import defaults
from storage.files import DATA, read_json, read_text, write_json, write_text

CRITERIA_FILE = DATA / "criteria.txt"
ANATOMY_FILE = DATA / "anatomy.json"
LEGAL_PROMPT_FILE = DATA / "legal_prompt.txt"
REPORT_PROMPTS_FILE = DATA / "report_prompts.json"
CHAT_PROMPT_FILE = DATA / "chat_prompt.txt"
COVER_FILE = DATA / "cover_fields.json"
WORKLIST_FILE = DATA / "worklist_name.txt"
CATEGORIES_FILE = DATA / "worklist_categories.json"
CATALOG_FILE = DATA / "question_catalog.json"
RISK_TEMPLATE_FILE = DATA / "risk_template.json"
OLD_LLM_FILE = DATA / "llm.json"


def remove_old_llm_settings() -> None:
    """Bis Version 0.2.0 lag hier die KI-Verbindung samt API-Schlüssel im Klartext. Sie wird nicht mehr gebraucht."""
    try:
        OLD_LLM_FILE.unlink(missing_ok=True)
    except OSError as exc:  # die App soll deshalb nicht ausfallen
        print(f"Alte Datei llm.json ließ sich nicht löschen: {exc}", flush=True)


# ---------- Kriterien ----------
def load_criteria() -> str:
    return read_text(CRITERIA_FILE) or defaults.CRITERIA


def save_criteria(text: str) -> None:
    write_text(CRITERIA_FILE, text.strip())


# ---------- RFx-Anatomie ----------
def load_anatomy() -> list[dict]:
    return read_json(ANATOMY_FILE, defaults.PARTS)


def save_anatomy(parts: list[dict]) -> None:
    write_json(ANATOMY_FILE, parts)


def reset_anatomy() -> None:
    ANATOMY_FILE.unlink(missing_ok=True)


# ---------- Abgleich mit Legal-Kommentaren ----------
def load_legal_prompt() -> str:
    return read_text(LEGAL_PROMPT_FILE) or defaults.LEGAL_PROMPT


def save_legal_prompt(text: str) -> None:
    write_text(LEGAL_PROMPT_FILE, text.strip())


# ---------- Chat mit den Unterlagen ----------
def load_chat_prompt() -> str:
    return read_text(CHAT_PROMPT_FILE) or defaults.CHAT_PROMPT


def save_chat_prompt(text: str) -> None:
    write_text(CHAT_PROMPT_FILE, text.strip())


# ---------- Opportunity File: Deckblatt, Name und Kategorien der Arbeitsliste ----------
def load_cover_fields() -> list[dict]:
    """Ohne Vorgaben: Die Felder legt der Admin an."""
    return read_json(COVER_FILE, [])


def save_cover_fields(fields: list[dict]) -> None:
    write_json(COVER_FILE, fields)


def load_worklist_name() -> str:
    return read_text(WORKLIST_FILE) or defaults.WORKLIST_NAME


def save_worklist_name(name: str) -> None:
    write_text(WORKLIST_FILE, " ".join(name.split()))


def load_categories() -> list[dict]:
    return read_json(CATEGORIES_FILE, defaults.WORKLIST_CATEGORIES)


def save_categories(categories: list[dict] | None) -> None:
    if not categories or categories == defaults.WORKLIST_CATEGORIES:
        CATEGORIES_FILE.unlink(missing_ok=True)
    else:
        write_json(CATEGORIES_FILE, categories)


# ---------- Fragenkatalog ----------
def load_catalog() -> list[dict]:
    return read_json(CATALOG_FILE, defaults.CATALOG)


def save_catalog(questions: list[dict]) -> None:
    write_json(CATALOG_FILE, questions)


# ---------- Risikokatalog ----------
def load_risk_template() -> list[dict]:
    return read_json(RISK_TEMPLATE_FILE, defaults.RISK_TEMPLATE)


def save_risk_template(fields: list[dict]) -> None:
    if not fields or fields == defaults.RISK_TEMPLATE:
        RISK_TEMPLATE_FILE.unlink(missing_ok=True)
    else:
        write_json(RISK_TEMPLATE_FILE, fields)


# ---------- Management-Bericht ----------
def load_report_prompts() -> dict[str, str]:
    """Schlüssel des Bestandteils -> Prompt."""
    saved = read_json(REPORT_PROMPTS_FILE, {})
    return {key: saved.get(key) or prompt for sections in defaults.REPORT_SECTIONS.values() for key, (_, prompt) in sections.items()}


def save_report_prompts(prompts: dict[str, str]) -> None:
    write_json(REPORT_PROMPTS_FILE, {key: prompts.get(key, "").strip()
                                     for sections in defaults.REPORT_SECTIONS.values() for key in sections})
