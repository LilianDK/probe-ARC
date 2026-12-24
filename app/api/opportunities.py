"""Opportunity File: Arbeitsgrundlage für das Angebot, je Ausschreibung eine eigene Seite (static/opportunity.html)."""
from fastapi import APIRouter, HTTPException, Response

from api.common import dump
from defaults import REPORT_TITLES
from documents.worklist_xlsx import build
from models.opportunity import CatalogAnswer, CoverValue, Opportunity, PhaseChoice, RiskField, RiskValue
from models.worklist import CategoryChoice, CheckItem, CheckResult, Progress, WorklistExport
from storage import settings
from storage.opportunities import file, risks, values, worklist

router = APIRouter(prefix="/api/opportunities")


def _split(body: Opportunity) -> tuple[dict, dict]:
    data = body.model_dump(mode="json")
    return data, {key: data[key] for key in ("title", "client", "verdict", "deadline")}


@router.get("")
def get_list():
    return file.listing()


@router.post("", status_code=201)
def create(body: Opportunity):
    return {"id": file.create(*_split(body))}


@router.post("/worklist")
def export_worklist(body: WorklistExport):
    """Arbeitsliste als Excel-Datei."""
    return Response(build(body), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="arbeitsliste.xlsx"'})


@router.get("/{opportunity_id}")
def get_one(opportunity_id: str):
    return {**file.load(opportunity_id), "titles": REPORT_TITLES}


@router.put("/{opportunity_id}")
def replace(opportunity_id: str, body: Opportunity):
    """Auswertung erneuern. Status und Notizen bleiben erhalten."""
    file.replace(opportunity_id, *_split(body))
    return {"id": opportunity_id}


@router.put("/{opportunity_id}/progress")
def put_progress(opportunity_id: str, body: Progress):
    worklist.set_progress(opportunity_id, body.model_dump(exclude={"remove"}), body.remove)
    return body


@router.put("/{opportunity_id}/categories")
def put_category(opportunity_id: str, body: CategoryChoice):
    return worklist.set_category(opportunity_id, body.id, body.selected)


@router.put("/{opportunity_id}/checks")
def put_checks(opportunity_id: str, body: CheckResult):
    """Vorschläge der KI zu einem Dokument speichern."""
    return worklist.save_checks(opportunity_id, body.document, body.categories, dump(body.items))


@router.put("/{opportunity_id}/checks/item")
def put_check(opportunity_id: str, body: CheckItem):
    """Beschreibung eines Dokuments oder einer Stelle von Hand ändern."""
    return worklist.edit_check(opportunity_id, body.model_dump())


@router.get("/{opportunity_id}/cover")
def get_cover(opportunity_id: str):
    return file.load(opportunity_id)["cover"]


@router.put("/{opportunity_id}/cover")
def put_cover(opportunity_id: str, body: CoverValue):
    """Einen Wert auf dem Deckblatt speichern. Befüllte Werte überschreiben nichts, was von Hand eingetragen ist."""
    return values.set_cover(opportunity_id, body.field, body.model_dump(exclude={"field"}))


@router.put("/{opportunity_id}/answers")
def put_answer(opportunity_id: str, body: CatalogAnswer):
    """Antwort auf eine Frage des Katalogs speichern. Antworten der KI überschreiben nichts, was von Hand eingetragen ist."""
    return values.set_answer(opportunity_id, body.field, body.model_dump(exclude={"field"}))


@router.put("/{opportunity_id}/phase")
def put_phase(opportunity_id: str, body: PhaseChoice):
    """RFI oder RFP für den Fragenkatalog wählen."""
    return values.set_phase(opportunity_id, body.phase)


@router.post("/{opportunity_id}/risks", status_code=201)
def add_risk(opportunity_id: str):
    """Leeren Eintrag im Risikokatalog anlegen."""
    try:
        return risks.add_risk(opportunity_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.put("/{opportunity_id}/risks/{risk_id}")
def put_risk(opportunity_id: str, risk_id: str, body: RiskValue):
    """Ein Feld speichern. Alle anderen Werte des Eintrags bleiben, auch die zu Feldern, die nicht mehr im Template stehen."""
    field = next((f for f in settings.risk_template.load() if f["id"] == body.field), None)
    if field is None:
        raise HTTPException(400, "Dieses Feld steht nicht mehr im Template. Bitte die Seite neu laden.")
    text = body.text.strip()
    if text and not RiskField(**field).accepts(text):
        raise HTTPException(400, f"Der Wert passt nicht zum Feld „{field['name']}“. Wurde das Template geändert, bitte die Seite neu laden.")
    return risks.set_risk(opportunity_id, risk_id, field["id"], field["name"], text)


@router.delete("/{opportunity_id}/risks/{risk_id}")
def delete_risk(opportunity_id: str, risk_id: str):
    risks.delete_risk(opportunity_id, risk_id)
    return {"id": risk_id}


@router.delete("/{opportunity_id}")
def delete(opportunity_id: str):
    file.delete(opportunity_id)
    return get_list()
