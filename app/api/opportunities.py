"""Opportunity File: Arbeitsgrundlage für das Angebot, je Ausschreibung eine eigene Seite (static/opportunity.html)."""
from fastapi import APIRouter, HTTPException, Response

import translations
from api.common import Language, dump
from defaults import REPORT_TITLES
from documents.worklist_xlsx import build
from models.opportunity import CatalogAnswer, CoverValue, Opportunity, RiskField, RiskValue
from models.worklist import CategoryChoice, CheckItem, CheckResult, Progress, WorklistExport
from storage import settings
from storage.opportunities import file, risks, values, worklist

router = APIRouter(prefix="/api/opportunities")


def _split(body: Opportunity) -> tuple[dict, dict]:
    data = body.model_dump(mode="json")
    return data, {key: data[key] for key in ("title", "client", "verdict", "deadline")}


def _saved(opportunity_id: str, part: str, content, lang: str):
    """Antwort nach dem Speichern, die Übersetzung läuft im Hintergrund an."""
    translations.worker.wake()
    return translations.part(opportunity_id, part, content, lang)


@router.get("")
def get_list(lang: Language):
    return [translations.title(x, lang) for x in file.listing()]


@router.post("", status_code=201)
def create(body: Opportunity):
    return {"id": file.create(*_split(body))}


@router.post("/worklist")
def export_worklist(body: WorklistExport):
    """Arbeitsliste als Excel-Datei."""
    return Response(build(body), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="arbeitsliste.xlsx"'})


@router.get("/{opportunity_id}")
def get_one(opportunity_id: str, lang: Language):
    return {**translations.file(file.load(opportunity_id), lang), "titles": REPORT_TITLES}


@router.get("/{opportunity_id}/translations")
def get_translations(opportunity_id: str):
    """Herkunft der Übersetzungen: Quelle, Übersetzung, Richtung, Zeit, Modell und Version der Anweisung."""
    return translations.of_file(opportunity_id)


@router.put("/{opportunity_id}")
def replace(opportunity_id: str, body: Opportunity):
    """Auswertung erneuern. Status und Notizen bleiben erhalten."""
    file.replace(opportunity_id, *_split(body))
    return {"id": opportunity_id}


@router.put("/{opportunity_id}/progress")
def put_progress(opportunity_id: str, body: Progress, lang: Language):
    body.note = translations.accept(opportunity_id, body.note, lang)
    worklist.set_progress(opportunity_id, body.model_dump(exclude={"remove"}), body.remove)
    translations.worker.wake()
    return body


@router.put("/{opportunity_id}/categories")
def put_category(opportunity_id: str, body: CategoryChoice):
    return worklist.set_category(opportunity_id, body.id, body.selected)


@router.put("/{opportunity_id}/checks")
def put_checks(opportunity_id: str, body: CheckResult, lang: Language):
    """Vorschläge der KI zu einem Dokument speichern."""
    return translations.part(opportunity_id, "checks", worklist.save_checks(opportunity_id, body.document, body.categories, dump(body.items)), lang)


@router.put("/{opportunity_id}/checks/item")
def put_check(opportunity_id: str, body: CheckItem, lang: Language):
    """Beschreibung eines Dokuments oder einer Stelle von Hand ändern."""
    body.text = translations.accept(opportunity_id, body.text.strip(), lang)
    return _saved(opportunity_id, "checks", worklist.edit_check(opportunity_id, body.model_dump()), lang)


@router.get("/{opportunity_id}/cover")
def get_cover(opportunity_id: str, lang: Language):
    return translations.part(opportunity_id, "cover", file.load(opportunity_id)["cover"], lang)


@router.put("/{opportunity_id}/cover")
def put_cover(opportunity_id: str, body: CoverValue, lang: Language):
    """Einen Wert auf dem Deckblatt speichern. Befüllte Werte überschreiben nichts, was von Hand eingetragen ist."""
    if body.edited:
        body.text = translations.accept(opportunity_id, body.text, lang)
    return _saved(opportunity_id, "cover", values.set_cover(opportunity_id, body.field, body.model_dump(exclude={"field"})), lang)


@router.put("/{opportunity_id}/answers")
def put_answer(opportunity_id: str, body: CatalogAnswer, lang: Language):
    """Antwort auf eine Frage des Katalogs speichern. Antworten der KI überschreiben nichts, was von Hand eingetragen ist."""
    if body.edited:
        body.text = translations.accept(opportunity_id, body.text, lang)
    body.question = translations.original_question(body.question)
    return _saved(opportunity_id, "answers", values.set_answer(opportunity_id, body.field, body.model_dump(exclude={"field"})), lang)


@router.post("/{opportunity_id}/risks", status_code=201)
def add_risk(opportunity_id: str):
    """Leeren Eintrag im Risikokatalog anlegen."""
    try:
        return risks.add_risk(opportunity_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.put("/{opportunity_id}/risks/{risk_id}")
def put_risk(opportunity_id: str, risk_id: str, body: RiskValue, lang: Language):
    """Ein Feld speichern. Alle anderen Werte des Eintrags bleiben, auch die zu Feldern, die nicht mehr im Template stehen."""
    field = next((f for f in settings.risk_template.load() if f["id"] == body.field), None)
    if field is None:
        raise HTTPException(400, "Dieses Feld steht nicht mehr im Template. Bitte die Seite neu laden.")
    text = body.text.strip()
    if text and not RiskField(**field).accepts(text):
        raise HTTPException(400, f"Der Wert passt nicht zum Feld „{field['name']}“. Wurde das Template geändert, bitte die Seite neu laden.")
    if field["type"] in ("text", "long"):   # Werte eines Dropdowns, Zahlen und Daten sind in beiden Sprachen gleich
        text = translations.accept(opportunity_id, text, lang)
    risk = risks.set_risk(opportunity_id, risk_id, field["id"], field["name"], text)
    return _saved(opportunity_id, "risks", [risk], lang)[0]


@router.delete("/{opportunity_id}/risks/{risk_id}")
def delete_risk(opportunity_id: str, risk_id: str):
    risks.delete_risk(opportunity_id, risk_id)
    return {"id": risk_id}


@router.delete("/{opportunity_id}")
def delete(opportunity_id: str, lang: Language):
    file.delete(opportunity_id)
    translations.worker.wake()   # löscht auch die Übersetzungen
    return get_list(lang)
