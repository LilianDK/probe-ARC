"""Risikokatalog: Einträge des Teams nach dem Template des Admins."""
from uuid import uuid4

from storage.files import NotFound
from storage.opportunities.folder import changing

MAX_RISKS = 1000
_FILE = "risks.json"
_GONE = "Diesen Eintrag im Risikokatalog gibt es nicht mehr."


def add_risk(opportunity_id: str) -> dict:
    """Leeren Eintrag am Ende anlegen. ValueError, wenn der Katalog voll ist."""
    risk = {"id": uuid4().hex, "values": {}}
    with changing(opportunity_id, _FILE, list) as risks:
        if len(risks) >= MAX_RISKS:
            raise ValueError(f"Ein Risikokatalog hat höchstens {MAX_RISKS} Einträge.")
        risks.append(risk)
    return risk


def set_risk(opportunity_id: str, risk_id: str, field_id: str, field_name: str, text: str) -> dict:
    """Ein Feld speichern und den Eintrag liefern. Der Name des Feldes steht beim Wert, weil der Admin es später entfernen kann."""
    with changing(opportunity_id, _FILE, list, _GONE) as risks:
        risk = _find(risks, risk_id)
        if text:
            risk["values"][field_id] = {"name": field_name, "text": text}
        else:
            risk["values"].pop(field_id, None)
    return risk


def delete_risk(opportunity_id: str, risk_id: str) -> None:
    with changing(opportunity_id, _FILE, list, _GONE) as risks:
        risks.remove(_find(risks, risk_id))


def _find(risks: list[dict], risk_id: str) -> dict:
    risk = next((r for r in risks if r["id"] == risk_id), None)
    if risk is None:
        raise NotFound(_GONE)
    return risk
