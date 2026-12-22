"""Prompts ändern darf nur der angemeldete Admin."""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).parents[1] / "app"))

import pytest
from fastapi.testclient import TestClient

import auth
import config
import main

LOGIN = {"user": "chefin", "password": "Geheim-äöü"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_USER", LOGIN["user"])
    monkeypatch.setattr(config, "ADMIN_PASSWORD", LOGIN["password"])
    monkeypatch.setattr(auth, "_sessions", {})
    monkeypatch.setattr(auth, "_failures", [])
    return TestClient(main.app)


def writes(client):
    calls = [("PUT", "/api/criteria", {"text": ""}), ("PUT", "/api/anatomy", client.get("/api/anatomy").json()),
             ("DELETE", "/api/anatomy", None), ("PUT", "/api/legal/prompt", {"text": ""}), ("PUT", "/api/report/prompts", {})]
    return [client.request(method, path, json=body).status_code for method, path, body in calls]


def test_everyone_reads_but_only_admin_writes(client):
    for path in ("/api/criteria", "/api/anatomy", "/api/legal", "/api/report/prompts"):
        assert client.get(path).status_code == 200, path
    assert client.get("/api/me").json() == {"admin": False} and writes(client) == [401] * 5
    assert client.post("/api/login", json=LOGIN).json() == {"admin": True}
    assert client.get("/api/me").json() == {"admin": True} and writes(client) == [200] * 5
    session = client.cookies[auth.COOKIE]
    assert client.post("/api/logout").json() == {"admin": False}
    assert auth.COOKIE not in client.cookies and writes(client) == [401] * 5
    assert not client.get("/api/me", headers={"Cookie": f"{auth.COOKIE}={session}"}).json()["admin"]   # alte Sitzung gilt nicht mehr


def test_all_settings_routes_are_protected():
    """Neue schreibende Schnittstellen für Einstellungen dürfen den Schutz nicht vergessen."""
    routes = [r for m in (main.settings, main.legal, main.reports) for r in m.router.routes]
    open_writes = {(m, r.path) for r in routes for m in r.methods & {"PUT", "PATCH", "DELETE"}
                   if auth.admin_only not in [d.dependency for d in r.dependencies]}
    assert open_writes == {("DELETE", "/api/legal/documents/{document_id}")}


def test_wrong_login_and_too_many_attempts(client):
    wrong = [{**LOGIN, "password": "falsch"}, {**LOGIN, "user": "admin"}, {**LOGIN, "password": ""}, {"user": "", "password": ""}, {**LOGIN, "password": "x"}]
    assert [client.post("/api/login", json=body).status_code for body in wrong] == [403] * 5
    assert client.post("/api/login", json=LOGIN).status_code == 429
    auth._failures[:] = [t - auth.WAIT_SECONDS for t in auth._failures]
    assert client.post("/api/login", json=LOGIN).status_code == 200


def test_without_password_nobody_is_admin(client, monkeypatch):
    client.post("/api/login", json=LOGIN)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "")
    assert writes(client) == [401] * 5
    answer = client.post("/api/login", json={"user": LOGIN["user"], "password": ""})
    assert answer.status_code == 403 and "ADMIN_PASSWORD" in answer.json()["detail"]


def test_session_expires_and_forged_cookie_is_rejected(client):
    assert not client.get("/api/me", headers={"Cookie": f"{auth.COOKIE}=erfunden"}).json()["admin"]
    client.post("/api/login", json=LOGIN)
    for session in auth._sessions:
        auth._sessions[session] -= auth.SESSION_SECONDS + 1
    assert writes(client) == [401] * 5


def test_cookie_is_protected(client):
    plain, https = (client.post("/api/login", json=LOGIN, headers=h).headers["set-cookie"].lower() for h in ({}, {"X-Forwarded-Proto": "https"}))
    assert "httponly" in plain and "samesite=strict" in plain and "path=" not in plain and "secure" not in plain
    assert "secure" in https and LOGIN["password"].lower() not in https
    foreign = client.post("/api/login", json=LOGIN, headers={"Sec-Fetch-Site": "cross-site"})
    assert foreign.status_code == 403 and "set-cookie" not in foreign.headers
