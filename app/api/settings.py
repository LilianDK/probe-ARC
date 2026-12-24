"""Kriterien, RFx-Anatomie, Felder des Deckblatts, Fragenkatalog und Template des Risikokatalogs ansehen und ändern."""
from hashlib import sha256

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

import config
import defaults
from api.common import dump, read_upload
from catalog import read_catalog
from models import Catalog, CoverField, Part, RiskTemplate, TextSetting, WorklistSettings
from passages import blocks
from storage import settings

router = APIRouter(prefix="/api")


@router.get("/criteria")
def get_criteria():
    return {"text": settings.load_criteria(), "default": defaults.CRITERIA}


@router.put("/criteria")
def put_criteria(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.save_criteria(body.text)
    return get_criteria()


@router.get("/anatomy")
def get_anatomy():
    return settings.load_anatomy()


@router.put("/anatomy")
def put_anatomy(parts: list[Part]):
    if not parts:
        raise HTTPException(400, "Mindestens ein Teil muss bleiben.")
    if len({p.name.casefold() for p in parts}) != len(parts) or len({p.id for p in parts}) != len(parts):
        raise HTTPException(400, "Die Namen der Teile müssen eindeutig sein.")
    settings.save_anatomy(dump(parts))
    return get_anatomy()


@router.get("/cover")
def get_cover_fields():
    """Felder auf dem Deckblatt der Opportunity Files."""
    return settings.load_cover_fields()


@router.put("/cover")
def put_cover_fields(fields: list[CoverField]):
    if len({f.name.casefold() for f in fields}) != len(fields) or len({f.id for f in fields}) != len(fields):
        raise HTTPException(400, "Die Namen der Felder müssen eindeutig sein.")
    settings.save_cover_fields(dump(fields))
    return get_cover_fields()


@router.get("/catalog")
def get_catalog():
    """Fragen, die der Chat zu jeder Ausschreibung beantwortet. reference_key ändert sich mit dem Text des Referenzdokuments."""
    return [{**q, "reference_key": sha256(q["reference"].encode()).hexdigest() if q["needs_reference"] and q["reference"] else ""}
            for q in settings.load_catalog()]


@router.get("/catalog/{question_id}/reference")
def get_reference(question_id: str):
    """Referenzdokument einer Frage in Absätzen, nummeriert ab 1."""
    text = next((q["reference"] for q in settings.load_catalog() if q["id"] == question_id and q["needs_reference"]), "")
    if not text:
        raise HTTPException(404, "Zu dieser Frage fehlt der Text des Referenzdokuments.")
    return [{"number": i, "document": "Referenzdokument", "location": f"Absatz {i}", "text": b["text"]}
            for i, b in enumerate(blocks([{"label": "", "text": text}]), 1)]


@router.put("/catalog")
def put_catalog(questions: Catalog):
    if len({q.question.casefold() for q in questions}) != len(questions) or len({q.id for q in questions}) != len(questions):
        raise HTTPException(400, "Jede Frage darf im Katalog nur einmal vorkommen.")
    settings.save_catalog(dump(questions))
    return get_catalog()


@router.post("/catalog/read")
async def read_catalog_file(file: UploadFile = File(...)):
    """Fragen aus einer Datei lesen. Speichert nichts, der Admin sieht sie vorher durch."""
    data = await read_upload(file)
    try:
        return await run_in_threadpool(read_catalog, file.filename or "", data)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/risk-template")
def get_risk_template():
    """Felder des Risikokatalogs in den Opportunity Files."""
    return {"fields": settings.load_risk_template(), "default": defaults.RISK_TEMPLATE}


@router.put("/risk-template")
def put_risk_template(fields: RiskTemplate):
    """Eine leere Liste setzt auf den Standard zurück. Schon eingetragene Werte bleiben in den Opportunity Files."""
    if len({f.name.casefold() for f in fields}) != len(fields) or len({f.id for f in fields}) != len(fields):
        raise HTTPException(400, "Die Namen der Felder im Risikokatalog müssen eindeutig sein.")
    settings.save_risk_template(dump(fields))
    return get_risk_template()


@router.get("/worklist")
def get_worklist():
    """Name und Kategorien der Arbeitsliste im Opportunity File."""
    return {"text": settings.load_worklist_name(), "default": defaults.WORKLIST_NAME, "categories": settings.load_categories(),
            "default_categories": defaults.WORKLIST_CATEGORIES, "statuses": defaults.STATUSES, "chunk_chars": config.LLM_CHUNK_CHARS}


@router.put("/worklist")
def put_worklist(body: WorklistSettings):
    """Ein leerer Name oder keine Kategorien setzen jeweils auf den Standard zurück."""
    categories = dump(body.categories or [])
    if len({c["name"].casefold() for c in categories}) != len(categories) or len({c["id"] for c in categories}) != len(categories):
        raise HTTPException(400, "Die Namen der Kategorien müssen eindeutig sein.")
    settings.save_worklist_name(body.text)
    settings.save_categories(categories)
    return get_worklist()


@router.delete("/anatomy")
def reset_anatomy():
    """Zurück zu den Standard-Teilen und -Prompts."""
    settings.reset_anatomy()
    return get_anatomy()
