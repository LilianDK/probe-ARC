"""Admin-Anmeldung mit Benutzername und Passwort. Nur der Admin darf Prompts ändern, alle anderen sehen sie.

Benutzername und Passwort stehen in der Konfiguration (im Cluster im Secret). Ohne Passwort kann sich niemand anmelden.
Angemeldete Sitzungen liegen im Speicher, nach einem Neustart der App ist eine neue Anmeldung nötig.
"""
import secrets
import time
from threading import Lock

from fastapi import HTTPException, Request, Response

import config

COOKIE = "probe-arc-admin"
SESSION_SECONDS = 8 * 3600
MAX_FAILURES, WAIT_SECONDS = 5, 60   # so viele Fehlversuche je Zeitraum, bremst das Durchprobieren von Passwörtern

_sessions: dict[str, float] = {}   # Sitzung -> Ablaufzeit
_failures: list[float] = []
_lock = Lock()


def configured() -> bool:
    return bool(config.ADMIN_USER and config.ADMIN_PASSWORD)


def is_admin(request: Request) -> bool:
    return configured() and _sessions.get(request.cookies.get(COOKIE, ""), 0) > time.monotonic()


def _same(a: str, b: str) -> bool:
    return secrets.compare_digest(a.encode(), b.encode())


def login(user: str, password: str, request: Request, response: Response) -> None:
    if not configured():
        raise HTTPException(403, "Es ist noch kein Admin eingerichtet (ADMIN_PASSWORD fehlt in der Konfiguration).")
    now = time.monotonic()
    with _lock:
        _failures[:] = [t for t in _failures if t > now - WAIT_SECONDS]
        if len(_failures) >= MAX_FAILURES:
            raise HTTPException(429, "Zu viele Fehlversuche. Bitte eine Minute warten.")
        if not (_same(user, config.ADMIN_USER) & _same(password, config.ADMIN_PASSWORD)):
            _failures.append(now)
            raise HTTPException(403, "Benutzername oder Passwort ist falsch.")
        _failures.clear()
        for old in [s for s, expires in _sessions.items() if expires <= now]:
            del _sessions[old]
        session = secrets.token_urlsafe(32)
        _sessions[session] = now + SESSION_SECONDS
    https = "https" in (request.url.scheme, request.headers.get("x-forwarded-proto", "").split(",")[0].strip())
    # Ohne path gilt das Cookie nur unter …/api, auch wenn die App hinter einem Unterpfad läuft
    response.set_cookie(COOKIE, session, path=None, httponly=True, samesite="strict", secure=https)


def logout(request: Request, response: Response) -> None:
    _sessions.pop(request.cookies.get(COOKIE, ""), None)
    response.delete_cookie(COOKIE, path=None, httponly=True, samesite="strict")


def admin_only(request: Request) -> None:
    """Als Dependency an jeder Schnittstelle, die Prompts ändert. 401 öffnet in der Oberfläche die Anmeldung."""
    if not is_admin(request):
        raise HTTPException(401, "Nur der Admin darf Prompts ändern. Bitte als Admin anmelden.")
