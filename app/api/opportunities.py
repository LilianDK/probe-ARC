"""Opportunity File: Arbeitsgrundlage für das Angebot, je Ausschreibung eine eigene Seite (static/opportunity.html)."""
from fastapi import APIRouter, HTTPException, Response

from defaults import REPORT_SECTIONS
from models import CatalogAnswer, CategoryChoice, CheckItem, CheckResult, CoverValue, Opportunity, Progress, WorklistExport
from storage import opportunities as store
from worklist_xlsx import build

router = APIRouter(prefix="/api/opportunities")
TITLES = {key: title for sections in REPORT_SECTIONS.values() for key, (title, _) in sections.items()}


def _exists(result):
    if result is None:
        raise HTTPException(404, "Dieses Opportunity File gibt es nicht mehr.")
    return result


def _found(result):
    return _exists(result or None)


def _split(body: Opportunity) -> tuple[dict, dict]:
    data = body.model_dump(mode="json")
    return data, {key: data[key] for key in ("title", "client", "verdict", "deadline")}


@router.get("")
def get_list():
    return store.listing()


@router.post("", status_code=201)
def create(body: Opportunity):
    return {"id": store.create(*_split(body))}


@router.post("/worklist")
def export_worklist(body: WorklistExport):
    """Arbeitsliste als Excel-Datei."""
    return Response(build(body), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="arbeitsliste.xlsx"'})


@router.get("/{opportunity_id}")
def get_one(opportunity_id: str):
    return {**_found(store.load(opportunity_id)), "titles": TITLES}


@router.put("/{opportunity_id}")
def replace(opportunity_id: str, body: Opportunity):
    """Auswertung erneuern. Status und Notizen bleiben erhalten."""
    _found(store.replace(opportunity_id, *_split(body)))
    return {"id": opportunity_id}


@router.put("/{opportunity_id}/progress")
def put_progress(opportunity_id: str, body: Progress):
    _found(store.set_progress(opportunity_id, body.model_dump()))
    return body


@router.put("/{opportunity_id}/categories")
def put_category(opportunity_id: str, body: CategoryChoice):
    return _exists(store.set_category(opportunity_id, body.id, body.selected))


@router.put("/{opportunity_id}/checks")
def put_checks(opportunity_id: str, body: CheckResult):
    """Vorschläge der KI zu einem Dokument speichern."""
    return _exists(store.save_checks(opportunity_id, body.document, body.categories, [x.model_dump() for x in body.items]))


@router.put("/{opportunity_id}/checks/item")
def put_check(opportunity_id: str, body: CheckItem):
    """Beschreibung eines Dokuments oder einer Stelle von Hand ändern."""
    return _exists(store.edit_check(opportunity_id, body.model_dump()))


@router.get("/{opportunity_id}/cover")
def get_cover(opportunity_id: str):
    return _found(store.load(opportunity_id))["cover"]


@router.put("/{opportunity_id}/cover")
def put_cover(opportunity_id: str, body: CoverValue):
    """Einen Wert auf dem Deckblatt speichern. Befüllte Werte überschreiben nichts, was von Hand eingetragen ist."""
    return _exists(store.set_cover(opportunity_id, body.model_dump()))


@router.put("/{opportunity_id}/answers")
def put_answer(opportunity_id: str, body: CatalogAnswer):
    """Antwort auf eine Frage des Katalogs speichern. Antworten der KI überschreiben nichts, was von Hand eingetragen ist."""
    return _exists(store.set_answer(opportunity_id, body.model_dump()))


@router.delete("/{opportunity_id}")
def delete(opportunity_id: str):
    _found(store.delete(opportunity_id))
    return get_list()
