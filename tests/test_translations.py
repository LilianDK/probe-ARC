"""Eingaben in zwei Sprachen über die API."""
import pytest

from test_app import client

import translations
from storage import settings

ENGLISH = {"X-Language": "en"}
ANSWERS = {"Which award procedure applies here?": "Welches Vergabeverfahren gilt hier?", "Please ask the customer again": "Bitte beim Kunden noch einmal nachfragen",
           "Der Termin ist sehr knapp": "The date is very tight"}


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setattr(translations.worker, "ask", lambda prompt: ANSWERS.get(prompt.split("<text>\n", 2)[-1].rsplit("\n</text>", 1)[0], ""))
    translations.worker.stopped.clear()
    yield
    settings.cover_fields.reset()
    settings.catalog.reset()


@pytest.fixture
def file():
    body = {"title": "Portal", "client": "Stadt", "verdict": "RFP", "content": {}, "contract": {}}
    r = client.post("/api/opportunities", json=body)
    assert r.status_code == 201, r.text
    return f"/api/opportunities/{r.json()['id']}"


def test_eingaben_im_opportunity_file(file):
    client.put(f"{file}/progress", json={"section": "a", "text": "Eintrag", "note": "Please ask the customer again"}, headers=ENGLISH)
    client.put(f"{file}/cover", json={"field": "f1", "text": "Der Termin ist sehr knapp", "edited": True})
    client.put(f"{file}/cover", json={"field": "f2", "text": "Text der KI zum Vergabeverfahren", "edited": False})
    assert client.get(f"{file}/translations").json()["waiting"] == 2
    translations.worker.run_once()
    german, english = client.get(file).json(), client.get(file, headers=ENGLISH).json()
    assert (german["progress"][0]["note"], english["progress"][0]["note"]) == ("Bitte beim Kunden noch einmal nachfragen", "Please ask the customer again")
    assert (german["cover"]["f1"]["text"], english["cover"]["f1"]["text"]) == ("Der Termin ist sehr knapp", "The date is very tight")
    assert english["cover"]["f2"]["text"] == "Text der KI zum Vergabeverfahren"
    log = client.get(f"{file}/translations").json()
    assert log["waiting"] == 0 and {e["source"] for e in log["log"]} == {"de", "en"}
    # Notiz unverändert auf Deutsch gespeichert: keine neue Eingabe
    client.put(f"{file}/progress", json={**german["progress"][0], "status": 50})
    assert client.get(file, headers=ENGLISH).json()["progress"][0]["note"] == "Please ask the customer again"
    assert client.get(f"{file}/translations").json()["waiting"] == 0


def test_die_ki_bekommt_die_frage_im_original(file):
    question = {"id": "q1", "topic": "", "question": "Which award procedure applies here?"}
    client.put("/api/catalog", json=[question], headers=ENGLISH)
    translations.worker.run_once()
    german = client.get("/api/catalog").json()[0]["question"]
    assert german == "Welches Vergabeverfahren gilt hier?"
    assert translations.original_question(german + "\nAntworte in höchstens drei kurzen Sätzen.") == question["question"] + "\nAntworte in höchstens drei kurzen Sätzen."
    # Die Antwort hängt an der Frage, in jeder Sprache
    client.put(f"{file}/answers", json={"field": "q1", "question": german, "text": "offen"})
    for headers in ({}, ENGLISH):
        assert client.get(file, headers=headers).json()["answers"]["q1"]["question"] == client.get("/api/catalog", headers=headers).json()[0]["question"]
