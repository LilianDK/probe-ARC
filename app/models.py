"""Datenmodelle der API (werden von FastAPI automatisch geprüft)."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from passages import place

Name = Annotated[str, Field(max_length=1000)]      # Ausschreibung oder Dokument
Verdict = Annotated[str, Field(max_length=20)]     # RFI, RFP oder unklar
Prompt = Annotated[str, Field(max_length=20000)]
Risk = Literal["hoch", "mittel", "niedrig"]
Status = Literal[0, 25, 50, 80, 100]               # Stufen aus defaults.STATUSES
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


# ---------- Einstellungen ----------
class TextSetting(BaseModel):
    """Kriterien oder Prompt. Leer = Standard."""
    text: Prompt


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


# ---------- Unterlagen und Einstufung ----------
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


# ---------- RFx-Anatomie ----------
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


# ---------- Chat mit den Unterlagen ----------
class ChatPassage(Passage):
    parts: list[str] = []   # Teile der RFx-Anatomie, denen die KI den Absatz zugeordnet hat


class ChatIndexRequest(BaseModel):
    passages: list[Passage] = Field(min_length=1)


class ChatTurn(BaseModel):
    """Frühere Frage mit Antwort."""
    question: str = Field(max_length=2000)
    answer: str = Field("", max_length=20000)


class ChatPart(BaseModel):
    """Teil der RFx-Anatomie, dem die Frage zugeordnet werden kann."""
    id: str = Field(max_length=60)
    name: str = Field(max_length=100)
    description: str = Field("", max_length=2000)


class ChatRequest(BaseModel):
    """Frage zu den Unterlagen. passages: bei der Suche alle Absätze, bei der Antwort die gefundenen."""
    name: Name
    question: str = Field(max_length=2000)
    history: list[ChatTurn] = Field([], max_length=20)
    passages: list[ChatPassage] = Field(min_length=1)
    parts: list[ChatPart] = []     # Teile, denen die Frage zugeordnet werden kann, leer = nicht zuordnen
    only: str = Field("", max_length=60)   # von Hand gewählt: nur in diesem Teil suchen
    half: bool = False             # nur halb so viel Text liefern, wenn noch Text aus einem Referenzdokument dazukommt

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Frage eingeben.")


# ---------- Kritische Prüfung und Legal-Kommentare ----------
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


# ---------- Überblick und spotter-ARC ----------
class OverviewRequest(BaseModel):
    name: Name
    verdict: Verdict
    points: list[Point] = []        # Zusammenfassungen aller Teile
    passages: list[Passage] = []    # Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber


class SpotterEntry(BaseModel):
    """Entspricht TenderIn in spotter-ARC. Status und Phase setzt spotter-ARC selbst (entdeckt, forming)."""
    title: str = Field(min_length=1, max_length=300)
    client: str = Field("", max_length=200)
    source: str = Field("", max_length=200)
    url: str = Field("", max_length=2000)
    deadline: date | None = None
    volume_eur: Amount | None = None
    notes: str = Field("", max_length=10000)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte einen Titel eintragen.")

    @field_validator("url")
    @classmethod
    def only_web_links(cls, v: str) -> str:
        if v and not v.lower().startswith(("http://", "https://")):
            raise ValueError("Der Link muss mit http:// oder https:// beginnen.")
        return v


# ---------- Management-Bericht ----------
class ReportItem(BaseModel):
    label: str = ""
    text: str
    sources: list[int] = []
    unverified: bool = False   # eine Zahl im Eintrag steht in keiner der Quellen


class AnalysisRequest(BaseModel):
    name: Name
    kind: Literal["content", "contract"]
    passages: list[Passage] = Field(min_length=1)


class CondenseRequest(BaseModel):
    name: Name
    key: str = Field(max_length=60)
    items: list[ReportItem] = Field(min_length=1)
    passages: list[Passage] = []


class ReportClause(BaseModel):
    clause: str = ""
    topic: str = ""
    risk: Risk
    issue: str
    quote: str = ""
    measure: str = ""
    legal: bool = False   # Legal hat Vergleichbares früher beanstandet
    sources: list[int] = []


class ReportRequest(BaseModel):
    title: Name
    client: str = ""
    verdict: str = ""
    deadline: date | None = None
    volume_eur: Amount | None = None
    content: dict[str, list[ReportItem]] = {}
    contract: dict[str, list[ReportItem]] = {}
    clauses: list[ReportClause] = []
    passages: list[Passage] = []


# ---------- Opportunity File ----------
class OpportunityPart(PartResult):
    id: str
    name: str
    description: str = ""
    numbers: list[int] = []                   # Nummern der zugeordneten Absätze, danach filtert der Chat
    questions: list[Question] | None = None   # None = konnte nicht erstellt werden
    error: str | None = None


class Opportunity(ReportRequest):
    """Alles, was die eigene Seite einer Ausschreibung braucht. content und contract sind verdichtet, details enthält alle Angaben."""
    documents: list[str] = []
    summary: list[Point] = []
    details: dict[str, list[ReportItem]] = {}
    parts: list[OpportunityPart] = []
    warnings: list[str] = []


class Category(BaseModel):
    """Kategorie der Arbeitsliste."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    description: str = Field("", max_length=200)   # Kurzbeschreibung in der Auswahl
    preset: bool = False                      # in neuen Opportunity Files ausgewählt
    sources: list[str] = []                   # Einträge der Auswertung: wie in defaults.py
    task: str = Field("", max_length=2000)    # wonach die KI die Unterlagen durchsucht, leer = nicht durchsuchen
    entry: str = Field("", max_length=40)     # Bezeichnung einer selbst ergänzten Zeile, z. B. "Partner"

    @field_validator("name")
    @classmethod
    def category_not_blank(cls, v: str) -> str:
        return not_blank(v, "Jede Kategorie braucht einen Namen.")


