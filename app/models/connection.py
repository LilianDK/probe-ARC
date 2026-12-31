"""Verbindung zum Sprachmodell, wie sie der Admin in der Oberfläche einträgt."""
import re
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

from models.common import not_blank


class LlmConnection(BaseModel):
    base_url: Annotated[str, Field(max_length=500)]  # Adresse des Sprachmodells, z. B. https://server/v1
    model: Annotated[str, Field(max_length=200)]  # Name des Modells
    api_key: Annotated[str, Field(max_length=2000)] = ""   # leer = bisherigen Schlüssel behalten, wenn die Adresse gleich bleibt

    @field_validator("base_url")
    @classmethod
    def _address(cls, value: str) -> str:
        value = not_blank(value, "Bitte eine Adresse eintragen.").rstrip("/").removesuffix("/chat/completions").rstrip("/")
        try:
            url = urlsplit(value)
            valid = url.scheme in ("http", "https") and url.hostname and (url.port is None or url.port > 0)
        except ValueError:
            valid = False
        if not valid or re.search(r"\s", value):
            raise ValueError("Die Adresse muss mit http:// oder https:// beginnen, zum Beispiel https://server/v1.")
        if "@" in url.netloc or url.query or url.fragment:
            raise ValueError("Die Adresse darf keine Zugangsdaten und keine Zusätze mit ? oder # enthalten. Der API-Key hat ein eigenes Feld.")
        return value

    @field_validator("model")
    @classmethod
    def _model(cls, value: str) -> str:
        return not_blank(value, "Bitte den Namen des Modells eintragen.")

    @field_validator("api_key")
    @classmethod
    def _key(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[\x21-\x7e]*", value):
            raise ValueError("Der API-Key enthält Leerzeichen oder Sonderzeichen. Bitte nur den Schlüssel selbst einfügen.")
        return value
