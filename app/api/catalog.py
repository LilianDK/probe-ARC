"""Fragenkatalog des Admins mit den Referenzdokumenten."""
from hashlib import sha256

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

import translations
from api.common import Language, dump, read_upload, require_unique
from catalog import read_catalog
from models.opportunity import Catalog
from passages import blocks
from storage import settings

router = APIRouter(prefix="/api/catalog")


@router.get("")
def get_catalog(lang: Language):
    """Fragen, die der Chat zu jeder Ausschreibung beantwortet. reference_key ändert sich mit dem Text des Referenzdokuments."""
    return translations.setting("catalog", [{**q, "reference_key": _reference_key(q)} for q in settings.catalog.load()], lang)


def _reference_key(question: dict) -> str:
    text = question["reference"] if question["needs_reference"] else ""
    return sha256(text.encode()).hexdigest() if text else ""


@router.get("/{question_id}/reference")
def get_reference(question_id: str):
    """Referenzdokument einer Frage in Absätzen, nummeriert ab 1."""
    text = next((q["reference"] for q in settings.catalog.load() if q["id"] == question_id and q["needs_reference"]), "")
    if not text:
        raise HTTPException(404, "Zu dieser Frage fehlt der Text des Referenzdokuments.")
    return [{"number": i, "document": "Referenzdokument", "location": f"Absatz {i}", "text": b["text"]}
            for i, b in enumerate(blocks([{"label": "", "text": text}]), 1)]


@router.put("")
def put_catalog(questions: Catalog, lang: Language):
    require_unique((q.question for q in questions), (q.id for q in questions), "Jede Frage darf im Katalog nur einmal vorkommen.")
    settings.catalog.save(translations.accept_setting("catalog", dump(questions), lang))
    translations.worker.wake()
    return get_catalog(lang)


@router.post("/read")
async def read_catalog_file(file: UploadFile = File(...)):
    """Fragen aus einer Datei lesen. Speichert nichts, der Admin sieht sie vorher durch."""
    data = await read_upload(file)
    try:
        return await run_in_threadpool(read_catalog, file.filename or "", data)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
