"""Kriterien und RFx-Anatomie ansehen und ändern."""
from fastapi import APIRouter, Depends, HTTPException, Request

import defaults
from api.common import dump
from auth import admin_only, why_not_admin
from models import Part, TextSetting
from storage import settings

router = APIRouter(prefix="/api")


@router.get("/me")
def get_me(request: Request):
    """Darf die angemeldete Person Prompts ändern? Die Oberfläche blendet danach die Knöpfe ein."""
    reason = why_not_admin(request)
    return {"admin": reason is None, "reason": reason}


@router.get("/criteria")
def get_criteria():
    return {"text": settings.load_criteria(), "default": defaults.CRITERIA}


@router.put("/criteria", dependencies=[Depends(admin_only)])
def put_criteria(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.save_criteria(body.text)
    return get_criteria()


@router.get("/anatomy")
def get_anatomy():
    return settings.load_anatomy()


@router.put("/anatomy", dependencies=[Depends(admin_only)])
def put_anatomy(parts: list[Part]):
    if not parts:
        raise HTTPException(400, "Mindestens ein Teil muss bleiben.")
    if len({p.name.casefold() for p in parts}) != len(parts) or len({p.id for p in parts}) != len(parts):
        raise HTTPException(400, "Die Namen der Teile müssen eindeutig sein.")
    settings.save_anatomy(dump(parts))
    return get_anatomy()


@router.delete("/anatomy", dependencies=[Depends(admin_only)])
def reset_anatomy():
    """Zurück zu den Standard-Teilen und -Prompts."""
    settings.reset_anatomy()
    return get_anatomy()
