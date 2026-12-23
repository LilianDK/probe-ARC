"""Opportunity File: Arbeitsgrundlage für das Angebot, je Ausschreibung eine eigene Seite (static/opportunity.html)."""
from fastapi import APIRouter, HTTPException

from defaults import REPORT_SECTIONS
from models import CoverValue, Opportunity, Progress
from storage import opportunities as store

router = APIRouter(prefix="/api/opportunities")
TITLES = {key: title for sections in REPORT_SECTIONS.values() for key, (title, _) in sections.items()}


def _found(result):
    if not result:
        raise HTTPException(404, "Dieses Opportunity File gibt es nicht mehr.")
    return result


def _split(body: Opportunity) -> tuple[dict, dict]:
    data = body.model_dump(mode="json")
    return data, {key: data[key] for key in ("title", "client", "verdict", "deadline")}


@router.get("")
def get_list():
    return store.listing()


@router.post("", status_code=201)
def create(body: Opportunity):
    return {"id": store.create(*_split(body))}


@router.get("/{opportunity_id}")
def get_one(opportunity_id: str):
    return {**_found(store.load(opportunity_id)), "titles": TITLES}


@router.put("/{opportunity_id}")
def replace(opportunity_id: str, body: Opportunity):
    """Auswertung erneuern. Erledigt-Haken und Notizen bleiben erhalten."""
    _found(store.replace(opportunity_id, *_split(body)))
    return {"id": opportunity_id}


@router.put("/{opportunity_id}/progress")
def put_progress(opportunity_id: str, body: Progress):
    _found(store.set_progress(opportunity_id, body.model_dump()))
    return body


@router.get("/{opportunity_id}/cover")
def get_cover(opportunity_id: str):
    return _found(store.load(opportunity_id))["cover"]


@router.put("/{opportunity_id}/cover")
def put_cover(opportunity_id: str, body: CoverValue):
    """Einen Wert auf dem Deckblatt speichern. Befüllte Werte überschreiben nichts, was von Hand eingetragen ist."""
    cover = store.set_cover(opportunity_id, body.model_dump())
    if cover is None:
        _found(None)
    return cover


@router.delete("/{opportunity_id}")
def delete(opportunity_id: str):
    _found(store.delete(opportunity_id))
    return get_list()
