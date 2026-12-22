"""Datenmodelle der API (werden von FastAPI automatisch geprüft)."""
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Criteria(BaseModel):
    text: str = Field(max_length=20000)


class Section(BaseModel):
    label: str = ""   # Fundstelle, z. B. "Seite 3" oder "Abschnitt „Zuschlag“"
    text: str


class SignalRequest(BaseModel):
    document: str = Field(max_length=1000)
    sections: list[Section] = Field(min_length=1)


class Signal(BaseModel):
    document: str
    location: str = ""
    direction: Literal["RFI", "RFP"]
    strong: bool = False
    reason: str
    quote: str


class ClassifyRequest(BaseModel):
    name: str = Field(max_length=1000)
    signals: list[Signal] = Field(max_length=5000)


class Part(BaseModel):
    """Teil der RFx-Anatomie, wird zu einem Ordner mit eigenem Ausgabedokument."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=2000)            # was hineingehört, steuert die Zuordnung
    prompt: str = Field(min_length=1, max_length=20000)  # Auftrag für Zusammenfassung und Deutung

    question_prompt: str = Field("", max_length=20000)   # worauf bei den Bieterfragen zu achten ist

    review_prompt: str = Field("", max_length=20000)     # kritische Prüfung einzelner Ziffern, leer = keine

    @field_validator("name", "prompt")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name und Prompt dürfen nicht leer sein.")
        return v.strip()


class AssignRequest(BaseModel):
    document: str = Field(max_length=1000)
    sections: list[Section] = Field(min_length=1)
    parts: list[Part] = Field(min_length=1)


class Passage(BaseModel):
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


class Measure(BaseModel):
    kind: str = ""   # vermeiden, vermindern, übertragen, akzeptieren
    text: str


class LegalPoint(BaseModel):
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
        if not v.strip():
            raise ValueError("Bitte eine Organisation angeben.")
        return v.strip()


class Finding(BaseModel):
    """Ungünstige Ziffer aus der kritischen Prüfung."""
    clause: str = ""     # Ziffer, z. B. "§ 7 Abs. 2"; leer, wenn sie nicht im Text steht
    topic: str = ""
    risk: Literal["hoch", "mittel", "niedrig"]
    issue: str
    measures: list[Measure] = []
    quote: str = ""      # geprüftes wörtliches Zitat
    sources: list[int] = []


class Prediction(Finding):
    """Erwarteter Einspruch von Legal. risk ist hier die Wahrscheinlichkeit, issue das Risiko."""
    objection: str = ""
    precedents: list[LegalPoint] = []


class ReviewRequest(BaseModel):
    name: str = Field(max_length=1000)
    verdict: str = Field(max_length=20)
    part: Part
    passages: list[Passage] = Field(min_length=1)


class PredictRequest(BaseModel):
    name: str = Field(max_length=1000)
    part: Part
    passages: list[Passage] = Field(min_length=1)
    points: list[LegalPoint] = Field(min_length=1)


class QuestionRequest(BaseModel):
    name: str = Field(max_length=1000)
    verdict: str = Field(max_length=20)
    part: Part
    passages: list[Passage] = Field(min_length=1)
    known: list[str] = []   # Aussagen aus allen Teilen, damit nichts gefragt wird, was anderswo steht


class QuestionMergeRequest(BaseModel):
    name: str = Field(max_length=1000)
    part: Part
    questions: list[Question] = Field(min_length=1)


class WriteRequest(BaseModel):
    name: str = Field(max_length=1000)
    verdict: str = Field(max_length=20)
    part: Part
    passages: list[Passage] = Field(min_length=1)


class MergeRequest(BaseModel):
    name: str = Field(max_length=1000)
    verdict: str = Field(max_length=20)
    part: Part
    results: list[PartResult] = Field(min_length=2)


class OverviewRequest(BaseModel):
    name: str = Field(max_length=1000)
    verdict: str = Field(max_length=20)
    points: list[Point] = []        # Zusammenfassungen aller Teile
    passages: list[Passage] = []    # Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber


class SpotterEntry(BaseModel):
    """Entspricht TenderIn in spotter-ARC. Status und Phase setzt spotter-ARC selbst (entdeckt, forming)."""
    title: str = Field(min_length=1, max_length=300)
    client: str = Field("", max_length=200)
    source: str = Field("", max_length=200)
    url: str = Field("", max_length=2000)
    deadline: date | None = None
    volume_eur: float | None = Field(None, ge=0, allow_inf_nan=False)
    notes: str = Field("", max_length=10000)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Bitte einen Titel eintragen.")
        return v.strip()

    @field_validator("url")
    @classmethod
    def only_web_links(cls, v: str) -> str:
        if v and not v.lower().startswith(("http://", "https://")):
            raise ValueError("Der Link muss mit http:// oder https:// beginnen.")
        return v


class Evidence(Signal):
    number: int
    key: bool = False


class ReportItem(BaseModel):
    label: str = ""
    text: str
    sources: list[int] = []
    unverified: bool = False   # eine Zahl im Eintrag steht in keiner der Quellen


class AnalysisRequest(BaseModel):
    name: str = Field(max_length=1000)
    kind: Literal["content", "contract"]
    passages: list[Passage] = Field(min_length=1)


class CondenseRequest(BaseModel):
    name: str = Field(max_length=1000)
    key: str = Field(max_length=60)
    items: list[ReportItem] = Field(min_length=1)
    passages: list[Passage] = []


class ReportClause(BaseModel):
    clause: str = ""
    topic: str = ""
    risk: Literal["hoch", "mittel", "niedrig"]
    issue: str
    quote: str = ""
    measure: str = ""
    legal: bool = False   # Legal hat Vergleichbares früher beanstandet
    sources: list[int] = []


class ReportRequest(BaseModel):
    title: str = Field(max_length=1000)
    client: str = ""
    verdict: str = ""
    deadline: date | None = None
    volume_eur: float | None = Field(None, ge=0, allow_inf_nan=False)
    content: dict[str, list[ReportItem]] = {}
    contract: dict[str, list[ReportItem]] = {}
    clauses: list[ReportClause] = []
    passages: list[Passage] = []


class ExportPart(PartResult):
    name: str
    questions: list[Question] = []
    findings: list[Finding] | None = None   # None = keine Prüfung vorgesehen oder nicht gelungen
    review_failed: bool = False
    predictions: list[Prediction] | None = None   # None = kein Abgleich mit früheren Kommentaren
    predict_failed: bool = False
    passages: list[Passage] = []
    error: str | None = None


class ExportRequest(BaseModel):
    name: str
    documents: list[str]
    summary: list[Point] = []
    summary_passages: list[Passage] = []
    verdict: str
    reasoning: str
    evidence: list[Evidence] = []
    parts: list[ExportPart] = []
    unassigned: list[Passage] = []
    warnings: list[str] = []
    report: ReportRequest | None = None


class LLMSettingsIn(BaseModel):
    base_url: str = Field(min_length=1, max_length=500)
    model: str = Field(min_length=1, max_length=200)
    api_key: str | None = None   # None = gespeicherten Schlüssel behalten, "" = Schlüssel löschen
    json_mode: bool = True
    verify_ssl: bool = True

    @field_validator("base_url")
    @classmethod
    def check_url(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not re.match(r"^https?://[^\s/]+", v):
            raise ValueError("Adresse muss mit http:// oder https:// beginnen.")
        return v

    @field_validator("model")
    @classmethod
    def strip_model(cls, v: str) -> str:
        return v.strip()
