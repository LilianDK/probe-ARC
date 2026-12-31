"""Ausgabedokumente als ZIP."""
from pydantic import BaseModel

from models.legal import Finding, Prediction
from models.report import ReportRequest
from models.tender import Evidence, PartResult, Passage, Point, Question


class ExportPart(PartResult):
    name: str  # Name des Teils der RFx-Anatomie
    questions: list[Question] = []  # Bieterfragen zu diesem Teil
    findings: list[Finding] | None = None   # None = keine Prüfung vorgesehen oder nicht gelungen
    review_failed: bool = False  # die kritische Prüfung ist unvollständig
    predictions: list[Prediction] | None = None   # None = kein Abgleich mit früheren Kommentaren
    predict_failed: bool = False  # der Abgleich mit früheren Kommentaren ist unvollständig
    passages: list[Passage] = []  # Absätze, die dem Teil zugeordnet sind
    error: str | None = None  # Fehlermeldung, wenn der Teil nicht ausgewertet werden konnte


class ExportRequest(BaseModel):
    name: str  # Name der Ausschreibung
    documents: list[str]  # Namen der ausgewerteten Dokumente
    summary: list[Point] = []  # Aussagen dazu, worum es in der Ausschreibung geht
    summary_passages: list[Passage] = []  # Absätze, die die Zusammenfassung belegen
    verdict: str  # Einstufung: RFI, RFP oder unklar
    reasoning: str  # Begründung der Einstufung
    evidence: list[Evidence] = []  # Belege für die Einstufung
    parts: list[ExportPart] = []  # Ergebnisse je Teil der RFx-Anatomie
    unassigned: list[Passage] = []  # Absätze, die zu keinem Teil gehören
    warnings: list[str] = []  # Hinweise, was nicht oder nur teilweise ausgewertet wurde
    report: ReportRequest | None = None  # Angaben für den Management-Bericht, None = ohne Bericht
