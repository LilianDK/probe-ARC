"""Kritische Prüfung und Abgleich mit früheren Legal-Kommentaren."""
from pydantic import BaseModel, Field, field_validator

from models.common import Located, Name, Risk, not_blank
from models.tender import Part, Passage


class Measure(BaseModel):
    kind: str = ""   # vermeiden, vermindern, übertragen, akzeptieren
    text: str


class Finding(BaseModel):
    """Ungünstige Ziffer aus der kritischen Prüfung."""
    clause: str = ""     # Ziffer, z. B. "§ 7 Abs. 2"; leer, wenn sie nicht im Text steht
    topic: str = ""
    risk: Risk
    issue: str
    measures: list[Measure] = []
    quote: str = ""      # geprüftes wörtliches Zitat
    sources: list[int] = []


class LegalPoint(Located):
    """Einwand aus einem früheren Legal-Kommentar."""
    topic: str = ""
    objection: str = Field(min_length=1)
    position: str = ""        # was Legal stattdessen verlangt hat
    quote: str = ""
    location: str = ""
    organisation: str = ""    # für die Herkunftsangabe beim Abgleich
    document: str = ""


class LegalDocument(BaseModel):
    organisation: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=1000)
    points: list[LegalPoint] = Field(min_length=1, max_length=5000)

    @field_validator("organisation")
    @classmethod
    def organisation_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Organisation angeben.")


class Prediction(Finding):
    """Erwarteter Einspruch von Legal. risk ist hier die Wahrscheinlichkeit, issue das Risiko."""
    objection: str = ""
    precedents: list[LegalPoint] = []


class PredictRequest(BaseModel):
    name: Name
    part: Part
    passages: list[Passage] = Field(min_length=1)
    points: list[LegalPoint] = Field(min_length=1)
