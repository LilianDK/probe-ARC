"""Opportunity File: Auswertung, Deckblatt, Fragenkatalog und Risikokatalog."""
import re
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from models.common import not_blank
from models.report import ReportItem, ReportRequest
from models.tender import PartResult, Point, Question


class OpportunityPart(PartResult):
    id: str  # Kennung des Teils der RFx-Anatomie
    name: str  # Name des Teils
    description: str = ""  # was in den Teil gehört
    numbers: list[int] = []                   # Nummern der zugeordneten Absätze, danach filtert der Chat
    questions: list[Question] | None = None   # None = konnte nicht erstellt werden
    error: str | None = None  # Fehlermeldung, wenn der Teil nicht ausgewertet werden konnte


class Opportunity(ReportRequest):
    """Alles, was die eigene Seite einer Ausschreibung braucht. content und contract sind verdichtet, details enthält alle Angaben."""
    documents: list[str] = []  # Namen der ausgewerteten Dokumente
    summary: list[Point] = []  # Aussagen dazu, worum es in der Ausschreibung geht
    details: dict[str, list[ReportItem]] = {}  # alle Angaben je Bestandteil des Berichts, nicht verdichtet
    parts: list[OpportunityPart] = []  # Ergebnisse je Teil der RFx-Anatomie
    warnings: list[str] = []  # Hinweise, was nicht oder nur teilweise ausgewertet wurde


class CoverField(BaseModel):
    """Feld auf dem Deckblatt, vom Admin angelegt. Die Frage geht beim Befüllen an den Chat mit den Unterlagen."""
    id: str = Field(min_length=1, max_length=60)  # Kennung des Feldes
    name: str = Field(max_length=100)  # Beschriftung auf dem Deckblatt
    question: str = Field(max_length=1500)  # Frage an die Unterlagen, die das Feld füllt
    column: Literal[1, 2, 3] = 1              # Platz: 1 = linke Spalte, 2 = rechte Spalte, 3 = über beide Spalten

    @field_validator("name", "question")
    @classmethod
    def name_and_question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Jedes Feld braucht einen Namen und eine Frage.")


class CoverValue(BaseModel):
    """Wert auf dem Deckblatt. Leer heißt: gefragt, aber in den Unterlagen nicht gefunden."""
    field: str = Field(min_length=1, max_length=60)   # Kennung des Feldes oder "title"
    text: str = Field("", max_length=5000)  # Inhalt des Feldes
    sources: list[int] = []  # Nummern der Absätze, die den Wert belegen
    edited: bool = False   # von Hand eingetragen, wird beim Befüllen nicht überschrieben


MAX_REFERENCE = 500_000   # Zeichen
MAX_QUESTION = 1500       # Zeichen
MAX_QUESTIONS = 500


class CatalogQuestion(BaseModel):
    """Frage aus dem Fragenkatalog des Admins. Der Chat beantwortet sie zu jeder Ausschreibung."""
    id: str = Field(min_length=1, max_length=60)  # Kennung der Frage
    topic: str = Field("", max_length=100)  # Thema, unter dem die Frage steht
    question: str = Field(max_length=MAX_QUESTION)  # Frage an die Unterlagen
    needs_reference: bool = False   # zusätzlich zu den Unterlagen das Referenzdokument heranziehen
    reference: str = ""             # dessen Text, leer = fehlt noch, dann wird die Frage nicht gestellt

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Im Fragenkatalog darf keine Frage leer sein.")

    @field_validator("reference")
    @classmethod
    def reference_not_too_long(cls, v: str) -> str:
        if len(v) > MAX_REFERENCE:
            raise ValueError(f"Ein Referenzdokument darf höchstens {MAX_REFERENCE:,} Zeichen haben.".replace(",", "."))
        return v.strip()


Catalog = Annotated[list[CatalogQuestion], Field(max_length=MAX_QUESTIONS)]


class ReferencePlace(BaseModel):
    """Verwendete Stelle des Referenzdokuments. Der Text liegt bei der Antwort, weil der Admin ihn später ändern kann."""
    location: str = Field("", max_length=1000)  # Fundstelle im Referenzdokument
    text: str = Field(max_length=5000)  # Text der Stelle


class CatalogAnswer(CoverValue):
    """Antwort auf eine Frage des Katalogs, field ist ihre Kennung. Thema und Frage stehen dabei, weil sich der Katalog ändern kann."""
    topic: str = Field("", max_length=100)  # Thema der Frage bei der Antwort
    question: str = Field(max_length=1500)  # Wortlaut der Frage bei der Antwort
    references: list[ReferencePlace] = []           # sources zählt nur Stellen der Ausschreibung
    reference_key: str = Field("", max_length=64)   # Stand des Referenzdokuments bei der Antwort


_NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?")   # so liefert der Browser Zahlen


class RiskField(BaseModel):
    """Feld im Template des Risikokatalogs, vom Admin angelegt."""
    id: str = Field(min_length=1, max_length=60)  # Kennung des Feldes
    name: str = Field(max_length=100)  # Beschriftung im Risikokatalog
    type: Literal["text", "long", "number", "date", "choice"] = "text"   # wie in defaults.RISK_TEMPLATE
    options: list[Annotated[str, Field(max_length=200)]] = Field([], max_length=100)   # Werte im Dropdown

    @field_validator("name")
    @classmethod
    def risk_field_not_blank(cls, v: str) -> str:
        return not_blank(v, "Jedes Feld im Risikokatalog braucht einen Namen.")

    @model_validator(mode="after")
    def choice_has_options(self):
        """Leere und doppelte Werte entfallen, andere Typen haben keine."""
        self.options = list(dict.fromkeys(x.strip() for x in self.options if x.strip())) if self.type == "choice" else []
        if self.type == "choice" and not self.options:
            raise ValueError(f"Das Dropdown „{self.name}“ braucht mindestens einen Wert.")
        return self

    def accepts(self, text: str) -> bool:
        """Passt der Wert zum Typ des Feldes? Gleiche Regeln wie fits in static/js/opportunity/risks.js."""
        if self.type == "choice":
            return text in self.options
        if self.type == "number":
            return _NUMBER.fullmatch(text) is not None
        if self.type == "date":
            try:
                return date.fromisoformat(text).isoformat() == text
            except ValueError:
                return False
        return True


RiskTemplate = Annotated[list[RiskField], Field(max_length=50)]


class RiskValue(BaseModel):
    """Wert eines Feldes zu einem Risiko. Zahlen mit Punkt, Daten als JJJJ-MM-TT, leer = nicht ausgefüllt."""
    field: str = Field(min_length=1, max_length=60)  # Kennung des Feldes im Template
    text: str = Field("", max_length=5000)  # Inhalt des Feldes
