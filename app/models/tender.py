"""Ausschreibung auswerten: Einstufung, RFx-Anatomie, Bieterfragen, Überblick und Angaben für spotter-ARC."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from models.common import Located, Name, Prompt, Verdict, not_blank


class Part(BaseModel):
    """Teil der RFx-Anatomie, wird zu einem Ordner mit eigenem Ausgabedokument."""
    id: str = Field(min_length=1, max_length=60)  # Kennung des Teils
    name: str = Field(min_length=1, max_length=100)  # Name des Teils, zugleich Name des Ordners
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
    text: str  # Text des Abschnitts


class SignalRequest(BaseModel):
    document: Name  # Name des Dokuments
    sections: list[Section] = Field(min_length=1)  # Abschnitte des Dokuments mit Fundstelle


class Signal(Located):
    document: str  # Name des Dokuments
    location: str = ""  # Fundstelle im Dokument, z. B. "Seite 3"
    direction: Literal["RFI", "RFP"]  # wofür die Stelle spricht
    strong: bool = False  # die Stelle spricht allein schon deutlich dafür
    reason: str  # warum die Stelle dafür spricht
    quote: str  # geprüftes wörtliches Zitat


class ClassifyRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    signals: list[Signal] = Field(max_length=5000)  # gefundene Textstellen aus allen Dokumenten


class Evidence(Signal):
    number: int  # Nummer des Belegs, auf die die Begründung verweist
    key: bool = False  # entscheidender Beleg, die KI nennt ihn in der Begründung


class Passage(Located):
    number: int  # Nummer des Absatzes, auf die Quellen verweisen
    document: str  # Name des Dokuments
    location: str = ""  # Fundstelle im Dokument, z. B. "Seite 3"
    text: str  # Text des Absatzes


class Point(BaseModel):
    text: str  # Aussage
    sources: list[int] = []  # Nummern der Absätze, die die Aussage belegen


class PartResult(BaseModel):
    summary: list[Point] = []  # Aussagen, die den Teil zusammenfassen
    interpretation: list[Point] = []  # Deutung: was daraus für den Bieter folgt


class Question(BaseModel):
    topic: str = ""  # Stichwort zur Frage
    issue: str = ""      # was unklar ist
    question: str        # ausformulierte Bieterfrage
    sources: list[int] = []  # Nummern der Absätze, um die es geht


class AssignRequest(BaseModel):
    document: Name  # Name des Dokuments
    sections: list[Section] = Field(min_length=1)  # Abschnitte, die zugeordnet werden
    parts: list[Part] = Field(min_length=1)  # Teile der RFx-Anatomie, die zur Wahl stehen


class PartRequest(BaseModel):
    """Aufgabe zu einem Anatomie-Teil und seinen Absätzen."""
    name: Name  # Name der Ausschreibung
    verdict: Verdict  # Einstufung: RFI, RFP oder unklar
    part: Part  # Teil der RFx-Anatomie, um den es geht
    passages: list[Passage] = Field(min_length=1)  # Absätze, die dem Teil zugeordnet sind


class MergeRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    verdict: Verdict  # Einstufung: RFI, RFP oder unklar
    part: Part  # Teil der RFx-Anatomie, um den es geht
    results: list[PartResult] = Field(min_length=2)  # Teilergebnisse, die zusammengeführt werden


class QuestionRequest(PartRequest):
    known: list[str] = []   # Aussagen aus allen Teilen, damit nichts gefragt wird, was anderswo steht


class QuestionMergeRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    part: Part  # Teil der RFx-Anatomie, um den es geht
    questions: list[Question] = Field(min_length=1)  # Bieterfragen, die zusammengeführt werden


class OverviewRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    verdict: Verdict  # Einstufung: RFI, RFP oder unklar
    points: list[Point] = []        # Zusammenfassungen aller Teile
    passages: list[Passage] = []    # Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber
