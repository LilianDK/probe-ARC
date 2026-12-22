"""Gespeicherte Einstellungen im Datenordner: Kriterien, RFx-Anatomie und KI-Verbindung."""
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import config
from anatomy import DEFAULT_PARTS
from llm import DEFAULT_CRITERIA

CRITERIA_FILE = Path(config.DATA_DIR) / "criteria.txt"
ANATOMY_FILE = Path(config.DATA_DIR) / "anatomy.json"
LLM_FILE = Path(config.DATA_DIR) / "llm.json"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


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


@dataclass
class LLMSettings:
    """Verbindung zur KI. Werte aus der Oberfläche (data/llm.json) haben Vorrang vor der .env."""
    base_url: str
    model: str
    api_key: str = ""
    json_mode: bool = True
    verify_ssl: bool = True


def load_llm_settings() -> LLMSettings:
    settings = asdict(LLMSettings(config.LLM_BASE_URL, config.LLM_MODEL, config.LLM_API_KEY,
                                  config.LLM_JSON_MODE, config.LLM_VERIFY_SSL))
    if LLM_FILE.exists():
        saved = json.loads(LLM_FILE.read_text(encoding="utf-8"))
        settings.update({k: v for k, v in saved.items() if k in settings and v is not None})
    return LLMSettings(**settings)


def save_llm_settings(settings: LLMSettings) -> LLMSettings:
    _write(LLM_FILE, json.dumps(asdict(settings), ensure_ascii=False, indent=2))
    return load_llm_settings()


def reset_llm_settings() -> LLMSettings:
    """Zurück zu den Werten aus der .env."""
    LLM_FILE.unlink(missing_ok=True)
    return load_llm_settings()
