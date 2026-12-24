"""Prüfliste der Arbeitsliste mit der KI erstellen. Gespeichert wird sie über api/opportunities.py."""
from fastapi import APIRouter

from api.common import dump, run_llm
from llm import checks
from models.worklist import CheckDescribeRequest, CheckFindRequest

router = APIRouter(prefix="/api/checks")


@router.post("/find")
async def find(body: CheckFindRequest):
    """Stellen in einer Portion Absätze suchen, die je Kategorie zu prüfen sind."""
    return await run_llm(checks.find(body.name, dump(body.categories), dump(body.passages)))


@router.post("/describe")
async def describe(body: CheckDescribeRequest):
    """Ein ganzes Dokument je Kategorie grob beschreiben."""
    return await run_llm(checks.describe(body.name, body.document, dump(body.categories)))
