"""Verbindung zum Sprachmodell: aus der Oberfläche, sonst aus der Konfiguration."""
from dataclasses import dataclass, field

import config
from storage import settings


@dataclass(frozen=True)
class Connection:
    base_url: str  # Adresse des Sprachmodells, z. B. https://server/v1
    model: str  # Name des Modells
    api_key: str = field(default="", repr=False)  # Schlüssel für den Zugang, leer = ohne
    custom: bool = False   # in der Oberfläche eingetragen

    @property
    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}


def _build(base_url: str, model: str, api_key: str, custom: bool) -> Connection:
    """Der Schlüssel aus der Konfiguration gilt nur für die Adresse aus der Konfiguration."""
    return Connection(base_url, model, api_key or (config.LLM_API_KEY if base_url == config.LLM_BASE_URL else ""), custom)


def current() -> Connection:
    saved = settings.load_llm_connection()
    return _build(**saved, custom=True) if saved else _build(config.LLM_BASE_URL, config.LLM_MODEL, "", custom=False)


def save(base_url: str, model: str, api_key: str) -> None:
    """Ohne neuen Schlüssel gilt der eingetragene weiter, aber nur für dieselbe Adresse. Sonst könnte ihn jeder an einen eigenen Server
    schicken lassen, denn die App hat keine Anmeldung."""
    saved = settings.load_llm_connection()
    if not api_key and saved and saved["base_url"] == base_url:
        api_key = saved["api_key"]
    settings.save_llm_connection({"base_url": base_url, "model": model, "api_key": api_key})
