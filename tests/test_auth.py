"""Prompts ändern darf nur der Admin. Keycloak wird durch ein eigenes Schlüsselpaar ersetzt."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).parents[1] / "app"))

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

import auth
import config
import main

ISSUER = "https://keycloak.example/realms/test"
KEY, OTHER_KEY = (rsa.generate_private_key(public_exponent=65537, key_size=2048) for _ in range(2))
ADMIN = {"realm_access": {"roles": ["probe-arc-admin"]}}
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def keycloak(monkeypatch):
    jwk = {**json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key())), "kid": "k1", "use": "sig", "alg": "RS256"}
    monkeypatch.setattr(jwt.PyJWKClient, "fetch_data", lambda self: {"keys": [jwk]})
    for name, value in {"ADMIN_LOGIN": True, "ADMIN_ROLE": "probe-arc-admin", "KEYCLOAK_ISSUER": ISSUER,
                        "KEYCLOAK_JWKS_URL": "", "KEYCLOAK_CLIENT_ID": ""}.items():
        monkeypatch.setattr(config, name, value)
    auth._keys.cache_clear()


def token(key=KEY, algorithm="RS256", **claims):
    return jwt.encode({"iss": ISSUER, "exp": time.time() + 300, "azp": "portal", **claims}, key, algorithm=algorithm, headers={"kid": "k1"})


def is_admin(value, header="X-Forwarded-Access-Token"):
    return client.get("/api/me", headers={header: value}).json()["admin"]


def test_everyone_reads_but_only_admin_writes():
    parts = client.get("/api/anatomy").json()
    writes = [("PUT", "/api/criteria", {"text": ""}), ("PUT", "/api/anatomy", parts), ("DELETE", "/api/anatomy", None),
              ("PUT", "/api/legal/prompt", {"text": ""}), ("PUT", "/api/report/prompts", {})]
    user, admin = ({"X-Forwarded-Access-Token": token(**c)} for c in ({"realm_access": {"roles": ["user"]}}, ADMIN))
    for method, path, body in writes:
        assert client.request(method, path, json=body).status_code == 403, path
        denied = client.request(method, path, json=body, headers=user)
        assert denied.status_code == 403 and "probe-arc-admin" in denied.json()["detail"], path
        assert client.request(method, path, json=body, headers=admin).status_code == 200, path
    for path in ("/api/criteria", "/api/anatomy", "/api/legal", "/api/report/prompts"):
        assert client.get(path, headers=user).status_code == 200, path


def test_all_settings_routes_are_protected():
    """Neue schreibende Schnittstellen für Einstellungen dürfen den Schutz nicht vergessen."""
    routes = [r for m in (main.settings, main.legal, main.reports) for r in m.router.routes]
    open_writes = {(m, r.path) for r in routes for m in r.methods & {"PUT", "PATCH", "DELETE"}
                   if auth.admin_only not in [d.dependency for d in r.dependencies]}
    assert open_writes == {("DELETE", "/api/legal/documents/{document_id}")}


def test_forged_or_expired_tokens_are_rejected():
    assert is_admin(token(**ADMIN))
    assert not is_admin(token(key=OTHER_KEY, **ADMIN))
    assert not is_admin(token(key="x" * 32, algorithm="HS256", **ADMIN))
    assert not is_admin(token(key=None, algorithm="none", **ADMIN))
    assert not is_admin(token(**{**ADMIN, "exp": time.time() - 120}))
    assert not is_admin(token(**{**ADMIN, "iss": "https://keycloak.example/realms/anderer"}))
    assert not is_admin("kein-token")
    assert not is_admin("probe-arc-admin", "X-Forwarded-Groups")


def test_token_headers_and_role_sources(monkeypatch):
    assert is_admin(f"Bearer {token(**ADMIN)}", "Authorization")
    assert is_admin(token(**ADMIN), "X-Auth-Request-Access-Token")
    assert is_admin(token(groups=["/probe-arc-admin"]))
    assert not is_admin(token(groups=["/andere/probe-arc-admin"]))
    by_client = token(resource_access={"portal": {"roles": ["probe-arc-admin"]}})
    assert not is_admin(by_client)
    monkeypatch.setattr(config, "KEYCLOAK_CLIENT_ID", "portal")
    assert is_admin(by_client)
    assert not is_admin(token(**{**ADMIN, "azp": "anderer"}))


def test_missing_setup_locks_and_explains(monkeypatch):
    def offline(self):
        raise jwt.PyJWKClientConnectionError("offline")
    assert "kein Token" in client.get("/api/me").json()["reason"]
    monkeypatch.setattr(jwt.PyJWKClient, "fetch_data", offline)
    answer = client.get("/api/me", headers={"X-Forwarded-Access-Token": token(**ADMIN)}).json()
    assert not answer["admin"] and "nicht erreichbar" in answer["reason"]
    monkeypatch.setattr(config, "KEYCLOAK_ISSUER", "")
    assert "nicht eingerichtet" in client.get("/api/me", headers={"X-Forwarded-Access-Token": token(**ADMIN)}).json()["reason"]
    monkeypatch.setattr(config, "ADMIN_LOGIN", False)
    assert client.get("/api/me").json() == {"admin": True, "reason": None}