class WorklistSettings(BaseModel):
    text: str = Field("", max_length=100)       # Name der Arbeitsliste, leer = Standard
    categories: list[Category] | None = None    # None = Standard


class CategoryChoice(BaseModel):
    """Kategorie für eine Ausschreibung hinzunehmen oder weglassen."""
    id: str = Field(min_length=1, max_length=60)
    selected: bool


class CheckCategory(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    task: str = Field(min_length=1, max_length=2000)


class CheckFindRequest(BaseModel):
    name: Name
    categories: list[CheckCategory] = Field(min_length=1)
    passages: list[Passage] = Field(min_length=1)


class CheckedDocument(BaseModel):
    """Kategorie mit den Beschreibungen der Stellen, die in einem Dokument gefunden wurden."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    texts: list[str] = Field(min_length=1)


class CheckDescribeRequest(BaseModel):
    name: Name
    document: Name
    categories: list[CheckedDocument] = Field(min_length=1)


class CheckKey(BaseModel):
    """Ein Dokument oder eine Stelle darin, je Kategorie höchstens einmal."""
    category: str = Field(min_length=1, max_length=60)
    document: Name
    whole: bool = False   # das ganze Dokument, sonst die Stelle location
    location: str = Field("", max_length=1000)


class CheckItem(CheckKey):
    text: str = Field("", max_length=5000)   # was zu prüfen und zu klären ist
    sources: list[int] = []


class CheckResult(BaseModel):
    """Ergebnis der KI für ein Dokument. Es ersetzt die früheren Vorschläge zu diesen Kategorien."""
    document: Name
    categories: list[str] = Field(min_length=1)
    items: list[CheckItem]


class WorklistRow(BaseModel):
    category: str = ""
    kind: str = ""      # z. B. Muss-Anforderungen
    text: str
    status: Status = 0
    note: str = ""
    source: str = ""


class WorklistExport(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    title: Name
    rows: list[WorklistRow] = Field(max_length=10000)


class CoverField(BaseModel):
    """Feld auf dem Deckblatt, vom Admin angelegt. Die Frage geht beim Befüllen an den Chat mit den Unterlagen."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    question: str = Field(max_length=1500)

    @field_validator("name", "question")
    @classmethod
    def name_and_question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Jedes Feld braucht einen Namen und eine Frage.")


class CoverValue(BaseModel):
    """Wert auf dem Deckblatt. Leer heißt: gefragt, aber in den Unterlagen nicht gefunden."""
    field: str = Field(min_length=1, max_length=60)   # Kennung des Feldes oder "title"
    text: str = Field("", max_length=5000)
    sources: list[int] = []
    edited: bool = False   # von Hand eingetragen, wird beim Befüllen nicht überschrieben


MAX_REFERENCE = 500_000


class CatalogQuestion(BaseModel):
    """Frage aus dem Fragenkatalog des Admins. Der Chat beantwortet sie zu jeder Ausschreibung."""
    id: str = Field(min_length=1, max_length=60)
    topic: str = Field("", max_length=100)
    question: str = Field(max_length=1500)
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


Catalog = Annotated[list[CatalogQuestion], Field(max_length=500)]


class ReferencePlace(BaseModel):
    """Verwendete Stelle des Referenzdokuments. Der Text liegt bei der Antwort, weil der Admin ihn später ändern kann."""
    location: str = Field("", max_length=1000)
    text: str = Field(max_length=5000)


class CatalogAnswer(CoverValue):
    """Antwort auf eine Frage des Katalogs, field ist ihre Kennung. Thema und Frage stehen dabei, weil sich der Katalog ändern kann."""
    topic: str = Field("", max_length=100)
    question: str = Field(max_length=1500)
    references: list[ReferencePlace] = []           # sources zählt nur Stellen der Ausschreibung
    reference_key: str = Field("", max_length=64)   # Stand des Referenzdokuments bei der Antwort


class RiskField(BaseModel):
    """Feld im Template des Risikokatalogs, vom Admin angelegt."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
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


RiskTemplate = Annotated[list[RiskField], Field(max_length=50)]


class RiskValue(BaseModel):
    """Wert eines Feldes zu einem Risiko. Zahlen mit Punkt, Daten als JJJJ-MM-TT, leer = nicht ausgefüllt."""
    field: str = Field(min_length=1, max_length=60)
    text: str = Field("", max_length=5000)


class Progress(BaseModel):
    """Bearbeitungsstand zu einem Eintrag der Arbeitsliste oder zu einer Bieterfrage."""
    section: str = Field(max_length=80)
    text: str = Field(min_length=1, max_length=5000)
    status: Status = 0
    note: str = Field("", max_length=2000)
    category: str = Field("", max_length=60)   # von Hand gewählte Kategorie, leer = nach den Quellen
    remove: bool = False                       # eigenen Eintrag löschen


# ---------- Export ----------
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
