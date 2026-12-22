"""probe-ARC · Haupt-API: Web-Oberfläche, Einstellungen und Verarbeitung.

Aufbau:
  extractor_client.py  Aufrufe an den Extractor-Microservice
  passages.py          Text in Abschnitte teilen, Zitate am Original prüfen
  llm.py               Einstufen, zuordnen, zusammenfassen und deuten (lokales LLM)
  anatomy.py           Standard-Teile der RFx-Anatomie mit ihren Prompts
  export.py            Ausgabedokumente als Word-Dateien in Ordnern (ZIP)
  legal.py             frühere Legal-Kommentare speichern und mit neuen Verträgen abgleichen
  report.py            Management-Bericht: Analysen erstellen und ablegen
  report_html.py       Aussehen des Berichts
  spotter_client.py    Eintrag in spotter-ARC anlegen
  archive.py           Unterlagen aus ZIP-Archiven holen
  storage.py           Kriterien, Anatomie und KI-Verbindung speichern
  static/              Oberfläche (Aussehen: static/css/theme.css)
"""
import base64
import os
from datetime import datetime
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import Field

import config
import extractor_client
import legal
import llm
import report
import spotter_client
import storage
import tracing
from archive import files_from_zip
from export import build_archive
from models import (AnalysisRequest, AssignRequest, ClassifyRequest, CondenseRequest, Criteria, ExportRequest, LegalDocument,
                    LLMSettingsIn, MergeRequest, OverviewRequest, Part, PredictRequest, QuestionMergeRequest, QuestionRequest,
                    ReportRequest, ReviewRequest, SignalRequest, SpotterEntry, WriteRequest)
from passages import blocks, chunk
from report_html import render

# Versionsnummer steht in app/VERSION (bei jeder Änderung hochzählen), dazu im Cluster der Image-Tag
VERSION = (Path(__file__).parent / "VERSION").read_text(encoding="utf-8").strip()
BUILD = os.getenv("APP_BUILD", "").strip()
app = FastAPI(title="probe-ARC", version=VERSION)
MAX_BYTES = config.MAX_UPLOAD_MB * 1024 * 1024


@app.on_event("shutdown")
def _flush_traces():
    tracing.flush()


async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"Datei größer als {config.MAX_UPLOAD_MB} MB.")
    return data


# ---------- Status ----------
@app.get("/healthz")
def healthz():
    """Leichter Lebenszeichen-Check für Kubernetes (prüft weder Extractor noch KI)."""
    return {"status": "ok"}


@app.get("/api/health")
async def health():
    return {"app": "ok", "version": app.version, "build": BUILD, "tracing": tracing.enabled(),
            "extractor": await extractor_client.check(), **await llm.check(storage.load_llm_settings())}


# ---------- Einstellungen ----------
def _criteria_response() -> dict:
    return {"text": storage.load_criteria(), "default": llm.DEFAULT_CRITERIA}


@app.get("/api/criteria")
def get_criteria():
    return _criteria_response()


@app.put("/api/criteria")
def put_criteria(body: Criteria):
    """Leerer Text setzt auf den Standard zurück."""
    storage.save_criteria(body.text)
    return _criteria_response()


@app.get("/api/anatomy")
def get_anatomy():
    return storage.load_anatomy()


@app.put("/api/anatomy")
def put_anatomy(parts: list[Part]):
    if not parts:
        raise HTTPException(400, "Mindestens ein Teil muss bleiben.")
    names = [p.name.casefold() for p in parts]
    if len(set(names)) != len(names) or len({p.id for p in parts}) != len(parts):
        raise HTTPException(400, "Die Namen der Teile müssen eindeutig sein.")
    return storage.save_anatomy([p.model_dump() for p in parts])


@app.delete("/api/anatomy")
def reset_anatomy():
    """Zurück zu den Standard-Teilen und -Prompts."""
    return storage.reset_anatomy()


