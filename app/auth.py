"""Wer darf Prompts ändern? Die Anmeldung macht das Portal vor der App, hier wird nur das Token von Keycloak geprüft.

Das Portal reicht das Access Token in einem Header weiter. Gezählt wird es nur mit gültiger Signatur von Keycloak,
deshalb nützt es nichts, sich Name oder Rolle selbst in einen Header zu schreiben.
Fehlt etwas in der Konfiguration, darf niemand ändern.
"""
import json
from functools import lru_cache

import jwt
from fastapi import HTTPException, Request

import config

# In dieser Reihenfolge: oauth2-proxy (zwei Schreibweisen), danach Portale, die Authorization weiterreichen
HEADERS = ("X-Forwarded-Access-Token", "X-Auth-Request-Access-Token", "Authorization")
ALGORITHMS = ["RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512"]


@lru_cache(maxsize=1)
def _keys(url: str) -> jwt.PyJWKClient:
    """Öffentliche Schlüssel von Keycloak, werden zwischengespeichert."""
    return jwt.PyJWKClient(url, timeout=5)


def _tokens(request: Request) -> list[str]:
    found = (request.headers.get(name, "").strip() for name in HEADERS)
    return [t[7:].strip() if t[:7].lower() == "bearer " else t for t in found if t and not t.lower().startswith("basic ")]


def _claims(token: str) -> dict:
    url = config.KEYCLOAK_JWKS_URL or f"{config.KEYCLOAK_ISSUER}/protocol/openid-connect/certs"
    claims = jwt.decode(token, _keys(url).get_signing_key_from_jwt(token).key, algorithms=ALGORITHMS, issuer=config.KEYCLOAK_ISSUER,
                        leeway=30, options={"require": ["exp", "iss"], "verify_aud": False})
    if config.KEYCLOAK_CLIENT_ID:   # Token muss für den Client des Portals ausgestellt sein
        audience = claims.get("aud") or []
        audience = [audience] if isinstance(audience, str) else audience
        if config.KEYCLOAK_CLIENT_ID not in [claims.get("azp"), *audience]:
            raise jwt.InvalidAudienceError("Token gehört zu einem anderen Client")
    return claims


def _roles(claims: dict) -> set[str]:
    """Realm-Rollen, Rollen des eingetragenen Clients und Gruppen der obersten Ebene."""
    client = (claims.get("resource_access") or {}).get(config.KEYCLOAK_CLIENT_ID) or {}
    return {*((claims.get("realm_access") or {}).get("roles") or []), *(client.get("roles") or []),
            *(group.removeprefix("/") for group in claims.get("groups") or [])}


def why_not_admin(request: Request) -> str | None:
    """None, wenn die angemeldete Person Prompts ändern darf, sonst der Grund."""
    if not config.ADMIN_LOGIN:
        return None
    if not config.KEYCLOAK_ISSUER:
        return "Die Verbindung zu Keycloak ist noch nicht eingerichtet (KEYCLOAK_ISSUER)."
    tokens = _tokens(request)
    if not tokens:
        return "Das Anmeldeportal gibt kein Token von Keycloak an die App weiter."
    reason = ""
    for token in tokens:
        try:
            if config.ADMIN_ROLE in _roles(_claims(token)):
                return None
            reason = f"Ihnen fehlt die Rolle „{config.ADMIN_ROLE}“."
        except jwt.PyJWKClientConnectionError as exc:
            print(f"Schlüssel von Keycloak nicht abrufbar: {exc}", flush=True)
            reason = reason or "Keycloak ist für die App nicht erreichbar."
        except (jwt.PyJWTError, json.JSONDecodeError) as exc:
            print(f"Token abgelehnt: {type(exc).__name__}: {exc}", flush=True)
            reason = reason or "Die Anmeldung ist abgelaufen oder ungültig. Bitte die Seite neu laden."
    return reason


def admin_only(request: Request) -> None:
    """Als Dependency an jeder Schnittstelle, die Prompts ändert."""
    reason = why_not_admin(request)
    if reason:
        raise HTTPException(403, f"Nur der Admin darf Prompts ändern. {reason}")
