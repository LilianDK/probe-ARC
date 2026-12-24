"""Gemeinsame Typen und Prüfungen der Datenmodelle."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from passages import place

Name = Annotated[str, Field(max_length=1000)]      # Ausschreibung oder Dokument
Verdict = Annotated[str, Field(max_length=20)]     # RFI, RFP oder unklar
Phase = Literal["", "RFI", "RFP"]                  # Art der Ausschreibung für den Fragenkatalog, leer = offen
Prompt = Annotated[str, Field(max_length=20000)]
Risk = Literal["hoch", "mittel", "niedrig"]
Amount = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def verdict_text(verdict: str) -> str:
    """Einstufung in Worten, für Berichte und Word-Dateien."""
    return {"RFI": "eher RFI", "RFP": "eher RFP"}.get(verdict, "nicht eindeutig")


def not_blank(value: str, message: str) -> str:
    """Leerraum am Rand entfernen, leere Angaben ablehnen."""
    if not value.strip():
        raise ValueError(message)
    return value.strip()


class Located(BaseModel):
    """Etwas mit Dokument und Fundstelle."""
    @property
    def place(self) -> str:
        return place(self.document, self.location)


class TextSetting(BaseModel):
    """Kriterien oder Prompt. Leer = Standard."""
    text: Prompt