def _llm_response(s: storage.LLMSettings) -> dict:
    """Schlüssel nie zurückgeben, nur ob einer gesetzt ist."""
    return {"base_url": s.base_url, "model": s.model, "has_api_key": bool(s.api_key),
            "json_mode": s.json_mode, "verify_ssl": s.verify_ssl}


def _merge_llm(body: LLMSettingsIn) -> storage.LLMSettings:
    current = storage.load_llm_settings()
    if body.api_key is not None:
        key = body.api_key.strip()
    else:  # gespeicherten Schlüssel nie an eine andere Adresse schicken
        key = current.api_key if body.base_url == current.base_url else ""
    return storage.LLMSettings(body.base_url, body.model, key, body.json_mode, body.verify_ssl)


@app.get("/api/llm-settings")
def get_llm_settings():
    return _llm_response(storage.load_llm_settings())


@app.put("/api/llm-settings")
def put_llm_settings(body: LLMSettingsIn):
    return _llm_response(storage.save_llm_settings(_merge_llm(body)))


@app.delete("/api/llm-settings")
def reset_llm_settings():
    """Zurück zu den Werten aus der .env."""
    return _llm_response(storage.reset_llm_settings())


@app.post("/api/llm-settings/test")
async def test_llm_settings(body: LLMSettingsIn):
    """Verbindung mit den eingegebenen Werten prüfen, ohne sie zu speichern."""
    return await llm.check(_merge_llm(body))


# ---------- Verarbeitung ----------
@app.post("/api/unzip")
async def unzip(file: UploadFile = File(...)):
    """ZIP-Archiv öffnen und alle unterstützten Unterlagen zurückgeben."""
    try:
        files, skipped = files_from_zip(await read_upload(file), MAX_BYTES)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"files": [{"filename": name, "base64": base64.b64encode(data).decode()} for name, data in files],
            "skipped": skipped}


async def _extract(file: UploadFile, with_comments: bool) -> dict:
    data = await read_upload(file)
    with tracing.observe("extract-text", input={"filename": file.filename, "bytes": len(data)}) as span:
        try:
            extracted = await extractor_client.extract_text(file.filename or "Datei", data)
        except extractor_client.ExtractorError as exc:
            span.update(level="ERROR", status_message=str(exc))
            raise HTTPException(422, str(exc))
        span.update(output={"page_count": extracted["page_count"], "char_count": extracted["char_count"]})
    # PDF-Kommentare (Anmerkungen) zählen nur bei Legal-Kommentaren, sonst gälten sie als Text der Ausschreibung
    comments = extracted.get("comments", []) if with_comments else []
    if not extracted["char_count"] and not comments:
        raise HTTPException(422, "Kein Text gefunden (evtl. eingescanntes Dokument ohne Textebene).")
    return {"page_count": extracted["page_count"], "chunk_chars": config.LLM_CHUNK_CHARS,
            "chunks": chunk(blocks(extracted["sections"] + comments), config.LLM_CHUNK_CHARS)}


@app.post("/api/extract")
async def extract(file: UploadFile = File(...)):
    """Text einer Unterlage auslesen, aufgeteilt in Pakete für die KI."""
    return await _extract(file, with_comments=False)


async def _run(call):
    """KI-Fehler: 502, wenn der Server selbst ausfällt (Abbruch), 422 bei unbrauchbarer Antwort (weitermachen)."""
    try:
        return await call
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise HTTPException(502, llm.error_text(exc))
    except ValueError as exc:
        raise HTTPException(422, llm.error_text(exc))


@app.post("/api/signals")
async def signals(body: SignalRequest):
    """Textstellen für RFI oder RFP in einem Textpaket suchen. Nur wörtlich belegte Zitate kommen zurück."""
    found, rejected = await _run(llm.find_signals(
        body.document, [s.model_dump() for s in body.sections], storage.load_criteria(), storage.load_llm_settings()))
    return {"signals": found, "rejected": rejected}


