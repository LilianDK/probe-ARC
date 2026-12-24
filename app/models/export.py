"""Ausgabedokumente als ZIP."""
from pydantic import BaseModel

from models.legal import Finding, Prediction
from models.report import ReportRequest
from models.tender import Evidence, PartResult, Passage, Point, Question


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
