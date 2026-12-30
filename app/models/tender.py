"""Ausschreibung auswerten: Einstufung, RFx-Anatomie, Bieterfragen, Überblick und Angaben für spotter-ARC."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from models.common import Located, Name, Prompt, Verdict, not_blank


class Part(BaseModel):
    """Teil der RFx-Anatomie, wird zu einem Ordner mit eigenem Ausgabedokument."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=2000)            # was hineingehört, steuert die Zuordnung
    prompt: str = Field(min_length=1, max_length=20000)  # Auftrag für Zusammenfassung und Deutung
    question_prompt: Prompt = ""                         # worauf bei den Bieterfragen zu achten ist
    review_prompt: Prompt = ""                           # kritische Prüfung einzelner Ziffern, leer = keine

    @field_validator("name", "prompt")
    @classmethod
    def name_and_prompt_not_blank(cls, v: str) -> str:
        return not_blank(v, "Name und Prompt dürfen nicht leer sein.")


class Section(BaseModel):
    label: str = ""   # Fundstelle, z. B. "Seite 3" oder "Abschnitt „Zuschlag“"
    text: str


class SignalRequest(BaseModel):
    document: Name
    sections: list[Section] = Field(min_length=1)


class Signal(Located):
    document: str
    location: str = ""
    direction: Literal["RFI", "RFP"]
    strong: bool = False
    reason: str
    quote: str


class ClassifyRequest(BaseModel):
    name: Name
    signals: list[Signal] = Field(max_length=5000)


class Evidence(Signal):
    number: int
    key: bool = False


class Passage(Located):
    number: int
    document: str
    location: str = ""
    text: str


class Point(BaseModel):
    text: str
    sources: list[int] = []


class PartResult(BaseModel):
    summary: list[Point] = []
    interpretation: list[Point] = []


class Question(BaseModel):
    topic: str = ""
    issue: str = ""      # was unklar ist
    question: str        # ausformulierte Bieterfrage
    sources: list[int] = []


class AssignRequest(BaseModel):
    document: Name
    sections: list[Section] = Field(min_length=1)
    parts: list[Part] = Field(min_length=1)


class PartRequest(BaseModel):
    """Aufgabe zu einem Anatomie-Teil und seinen Absätzen."""
    name: Name
    verdict: Verdict
    part: Part
    passages: list[Passage] = Field(min_length=1)


class MergeRequest(BaseModel):
    name: Name
    verdict: Verdict
    part: Part
    results: list[PartResult] = Field(min_length=2)


class QuestionRequest(PartRequest):
    known: list[str] = []   # Aussagen aus allen Teilen, damit nichts gefragt wird, was anderswo steht


class QuestionMergeRequest(BaseModel):
    name: Name
    part: Part
    questions: list[Question] = Field(min_length=1)


class OverviewRequest(BaseModel):
    name: Name
    verdict: Verdict
    points: list[Point] = []        # Zusammenfassungen aller Teile
    passages: list[Passage] = []    # Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber
