"""Kriterien, RFx-Anatomie und Felder des Deckblatts ansehen und ändern."""
from fastapi import APIRouter, HTTPException

import defaults
from api.common import dump
from models import CoverField, Part, ShortText, TextSetting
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


@router.get("/worklist")
def get_worklist_name():
    """Wie die Arbeitsliste im Opportunity File heißt."""
    return {"text": settings.load_worklist_name(), "default": defaults.WORKLIST_NAME}


@router.put("/worklist")
def put_worklist_name(body: ShortText):
    """Leerer Text setzt auf den Standard zurück."""
    settings.save_worklist_name(body.text)
    return get_worklist_name()


@router.delete("/anatomy")
def reset_anatomy():
    """Zurück zu den Standard-Teilen und -Prompts."""
    settings.reset_anatomy()
    return get_anatomy()