@app.post("/api/classify")
async def classify(body: ClassifyRequest):
    """Ausschreibung anhand aller gefundenen Textstellen einstufen und begründen."""
    return await _run(llm.classify(
        body.name, [s.model_dump() for s in body.signals], storage.load_criteria(), storage.load_llm_settings()))


@app.post("/api/assign")
async def assign(body: AssignRequest):
    """Absätze eines Textpakets den Teilen der RFx-Anatomie zuordnen."""
    result = await _run(llm.assign(body.document, [s.model_dump() for s in body.sections],
                                   [p.model_dump() for p in body.parts], storage.load_llm_settings()))
    return {"parts": [[body.parts[i].id for i in indices] for indices in result]}


@app.post("/api/part")
async def write_part(body: WriteRequest):
    """Zusammenfassung und Deutung eines Anatomie-Teils mit dessen Prompt erstellen."""
    return await _run(llm.write_part(body.name, body.verdict, body.part.model_dump(),
                                     [p.model_dump() for p in body.passages], storage.load_llm_settings()))


@app.post("/api/part/merge")
async def merge_part(body: MergeRequest):
    return await _run(llm.merge_part(body.name, body.verdict, body.part.model_dump(),
                                     [r.model_dump() for r in body.results], storage.load_llm_settings()))


@app.post("/api/review")
async def review(body: ReviewRequest):
    """Ziffern eines Anatomie-Teils kritisch prüfen, z. B. Pönalen und Haftung in den Vertragsbedingungen."""
    findings, rejected = await _run(llm.review(body.name, body.verdict, body.part.model_dump(),
                                               [p.model_dump() for p in body.passages], storage.load_llm_settings()))
    return {"findings": findings, "rejected": rejected}


# ---------- Frühere Legal-Kommentare ----------
@app.get("/api/legal")
def get_legal():
    return legal.overview()


@app.put("/api/legal/prompt")
def put_legal_prompt(body: Criteria):
    """Leerer Text setzt auf den Standard zurück."""
    legal.save_prompt(body.text)
    return legal.overview()


@app.post("/api/legal/extract")
async def extract_legal(file: UploadFile = File(...)):
    """Text und PDF-Kommentare einer früheren Vertragsprüfung auslesen."""
    return await _extract(file, with_comments=True)


@app.post("/api/legal/points")
async def legal_points(body: SignalRequest):
    """Einwände aus einem Textpaket herauslesen. Speichert nichts."""
    points, rejected = await _run(legal.find_points(body.document, [s.model_dump() for s in body.sections],
                                                    storage.load_llm_settings()))
    return {"points": points, "rejected": rejected}


@app.post("/api/legal/documents")
def post_legal_document(body: LegalDocument):
    legal.add_document(body.organisation, body.name, [p.model_dump(exclude={"organisation", "document"}) for p in body.points])
    return legal.overview()


@app.delete("/api/legal/documents/{document_id}")
def delete_legal_document(document_id: str):
    if not legal.delete_document(document_id):
        raise HTTPException(404, "Dieses Dokument gibt es nicht mehr.")
    return legal.overview()


@app.post("/api/legal/predict")
async def predict_objections(body: PredictRequest):
    """Vorhersagen, bei welchen Ziffern Legal Einspruch erhebt, mit Wegen zur Risikobehandlung."""
    found, rejected = await _run(legal.predict(body.name, body.part.model_dump(), [p.model_dump() for p in body.passages],
                                               [p.model_dump() for p in body.points], legal.load_prompt(), storage.load_llm_settings()))
    return {"predictions": found, "rejected": rejected}


@app.post("/api/questions")
async def ask_questions(body: QuestionRequest):
    """Unklare Themen eines Anatomie-Teils finden und Bieterfragen formulieren."""
    return await _run(llm.ask_questions(body.name, body.verdict, body.part.model_dump(),
                                        [p.model_dump() for p in body.passages], body.known, storage.load_llm_settings()))


