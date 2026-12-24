"""Verarbeitung einer Ausschreibung. Die Oberfläche ruft die Schritte einzeln auf und zeigt so den Fortschritt."""
import base64
from datetime import datetime

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

import config
import spotter_client
from api.common import MAX_BYTES, dump, extract_chunks, read_upload, run_llm
from archive import files_from_zip
from documents.tender_zip import build_archive
from llm import anatomy, classification, findings, questions
from llm.overview import overview
from models.export import ExportRequest
from models.tender import (AssignRequest, ClassifyRequest, MergeRequest, OverviewRequest, PartRequest, QuestionMergeRequest, QuestionRequest,
                           SignalRequest, SpotterEntry)
from storage import settings

router = APIRouter(prefix="/api")


# ---------- Unterlagen ----------
@router.post("/unzip")
async def unzip(file: UploadFile = File(...)):
    """ZIP-Archiv öffnen und alle unterstützten Unterlagen zurückgeben."""
    try:
        files, skipped = files_from_zip(await read_upload(file), MAX_BYTES)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"files": [{"filename": name, "base64": base64.b64encode(data).decode()} for name, data in files],
            "skipped": skipped}


@router.post("/extract")
async def extract(file: UploadFile = File(...)):
    """Text einer Unterlage auslesen, aufgeteilt in Pakete für die KI."""
    return await extract_chunks(file)


# ---------- Einstufung ----------
@router.post("/signals")
async def signals(body: SignalRequest):
    """Textstellen für RFI oder RFP in einem Textpaket suchen. Nur wörtlich belegte Zitate kommen zurück."""
    found, rejected = await run_llm(classification.find_signals(body.document, dump(body.sections), settings.criteria.load()))
    return {"signals": found, "rejected": rejected}


@router.post("/classify")
async def classify(body: ClassifyRequest):
    """Ausschreibung anhand aller gefundenen Textstellen einstufen und begründen."""
    return await run_llm(classification.classify(body.name, dump(body.signals), settings.criteria.load()))


# ---------- RFx-Anatomie ----------
@router.post("/assign")
async def assign(body: AssignRequest):
    """Absätze eines Textpakets den Teilen der RFx-Anatomie zuordnen."""
    result = await run_llm(anatomy.assign(body.document, dump(body.sections), dump(body.parts)))
    return {"parts": [[body.parts[i].id for i in indices] for indices in result]}


@router.post("/part")
async def write_part(body: PartRequest):
    """Zusammenfassung und Deutung eines Anatomie-Teils mit dessen Prompt erstellen."""
    return await run_llm(anatomy.write_part(body.name, body.verdict, body.part.model_dump(), dump(body.passages)))


@router.post("/part/merge")
async def merge_part(body: MergeRequest):
    return await run_llm(anatomy.merge_part(body.name, body.verdict, body.part.model_dump(), dump(body.results)))


@router.post("/review")
async def review(body: PartRequest):
    """Ziffern eines Anatomie-Teils kritisch prüfen, z. B. Pönalen und Haftung in den Vertragsbedingungen."""
    found, rejected = await run_llm(findings.review(body.name, body.verdict, body.part.model_dump(), dump(body.passages)))
    return {"findings": found, "rejected": rejected}


@router.post("/questions")
async def ask_questions(body: QuestionRequest):
    """Unklare Themen eines Anatomie-Teils finden und Bieterfragen formulieren."""
    return await run_llm(questions.ask_questions(body.name, body.verdict, body.part.model_dump(), dump(body.passages), body.known))


@router.post("/questions/merge")
async def merge_questions(body: QuestionMergeRequest):
    return await run_llm(questions.merge_questions(body.name, body.part.model_dump(), dump(body.questions)))


# ---------- Ergebnis ----------
@router.post("/overview")
async def create_overview(body: OverviewRequest):
    """Gesamtzusammenfassung und Vorschlag für den Eintrag in spotter-ARC. Legt nichts an."""
    return await run_llm(overview(body.name, body.verdict, dump(body.points), dump(body.passages)))


@router.post("/spotter", status_code=201)
async def create_spotter_entry(body: SpotterEntry):
    """Eintrag in spotter-ARC anlegen. Die Oberfläche ruft das nur auf, wenn OK gedrückt wurde."""
    try:
        created = await spotter_client.create(body.model_dump(mode="json"))
    except spotter_client.SpotterError as exc:
        raise HTTPException(502, str(exc))
    return {"id": created.get("id"), "url": config.SPOTTER_PUBLIC_URL}


@router.post("/export")
def export(body: ExportRequest):
    """Ausgabedokumente als ZIP: je Anatomie-Teil ein Ordner mit Auswertung und Fragenkatalog."""
    return Response(build_archive(body), media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="rfx-anatomie_{datetime.now():%Y%m%d_%H%M%S}.zip"'})
