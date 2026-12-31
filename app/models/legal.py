"""Kritische Prüfung und Abgleich mit früheren Legal-Kommentaren."""
from pydantic import BaseModel, Field, field_validator

from models.common import Located, Name, Risk, not_blank
from models.tender import Part, Passage


class Measure(BaseModel):
    kind: str = ""   # vermeiden, vermindern, übertragen, akzeptieren
    text: str  # Beschreibung der Maßnahme


class Finding(BaseModel):
    """Ungünstige Ziffer aus der kritischen Prüfung."""
    clause: str = ""     # Ziffer, z. B. "§ 7 Abs. 2"; leer, wenn sie nicht im Text steht
    topic: str = ""  # Stichwort zum Inhalt der Ziffer
    risk: Risk  # Risiko für den Bieter
    issue: str  # was an der Ziffer ungünstig ist
    measures: list[Measure] = []  # Wege, mit dem Risiko umzugehen
    quote: str = ""      # geprüftes wörtliches Zitat
    sources: list[int] = []  # Nummern der Absätze, in denen das Zitat steht


class LegalPoint(Located):
    """Einwand aus einem früheren Legal-Kommentar."""
    topic: str = ""  # Stichwort, z. B. Vertragsstrafe
    objection: str = Field(min_length=1)  # was Legal beanstandet hat und warum
    position: str = ""        # was Legal stattdessen verlangt hat
    quote: str = ""  # geprüftes wörtliches Zitat aus dem Kommentar
    location: str = ""  # Fundstelle im Dokument, z. B. "Seite 3"
    organisation: str = ""    # für die Herkunftsangabe beim Abgleich
    document: str = ""  # Name des kommentierten Dokuments


class LegalDocument(BaseModel):
    organisation: str = Field(min_length=1, max_length=100)  # Organisation, zu der der Kommentar gehört
    name: str = Field(min_length=1, max_length=1000)  # Name des Dokuments
    points: list[LegalPoint] = Field(min_length=1, max_length=5000)  # Einwände, die im Dokument gefunden wurden

    @field_validator("organisation")
    @classmethod
    def organisation_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Organisation angeben.")


class Prediction(Finding):
    """Erwarteter Einspruch von Legal. risk ist hier die Wahrscheinlichkeit, issue das Risiko."""
    objection: str = ""  # was Legal voraussichtlich sagen wird
    precedents: list[LegalPoint] = []  # passende frühere Einwände, auf die sich die Vorhersage stützt


class PredictRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    part: Part  # Teil der RFx-Anatomie, der abgeglichen wird
    passages: list[Passage] = Field(min_length=1)  # Absätze des neuen Vertrags
    points: list[LegalPoint] = Field(min_length=1)  # frühere Einwände von Legal zum Vergleichen
