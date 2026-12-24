"""Frühere Legal-Kommentare: einlesen, je Organisation verwalten und mit neuen Verträgen abgleichen."""
from fastapi import APIRouter, File, UploadFile

import defaults
from api.common import dump, extract_chunks, run_llm
from llm import legal
from models.common import TextSetting
from models.legal import LegalDocument, PredictRequest
from models.tender import SignalRequest
from storage import legal as store
from storage import settings

router = APIRouter(prefix="/api/legal")


@router.get("")
def get_legal():
    return {"prompt": settings.legal_prompt.load(), "default": defaults.LEGAL_PROMPT, "organisations": store.load_organisations()}


@router.put("/prompt")
def put_prompt(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.legal_prompt.save(body.text)
    return get_legal()


@router.post("/extract")
async def extract(file: UploadFile = File(...)):
    """Text und PDF-Kommentare einer früheren Vertragsprüfung auslesen."""
    return await extract_chunks(file, with_comments=True)


@router.post("/points")
async def find_points(body: SignalRequest):
    """Einwände aus einem Textpaket herauslesen. Speichert nichts."""
    points, rejected = await run_llm(legal.find_points(body.document, dump(body.sections)))
    return {"points": points, "rejected": rejected}


@router.post("/documents")
def post_document(body: LegalDocument):
    store.add_document(body.organisation, body.name, [p.model_dump(exclude={"organisation", "document"}) for p in body.points])
    return get_legal()


@router.delete("/documents/{document_id}")
def delete_document(document_id: str):
    store.delete_document(document_id)
    return get_legal()


@router.post("/predict")
async def predict(body: PredictRequest):
    """Vorhersagen, bei welchen Ziffern Legal Einspruch erhebt, mit Wegen zur Risikobehandlung."""
    found, rejected = await run_llm(legal.predict(body.name, body.part.model_dump(), dump(body.passages), dump(body.points),
                                                  settings.legal_prompt.load()))
    return {"predictions": found, "rejected": rejected}
