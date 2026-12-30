"""Einstellungen ansehen und ändern: KI-Verbindung, Kriterien, RFx-Anatomie, Felder des Deckblatts, Template des Risikokatalogs und Arbeitsliste."""
from fastapi import APIRouter, HTTPException

import config
import defaults
from api.common import dump, require_unique
from llm import connection
from models.common import TextSetting
from models.connection import LlmConnection
from models.opportunity import CoverField, RiskTemplate
from models.tender import Part
from models.worklist import WorklistSettings
from storage import settings

router = APIRouter(prefix="/api")


def _require_unique(items: list, message: str) -> None:
    require_unique((x.name for x in items), (x.id for x in items), message)


@router.get("/llm")
def get_llm():
    """Verbindung zum Sprachmodell. Der API-Schlüssel wird nie ausgegeben, nur ob es einen gibt."""
    server = connection.current()
    return {"base_url": server.base_url, "model": server.model, "has_key": bool(server.api_key), "custom": server.custom}


@router.put("/llm")
def put_llm(body: LlmConnection):
    connection.save(body.base_url, body.model, body.api_key)
    return get_llm()


@router.delete("/llm")
def reset_llm():
    """Zurück zur Verbindung aus der Konfiguration. Der eingetragene Schlüssel wird gelöscht."""
    settings.reset_llm_connection()
    return get_llm()


@router.get("/criteria")
def get_criteria():
    return {"text": settings.criteria.load(), "default": defaults.CRITERIA}


@router.put("/criteria")
def put_criteria(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.criteria.save(body.text)
    return get_criteria()


@router.get("/anatomy")
def get_anatomy():
    return settings.anatomy.load()


@router.put("/anatomy")
def put_anatomy(parts: list[Part]):
    if not parts:
        raise HTTPException(400, "Mindestens ein Teil muss bleiben.")
    _require_unique(parts, "Die Namen der Teile müssen eindeutig sein.")
    settings.anatomy.save(dump(parts))
    return get_anatomy()


@router.delete("/anatomy")
def reset_anatomy():
    """Zurück zu den Standard-Teilen und -Prompts."""
    settings.anatomy.reset()
    return get_anatomy()


@router.get("/cover")
def get_cover_fields():
    """Felder auf dem Deckblatt der Opportunity Files."""
    return settings.load_cover_fields()


@router.put("/cover")
def put_cover_fields(fields: list[CoverField]):
    _require_unique(fields, "Die Namen der Felder müssen eindeutig sein.")
    settings.cover_fields.save(dump(fields))
    return get_cover_fields()


@router.get("/risk-template")
def get_risk_template():
    """Felder des Risikokatalogs in den Opportunity Files."""
    return {"fields": settings.risk_template.load(), "default": defaults.RISK_TEMPLATE}


@router.put("/risk-template")
def put_risk_template(fields: RiskTemplate):
    """Eine leere Liste setzt auf den Standard zurück. Schon eingetragene Werte bleiben in den Opportunity Files."""
    _require_unique(fields, "Die Namen der Felder im Risikokatalog müssen eindeutig sein.")
    settings.risk_template.save(dump(fields))
    return get_risk_template()


@router.get("/worklist")
def get_worklist():
    """Name und Kategorien der Arbeitsliste im Opportunity File."""
    return {"text": settings.worklist_name.load(), "default": defaults.WORKLIST_NAME, "categories": settings.categories.load(),
            "default_categories": defaults.WORKLIST_CATEGORIES, "statuses": defaults.STATUSES, "chunk_chars": config.LLM_CHUNK_CHARS}


@router.put("/worklist")
def put_worklist(body: WorklistSettings):
    """Ein leerer Name oder keine Kategorien setzen jeweils auf den Standard zurück."""
    categories = body.categories or []
    _require_unique(categories, "Die Namen der Kategorien müssen eindeutig sein.")
    settings.worklist_name.save(" ".join(body.text.split()))
    settings.categories.save(dump(categories))
    return get_worklist()