@app.post("/api/questions/merge")
async def merge_questions(body: QuestionMergeRequest):
    return await _run(llm.merge_questions(body.name, body.part.model_dump(),
                                          [q.model_dump() for q in body.questions], storage.load_llm_settings()))


@app.post("/api/overview")
async def overview(body: OverviewRequest):
    """Gesamtzusammenfassung und Vorschlag für den Eintrag in spotter-ARC. Legt nichts an."""
    return await _run(llm.overview(body.name, body.verdict, [p.model_dump() for p in body.points],
                                   [p.model_dump() for p in body.passages], storage.load_llm_settings()))


@app.post("/api/spotter", status_code=201)
async def create_spotter_entry(body: SpotterEntry):
    """Eintrag in spotter-ARC anlegen. Die Oberfläche ruft das nur auf, wenn OK gedrückt wurde."""
    try:
        created = await spotter_client.create(body.model_dump(mode="json"))
    except spotter_client.SpotterError as exc:
        raise HTTPException(502, str(exc))
    return {"id": created.get("id"), "url": config.SPOTTER_PUBLIC_URL}


# ---------- Management-Bericht ----------
@app.get("/api/report/prompts")
def get_report_prompts():
    return report.describe()


@app.put("/api/report/prompts")
def put_report_prompts(prompts: dict[str, Annotated[str, Field(max_length=5000)]]):
    """Schlüssel des Bestandteils -> Prompt. Leerer Text setzt diesen Prompt auf den Standard zurück."""
    report.save_prompts(prompts)
    return report.describe()


@app.post("/api/report/collect")
async def collect_analysis(body: AnalysisRequest):
    """Angaben für die inhaltliche oder vertragliche Analyse aus einer Portion Absätze sammeln."""
    return await _run(report.collect(body.name, body.kind, [p.model_dump() for p in body.passages], storage.load_llm_settings()))


@app.post("/api/report/condense")
async def condense_section(body: CondenseRequest):
    """Einen Bestandteil des Berichts mit seinem eigenen Prompt verdichten."""
    if not any(body.key in sections for sections in report.SECTIONS.values()):
        raise HTTPException(404, "Diesen Bestandteil gibt es nicht.")
    return await _run(report.condense(body.name, body.key, [i.model_dump() for i in body.items],
                                      [p.model_dump() for p in body.passages], storage.load_llm_settings()))


@app.post("/api/report")
def preview_report(body: ReportRequest):
    """Bericht als HTML zurückgeben, ohne ihn abzulegen."""
    return HTMLResponse(render(body))


@app.post("/api/reports", status_code=201)
def save_report(body: ReportRequest):
    """Bericht ablegen, damit spotter-ARC darauf verlinken kann. Die Oberfläche ruft das erst nach OK auf."""
    path = f"berichte/{report.save(render(body))}.html"
    return {"path": path, "url": f"{config.PUBLIC_URL}/{path}" if config.PUBLIC_URL else None}


@app.get("/berichte/{report_id}.html")
def get_report(report_id: str):
    file = report.path(report_id)
    if file is None:
        raise HTTPException(404, "Diesen Bericht gibt es nicht.")
    return FileResponse(file, media_type="text/html", headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'",
        "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"})


@app.post("/api/export")
def export(body: ExportRequest):
    """Ausgabedokumente als ZIP: je Anatomie-Teil ein Ordner mit Auswertung und Fragenkatalog."""
    return Response(build_archive(body), media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="rfx-anatomie_{datetime.now():%Y%m%d_%H%M%S}.zip"'})


# ---------- Oberfläche ----------
@app.middleware("http")
async def no_stale_static(request, call_next):
    """Browser soll Oberflächen-Dateien immer neu prüfen, damit nach einem Update kein alter Stand gemischt wird."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
