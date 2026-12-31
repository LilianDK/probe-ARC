"""probe-ARC · Einstieg: Schnittstellen und Oberfläche zusammensetzen.

Aufbau:
  api/                 Schnittstellen, je Aufgabe eine Datei
  models/              Datenmodelle der Schnittstellen
  llm/                 Aufgaben für das lokale Sprachmodell
  documents/           Dateien zum Herunterladen: Word, Excel, ZIP und Management-Bericht
  storage/             Dateien im Datenordner
  defaults.py          Standardtexte: Kriterien, Anatomie-Teile und Prompts
  passages.py          Text in Abschnitte teilen, Zitate am Original prüfen
  steering.py          Stellschrauben für den Chat aus der Steering-Datei
  chunks.py            Unterlagen für die Suche in überlappende Chunks schneiden
  search.py            Chunks zu einer Frage suchen
  catalog.py           Fragenkatalog aus Excel, CSV oder Text lesen
  translations.py      Eingaben in zwei Sprachen (Regeln: bilingual.py, Ablage: bilingual_texts.py)
  archive.py           Unterlagen aus ZIP-Archiven holen
  origin.py            Schreibzugriffe fremder Webseiten ablehnen
  extractor_client.py  Aufrufe an den Extractor-Microservice
  static/              Oberfläche (Aussehen: static/css/theme.css)
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import config
import extractor_client
import steering
import tracing
import translations
from api import catalog, chat, checks, legal, opportunities, processing, reports, settings
from llm import client as llm_client
from llm import embeddings, reranker
from origin import is_foreign
from storage.files import NotFound
from storage.settings import remove_old_llm_settings

ROOT = Path(__file__).parent
# Versionsnummer steht in app/VERSION (bei jeder Änderung hochzählen), dazu im Cluster der Image-Tag
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
BUILD = os.getenv("APP_BUILD", "").strip()


@asynccontextmanager
async def lifespan(_: FastAPI):
    remove_old_llm_settings()
    translations.worker.start()
    yield
    translations.worker.stop()
    tracing.flush()


app = FastAPI(title="probe-ARC", version=VERSION, lifespan=lifespan)


@app.middleware("http")
async def no_stale_static(request, call_next):
    """Browser soll Oberflächen-Dateien immer neu prüfen, damit nach einem Update kein alter Stand gemischt wird."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.middleware("http")
async def no_foreign_writes(request, call_next):
    if is_foreign(request.method, request.headers):
        return JSONResponse({"detail": "Dieser Aufruf kam von einer anderen Webseite und wurde abgelehnt."}, 403)
    return await call_next(request)


@app.exception_handler(NotFound)
async def not_found(_, exc: NotFound):
    """Gespeichertes, das jemand anderes inzwischen gelöscht hat."""
    return JSONResponse({"detail": str(exc)}, 404)


@app.get("/healthz")
def healthz():
    """Leichter Lebenszeichen-Check für Kubernetes (prüft weder Extractor noch KI)."""
    return {"status": "ok"}


@app.get("/api/health")
async def health():
    return {"app": "ok", "version": app.version, "build": BUILD, "tracing": tracing.enabled(),
            "extractor": await extractor_client.check(), **await llm_client.check(), "chat": await chat_status()}


async def chat_status() -> dict:
    """Modelle der Suche im Chat und Fehler in der Steering-Datei. "off" = nicht eingestellt."""
    embedding = await llm_client.check_model(config.EMBED_BASE_URL, config.EMBED_MODEL, embeddings.headers()) if embeddings.enabled() else "off"
    rerank = await llm_client.check_model(config.RERANK_BASE_URL, config.RERANK_MODEL, reranker.headers()) if reranker.enabled() else "off"
    return {"embed_model": config.EMBED_MODEL, "embedding": embedding, "rerank_model": config.RERANK_MODEL, "reranker": rerank,
            "steering_problems": steering.values.problems}


for module in (settings, catalog, processing, chat, legal, reports, opportunities, checks):
    app.include_router(module.router)
app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="static")   # zuletzt, fängt alle übrigen Pfade ab
