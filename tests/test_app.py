"""Tests ohne echtes LLM: python -m pytest tests"""
import asyncio
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).parents[1] / "app"))

import httpx
import pytest
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

import config
import defaults
import main
import spotter_client
from archive import files_from_zip
from llm import client as llm_client
from passages import blocks, chunk, locate
from storage import settings

client = TestClient(main.app)
SECTIONS = [{"label": "Seite 1", "text": "Die Anfrage ist unver-\nbindlich und dient „nur“ der Information."},
            {"label": "Seite 2", "text": "Ein Zuschlag wird nicht erteilt."}]


def fake(monkeypatch, *answers):
    queue = list(answers)

    async def ask(*_):
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
    monkeypatch.setattr(llm_client, "ask", ask)


def test_locate_returns_original_text_and_page():
    hit = locate('die Anfrage ist unverbindlich und dient "nur" der', SECTIONS)
    assert hit == {"quote": "Die Anfrage ist unver- bindlich und dient „nur“ der", "location": "Seite 1"}
    assert locate("der Information. Ein Zuschlag wird", SECTIONS)["location"] == "Seite 1 bis Seite 2"


def test_locate_rejects_invented_or_tiny_quotes():
    assert locate("Ein Zuschlag wird garantiert erteilt.", SECTIONS) is None
    assert locate("Zuschlag", SECTIONS) is None


def test_blocks_lose_no_text():
    text = "1 Allgemeines\nText A.\n2.1 Fristen\n" + "Ein langer Satz mit Inhalt. " * 200
    items = blocks([{"label": "Seite 1", "text": text}])
    assert "".join("".join(b["text"].split()) for b in items) == "".join(text.split())
    assert items[1]["text"].startswith("2.1 Fristen")
    assert sum(len(c) for c in chunk(items, 2000)) == len(items)


def test_invented_quotes_are_dropped(monkeypatch):
    fake(monkeypatch, {"signale": [
        {"zitat": "Ein Zuschlag wird nicht erteilt.", "richtung": "RFI", "stark": True, "grund": "kein Auftrag"},
        {"zitat": "Das steht nirgends im Dokument.", "richtung": "RFP", "stark": True, "grund": "x"}]})
    r = client.post("/api/signals", json={"document": "a.pdf", "sections": SECTIONS}).json()
    assert r["rejected"] == 1
    assert [(s["document"], s["location"], s["direction"]) for s in r["signals"]] == [("a.pdf", "Seite 2", "RFI")]


def test_classify_removes_unknown_references(monkeypatch):
    fake(monkeypatch, {"einstufung": "RFP", "begruendung": "Weil [1] und [7].", "belege": [7]})
    s = {"document": "a", "direction": "RFI", "reason": "r", "quote": "Zitat"}
    r = client.post("/api/classify", json={"name": "A", "signals": [s]}).json()
    assert r["reasoning"] == "Weil [1] und." and r["evidence"][0]["key"]
    assert "Mehrheit" in r["note"]


def test_classify_without_evidence_needs_no_llm(monkeypatch):
    fake(monkeypatch)
    assert client.post("/api/classify", json={"name": "A", "signals": []}).json()["verdict"] == "unklar"


def test_assign_and_part_ignore_unknown_numbers(monkeypatch):
    parts = client.get("/api/anatomy").json()
    fake(monkeypatch, {"zuordnung": [{"absatz": 1, "teile": [3, 99, 3]}, {"absatz": 9, "teile": [1]}]},
         {"zusammenfassung": [{"text": "A", "quellen": [5, 6]}], "deutung": [{"text": "B", "quellen": []}]})
    r = client.post("/api/assign", json={"document": "a", "sections": SECTIONS, "parts": parts}).json()
    assert r["parts"] == [["vertrag"], []]
    r = client.post("/api/part", json={"name": "A", "verdict": "RFP", "part": parts[0],
                                       "passages": [{"number": 5, "document": "a", "text": "t"}]}).json()
    assert r == {"summary": [{"text": "A", "sources": [5]}], "interpretation": [{"text": "B", "sources": []}]}


def test_questions_keep_only_known_sources(monkeypatch):
    part = client.get("/api/anatomy").json()[0]
    assert part["question_prompt"]
    fake(monkeypatch, {"fragen": [{"thema": "Frist", "unklar": "u", "frage": "Gilt die Frist?", "quellen": [5, 77]},
                                  {"thema": "leer", "unklar": "", "frage": " ", "quellen": []}]}, {"fragen": []})
    body = {"name": "A", "verdict": "RFP", "part": part, "passages": [{"number": 5, "document": "a", "text": "t"}], "known": ["x"]}
    assert client.post("/api/questions", json=body).json() == [
        {"topic": "Frist", "issue": "u", "question": "Gilt die Frist?", "sources": [5]}]
    assert client.post("/api/questions", json=body).json() == []


def test_review_needs_real_quote_and_clause(monkeypatch):
    parts = {p["id"]: p for p in client.get("/api/anatomy").json()}
    assert "Pönalen" in parts["vertrag"]["review_prompt"] and not parts["preise"].get("review_prompt")
    text = "7.2 Vertragsstrafe\nJe Tag Verzug sind 0,5 Prozent der Auftragssumme fällig."
    base = {"thema": "Pönale", "risiko": "hoch", "problem": "Keine Obergrenze.", "massnahmen": [{"art": "vermindern", "text": "Obergrenze"}], "quellen": [8]}
    fake(monkeypatch, {"befunde": [{**base, "ziffer": "7.2", "zitat": "Je Tag Verzug sind 0,5 Prozent"},
                                   {**base, "ziffer": "§ 5", "zitat": "Je Tag Verzug sind 0,5 Prozent"},
                                   {**base, "ziffer": "7.2", "zitat": "Die Haftung ist völlig unbegrenzt."}]})
    r = client.post("/api/review", json={"name": "A", "verdict": "RFP", "part": parts["vertrag"], "passages": [
        {"number": 8, "document": "a", "text": "Etwas ganz anderes."}, {"number": 9, "document": "a", "text": text}]}).json()
    assert r["rejected"] == 1
    assert [(f["clause"], f["risk"], f["sources"]) for f in r["findings"]] == [("7.2", "hoch", [9]), ("", "hoch", [9])]


def test_legal_comments_are_stored_per_organisation(monkeypatch):
    fake(monkeypatch, {"einwaende": [{"thema": "Pönale", "einwand": "ohne Obergrenze", "position": "5 Prozent", "zitat": "Ein Zuschlag wird nicht erteilt."},
                                     {"thema": "x", "einwand": "erfunden", "position": None, "zitat": "Das steht nirgends im Dokument."}]})
    r = client.post("/api/legal/points", json={"document": "alt.pdf", "sections": SECTIONS}).json()
    assert r["rejected"] == 1 and r["points"][0]["location"] == "Seite 2"
    for _ in range(2):   # gleicher Name ersetzt
        state = client.post("/api/legal/documents", json={"organisation": "Org A", "name": "alt.pdf", "points": r["points"]}).json()
    assert [(o["name"], len(o["documents"])) for o in state["organisations"]] == [("Org A", 1)]
    document_id = state["organisations"][0]["documents"][0]["id"]
    assert client.delete(f"/api/legal/documents/{document_id}").json()["organisations"] == []
    assert client.delete(f"/api/legal/documents/{document_id}").status_code == 404


def test_predictions_need_quote_and_precedent(monkeypatch):
    part = client.get("/api/anatomy").json()[2]
    base = {"ziffer": "7.2", "thema": "Pönale", "wahrscheinlichkeit": "hoch", "einwand": "E", "risiko": "R", "quellen": [9],
            "massnahmen": [{"art": "vermindern", "text": "M"}, {"art": "zaubern", "text": "N"}], "zitat": "Strafe von 0,5 Prozent je Tag"}
    fake(monkeypatch, {"vorhersagen": [{**base, "fruehere": [1, 7]}, {**base, "fruehere": [7]}, {**base, "fruehere": [1], "zitat": "frei erfundener Satz"}]})
    r = client.post("/api/legal/predict", json={"name": "A", "part": part, "points": [{"objection": "alt", "organisation": "Org A", "document": "alt.pdf"}],
                    "passages": [{"number": 9, "document": "a", "text": "7.2 Strafe von 0,5 Prozent je Tag"}]}).json()
    assert r["rejected"] == 2 and len(r["predictions"]) == 1
    p = r["predictions"][0]
    assert p["clause"] == "7.2" and p["precedents"][0]["organisation"] == "Org A"
    assert p["measures"] == [{"kind": "vermindern", "text": "M"}, {"kind": "", "text": "N"}]


def test_legal_prompt_can_be_changed_and_reset():
    assert client.put("/api/legal/prompt", json={"text": "Neu"}).json()["prompt"] == "Neu"
    r = client.put("/api/legal/prompt", json={"text": " "}).json()
    assert r["prompt"] == r["default"]


def report_body(**extra):
    item = {"label": "40 %", "text": "Preis <script>alert(1)</script>", "sources": [4]}
    return {"title": "Titel <b>", "verdict": "RFP", "deadline": "2027-03-12", "content": {"kriterien": [item]},
            "contract": {"kuendigung": [{"label": "Laufzeit", "text": "48 Monate"}], "ungewoehnlich": [{"label": "7.2", "text": "P", "sources": [4]}]},
            "clauses": [{"clause": "7.2", "risk": "hoch", "issue": "P", "quote": "Z", "legal": True, "sources": [4]}],
            "passages": [{"number": 4, "document": "a.pdf", "location": "Seite 9", "text": "Originalstelle"},
                         {"number": 5, "document": "a.pdf", "text": "Unbenutzt"}], **extra}


def test_report_escapes_text_and_lists_used_sources():
    html = client.post("/api/report", json=report_body()).text
    assert "Preis &lt;script&gt;" in html and "Titel &lt;b&gt;" in html and "<script>alert" not in html
    assert "a.pdf, Seite 9" in html and "Originalstelle" in html and "Unbenutzt" not in html
    assert "12.03.2027" in html and 'width:40%' in html and "ohne Quelle" in html
    assert "risk hoch" in html and "Legal hat Vergleichbares" in html
    assert "http://" not in html and "https://" not in html


def test_saved_report_is_reachable_only_by_its_id(monkeypatch):
    r = client.post("/api/reports", json=report_body()).json()
    page = client.get("/" + r["path"])
    assert page.status_code == 200 and "default-src 'none'" in page.headers["content-security-policy"] and r["url"] is None
    assert client.get("/berichte/" + "0" * 32 + ".html").status_code == 404
    assert client.get("/berichte/..%2Fllm.html").status_code == 404
    monkeypatch.setattr(config, "PUBLIC_URL", "http://probe")
    assert client.post("/api/reports", json=report_body()).json()["url"].startswith("http://probe/berichte/")


def test_opportunity_file_is_kept_with_its_progress():
    body = {**report_body(), "documents": ["a.pdf"], "details": {"muss": [{"text": "Muss A", "sources": [4]}]},
            "parts": [{"id": "vertrag", "name": "Vertrag", "summary": [{"text": "S", "sources": [4]}]}]}
    path = "/api/opportunities/" + client.post("/api/opportunities", json=body).json()["id"]
    assert client.get("/api/opportunities").json()[0]["title"] == "Titel <b>"
    entry = {"section": "muss", "text": "Muss A", "status": 50, "note": "Kim", "category": "vertrag"}
    for status in (0, 50):
        assert client.put(path + "/progress", json={**entry, "status": status}).status_code == 200
    assert client.put(path + "/progress", json={**entry, "status": 60}).status_code == 422
    # Eine neue Auswertung ersetzt die Angaben, nicht die Notizen
    assert client.put(path, json={**body, "client": "Stadt"}).status_code == 200
    file = client.get(path).json()
    assert file["data"]["client"] == "Stadt" and file["data"]["passages"][0]["text"] == "Originalstelle"
    assert file["progress"] == [entry] and file["titles"]["muss"] == "Muss-Anforderungen"
    client.put(path + "/progress", json={"section": "muss", "text": "Muss A"})
    assert client.get(path).json()["progress"] == []
    assert client.delete(path).json() == []
    assert [client.get(path).status_code, client.put(path, json=body).status_code, client.put(path + "/progress", json=entry).status_code,
            client.delete(path).status_code] == [404] * 4
    assert client.get("/api/opportunities/..%2Freports").status_code == 404


def test_cover_fields_without_column_alternate_between_left_and_right():
    settings.cover_fields.save([{"id": f"f{i}", "name": "Feld", "question": "Was?"} for i in range(3)])
    assert [f["column"] for f in client.get("/api/cover").json()] == [1, 2, 1]
    settings.cover_fields.save([])


def test_cover_fields_are_created_by_the_admin_and_keep_manual_values():
    assert client.get("/api/cover").json() == []
    fields = [{"id": "f1", "name": "Vergabeart", "question": "Welches Verfahren?", "column": 3}]
    assert client.put("/api/cover", json=fields).json() == fields
    assert client.put("/api/cover", json=fields * 2).status_code == 400
    assert client.put("/api/cover", json=[{**fields[0], "question": " "}]).status_code == 422
    assert client.put("/api/cover", json=[{**fields[0], "column": 4}]).status_code == 422
    path = "/api/opportunities/" + client.post("/api/opportunities", json=report_body()).json()["id"]
    cover = path + "/cover"
    assert client.get(cover).json() == {}

    def put(field="f1", **value):
        return client.put(cover, json={"field": field, **value}).json().get(field)
    assert put(text="offen", sources=[4]) == {"text": "offen", "sources": [4], "edited": False}
    assert put(text="") == {"text": "", "sources": [], "edited": False}    # gefragt, nichts gefunden
    by_hand = {"text": "nicht offen", "sources": [], "edited": True}
    assert put(**by_hand) == by_hand and put(text="offen", sources=[4]) == by_hand
    assert put(text="", edited=True) is None                               # von Hand geleert: wieder frei
    put("title", text="Eigener Titel", edited=True)
    client.put(path, json=report_body())
    assert client.get("/api/opportunities").json()[0]["title"] == "Eigener Titel"
    client.delete(path)
    assert client.get(cover).status_code == client.put(cover, json={"field": "f1"}).status_code == 404
    client.put("/api/cover", json=[])


def test_worklist_name_and_categories_can_be_changed_and_reset():
    default = client.get("/api/worklist").json()
    assert len(default["categories"]) == 10 and [c["name"] for c in default["categories"] if not c["preset"]] == ["Partnereinbindung"]
    kinds = {f"kind:{key}" for sections in defaults.REPORT_SECTIONS.values() for key in sections}
    assert {x for c in default["categories"] for x in c["sources"]} <= {p["id"] for p in defaults.PARTS} | kinds | {"rest"}
    own = [{"id": "vertragliches", "name": "Recht", "description": "Klauseln", "preset": True, "sources": ["vertrag"], "task": "Klauseln", "entry": ""},
           {"id": "kat-1", "name": "Vertrieb", "description": "", "preset": False, "sources": [], "task": "", "entry": "Kontakt"}]
    r = client.put("/api/worklist", json={"text": " Bid  Plan ", "categories": own}).json()
    assert r["text"] == "Bid Plan" and r["categories"] == own
    assert client.put("/api/worklist", json={"categories": own + [{"id": "x", "name": "recht"}]}).status_code == 400
    assert client.put("/api/worklist", json={"categories": [{"id": "x", "name": " "}]}).status_code == 422
    assert client.put("/api/worklist", json={"text": " "}).json() == default


def test_categories_and_own_entries_are_kept_per_opportunity():
    paths = ["/api/opportunities/" + client.post("/api/opportunities", json=report_body()).json()["id"] for _ in range(2)]
    client.put(paths[0] + "/categories", json={"id": "partner", "selected": True})
    assert client.put(paths[0] + "/categories", json={"id": "profile", "selected": False}).json() == {"partner": True, "profile": False}
    own = {"section": "eigen:partner", "text": "Musterfirma"}
    client.put(paths[0] + "/progress", json=own)
    client.put(paths[0], json=report_body())   # neue Auswertung
    first, second = (client.get(p).json() for p in paths)
    assert first["categories"] == {"partner": True, "profile": False} and [x["text"] for x in first["progress"]] == ["Musterfirma"]
    assert second["categories"] == {} and second["progress"] == []
    client.put(paths[0] + "/progress", json={**own, "remove": True})
    assert client.get(paths[0]).json()["progress"] == []
    for p in paths:
        client.delete(p)
    assert client.put(paths[0] + "/categories", json={"id": "x", "selected": True}).status_code == 404


def test_ticks_from_version_0_6_count_as_done():
    opportunity_id = client.post("/api/opportunities", json=report_body()).json()["id"]
    old = [{"section": "muss", "text": "A", "done": True, "note": ""}, {"section": "fragen", "text": "B", "done": False, "note": "Kim"}]
    (Path(config.DATA_DIR) / "opportunities" / opportunity_id / "progress.json").write_text(json.dumps(old), encoding="utf-8")
    progress = client.get(f"/api/opportunities/{opportunity_id}").json()["progress"]
    assert [(x["text"], x["status"], x["note"], x["category"]) for x in progress] == [("A", 100, "", ""), ("B", 0, "Kim", "")]
    client.delete(f"/api/opportunities/{opportunity_id}")


def test_checks_keep_only_known_categories_and_sources(monkeypatch):
    fake(monkeypatch, {"stellen": [{"kategorie": 1, "beschreibung": "AVV prüfen", "quellen": [4, 99]}, {"kategorie": 1, "beschreibung": "ohne Quelle", "quellen": [99]},
                                   {"kategorie": 7, "beschreibung": "unbekannt", "quellen": [4]}, {"kategorie": 1, "beschreibung": " ", "quellen": [4]}]},
         {"dokument": [{"kategorie": 1, "beschreibung": "Vertrag prüfen"}, {"kategorie": 0, "beschreibung": "unbekannt"}]}, {"falsch": 1})
    category = {"id": "datenschutz", "name": "Datenschutz", "task": "AVV"}
    body = {"name": "A", "categories": [category], "passages": [{"number": 4, "document": "a.txt", "text": "Eine AVV ist zu schließen."}]}
    assert client.post("/api/checks/find", json=body).json() == [{"category": "datenschutz", "text": "AVV prüfen", "sources": [4]}]
    whole = {"name": "A", "document": "a.txt", "categories": [{"id": "datenschutz", "name": "Datenschutz", "texts": ["AVV", "TOM"]}]}
    assert client.post("/api/checks/describe", json=whole).json() == {"datenschutz": "Vertrag prüfen"}
    assert client.post("/api/checks/find", json=body).status_code == 422


def test_new_checks_replace_only_untouched_suggestions():
    path = "/api/opportunities/" + client.post("/api/opportunities", json=report_body()).json()["id"]
    item = lambda location, text, category="recht", **extra: {"category": category, "document": "a.pdf", "location": location, "text": text, "sources": [1], **extra}
    fill = lambda *items, document="a.pdf": client.put(path + "/checks", json={"document": document, "categories": ["recht"], "items": list(items)}).json()
    client.put(path + "/checks", json={"document": "a.pdf", "categories": ["qm"], "items": [item("Seite 1", "bleibt", "qm")]})
    fill(item("Seite 1", "eins"), item("Seite 2", "zwei"), item("Seite 3", "drei"), item("", "ganz", whole=True))
    assert client.put(path + "/checks/item", json=item("Seite 1", " von Hand ")).status_code == 200
    client.put(path + "/progress", json={"section": "pruefung", "text": "recht|a.pdf|Seite 2", "note": "Kim"})
    fill(document="b.pdf")
    checks = fill({**item("Seite 1", "neu"), "sources": [5]})
    assert {(x["category"], x["location"], x["text"], x["edited"]) for x in checks["items"]} == {
        ("qm", "Seite 1", "bleibt", False), ("recht", "Seite 1", "von Hand", True), ("recht", "Seite 2", "zwei", False)}
    assert next(x for x in checks["items"] if x["edited"])["sources"] == [5]
    assert checks["checked"] == {"qm": ["a.pdf"], "recht": ["a.pdf", "b.pdf"]}
    client.put(path + "/checks/item", json=item("Seite 1", ""))   # geleert: darf wieder gefüllt werden
    assert "neu" in [x["text"] for x in fill(item("Seite 1", "neu"))["items"]]
    assert client.get(path).json()["checks"]["checked"] == checks["checked"]
    client.delete(path)
    assert client.put(path + "/checks/item", json=item("Seite 1", "x")).status_code == 404


def test_worklist_export_contains_no_formulas():
    row = {"category": "Recht", "kind": "Muss", "text": "=HYPERLINK(\"http://x\")\x0b", "status": 80, "note": "+1", "source": "a.pdf, Seite 9"}
    r = client.post("/api/opportunities/worklist", json={"name": "Plan: A/B", "title": "=1+1", "rows": [row, {"text": "B"}]})
    sheet = load_workbook(io.BytesIO(r.content)).active
    rows = list(sheet.iter_rows(min_row=3))
    assert [c.value for c in rows[0]] == ["Kategorie", "Art", "Eintrag", "Status", "Zuständig, Notiz", "Quelle"]
    assert [c.value for c in rows[1]] == ["Recht", "Muss", '=HYPERLINK("http://x")', "80 % in Freigabe", "+1", "a.pdf, Seite 9"]
    assert rows[2][3].value == "0 % identifiziert" and sheet.auto_filter.ref == "A3:F5"
    assert rows[1][3].fill.fgColor.rgb != rows[2][3].fill.fgColor.rgb   # Farbe je Stufe
    # Im Dateiformat selbst nachsehen: Formeln stünden dort als <f>
    xml = zipfile.ZipFile(io.BytesIO(r.content)).read("xl/worksheets/sheet1.xml").decode()
    assert "<f>" not in xml and "<f " not in xml


def test_analysis_flags_numbers_missing_in_source(monkeypatch):
    passages = [{"number": 1, "document": "a", "text": "Abgabe bis 12. März 2027, Preis zählt 40 Prozent."}]
    rows = [{"stichwort": "12.03.2027", "text": "Abgabe", "quellen": [1]}, {"stichwort": "13.03.2027", "text": "Abgabe", "quellen": [1, 8]}]
    fake(monkeypatch, {"termine": rows}, {"eintraege": rows * 5}, {})
    body = {"name": "A", "kind": "content", "passages": passages}
    r = client.post("/api/report/collect", json=body).json()
    assert [(i["unverified"], i["sources"]) for i in r["termine"]] == [(False, [1]), (True, [1])] and r["muss"] == []
    condensed = client.post("/api/report/condense", json={"name": "A", "key": "termine", "items": r["termine"], "passages": passages}).json()
    assert len(condensed) == 5
    assert client.post("/api/report/collect", json=body).status_code == 422
    assert client.post("/api/report/condense", json={"name": "A", "key": "x", "items": r["termine"]}).status_code == 404


def test_every_report_section_uses_its_own_prompt(monkeypatch):
    prompts = {s["key"]: s["prompt"] for s in client.get("/api/report/prompts").json()}
    assert len(prompts) == 19 and len(set(prompts.values())) == 19
    client.put("/api/report/prompts", json={**prompts, "ip": "EIGENER PROMPT"})
    seen = []

    async def ask(name, system, user, schema):
        seen.append(system + user)
        return {"eintraege": [{"stichwort": "", "text": "x", "quellen": []}], "ip": []}
    monkeypatch.setattr(llm_client, "ask", ask)
    client.post("/api/report/collect", json={"name": "A", "kind": "contract", "passages": [{"number": 1, "document": "a", "text": "t"}]})
    client.post("/api/report/condense", json={"name": "A", "key": "ip", "items": [{"text": "t"}]})
    client.post("/api/report/condense", json={"name": "A", "key": "haftung", "items": [{"text": "t"}]})
    assert ["EIGENER PROMPT" in x for x in seen] == [True, True, False]
    assert {s["key"]: s["prompt"] for s in client.put("/api/report/prompts", json={"ip": ""}).json()} == prompts


def test_overview_checks_deadline_and_sources(monkeypatch):
    answer = {"titel": "T", "auftraggeber": None, "frist": "bald", "frist_quellen": [1], "volumen_eur": -5,
              "zusammenfassung": [{"text": "A", "quellen": [1, 9]}]}
    fake(monkeypatch, answer)
    r = client.post("/api/overview", json={"name": "A", "verdict": "RFP", "points": [{"text": "x", "sources": [1]}]}).json()
    assert r == {"title": "T", "client": "", "deadline": None, "deadline_sources": [], "volume_eur": None,
                 "summary": [{"text": "A", "sources": [1]}]}


def spotter(monkeypatch, existing, calls):
    def handle(request):
        calls.append(request.method)
        if request.method == "GET":
            return httpx.Response(200, json=existing)
        return httpx.Response(201, json={"id": "neu", **json.loads(request.content)})
    real = httpx.AsyncClient
    monkeypatch.setattr(config, "SPOTTER_URL", "http://spotter")
    monkeypatch.setattr(spotter_client.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handle), **kw))


def test_spotter_entry_is_created_once(monkeypatch):
    calls = []
    spotter(monkeypatch, [{"title": "Alt", "example": False}], calls)
    assert client.post("/api/spotter", json={"title": "Neu", "deadline": "2027-03-12"}).json()["id"] == "neu"
    assert calls == ["GET", "POST"]
    assert client.post("/api/spotter", json={"title": "alt"}).status_code == 502
    assert client.post("/api/spotter", json={"title": " "}).status_code == 422
    assert calls == ["GET", "POST", "GET"]


def test_errors_distinguish_outage_from_bad_answer(monkeypatch):
    body = {"document": "a", "sections": SECTIONS}
    fake(monkeypatch, httpx.ConnectError("x"), {"falsch": 1})
    assert client.post("/api/signals", json=body).status_code == 502
    assert client.post("/api/signals", json=body).status_code == 422


def test_llm_client_falls_back_to_plain_json_mode(monkeypatch):
    formats = []

    def handle(request):
        formats.append(json.loads(request.content)["response_format"]["type"])
        if formats[-1] == "json_schema":
            return httpx.Response(400, json={"error": "unbekannt"})
        return httpx.Response(200, json={"choices": [{"message": {"content": '<think>{"x": 0}</think>```json\n{"a": 1}\n```'}}]})
    llm_server(monkeypatch, handle)
    assert asyncio.run(llm_client.ask("test", "system", "user", {})) == {"a": 1}
    assert formats == ["json_schema", "json_object"]


def test_anatomy_can_be_changed_and_reset():
    parts = client.get("/api/anatomy").json()
    parts[0]["prompt"] = "Neu"
    assert client.put("/api/anatomy", json=parts).json()[0]["prompt"] == "Neu"
    assert client.get("/api/anatomy").json()[0]["prompt"] == "Neu"
    assert client.put("/api/anatomy", json=[parts[0], parts[0]]).status_code == 400
    assert client.delete("/api/anatomy").json()[0]["prompt"] != "Neu"


def llm_server(monkeypatch, handle):
    """Alle Aufrufe an ein Sprachmodell gehen an handle."""
    real = httpx.AsyncClient
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handle), **{**kw, "verify": True}))


def test_llm_connection_can_be_changed_and_reset(monkeypatch):
    calls = []

    def handle(request):
        calls.append((str(request.url), request.headers.get("authorization"), json.loads(request.content)["model"]))
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})
    llm_server(monkeypatch, handle)
    saved = client.put("/api/llm", json={"base_url": " https://ki.example/v1/chat/completions/ ", "model": " gross ", "api_key": " sk-geheim "})
    assert saved.json() == {"base_url": "https://ki.example/v1", "model": "gross", "has_key": True, "custom": True}
    asyncio.run(llm_client.ask("t", "s", "u", {}))
    assert calls == [("https://ki.example/v1/chat/completions", "Bearer sk-geheim", "gross")]
    assert "sk-geheim" not in client.get("/api/llm").text + repr(llm_client.connection.current())
    assert settings.LLM_FILE.stat().st_mode & 0o077 == 0
    assert client.delete("/api/llm").json() == {"base_url": config.LLM_BASE_URL, "model": config.LLM_MODEL, "has_key": False, "custom": False}
    assert not settings.LLM_FILE.exists()


def test_api_key_is_never_sent_to_another_address(monkeypatch):
    monkeypatch.setattr(config, "LLM_API_KEY", "aus-konfiguration")

    def put(url, key=""):
        client.put("/api/llm", json={"base_url": url, "model": "m", "api_key": key})
        return llm_client.connection.current().api_key
    assert put(config.LLM_BASE_URL) == "aus-konfiguration"
    assert put("https://fremd.example/v1") == ""
    assert put("https://a.example/v1", "sk-a") == "sk-a"
    assert put("https://a.example/v1") == "sk-a"        # gleiche Adresse: bleibt
    assert put("https://b.example/v1") == ""
    assert put("https://a.example/v1") == ""            # auch auf dem Rückweg nicht mehr da
    client.delete("/api/llm")


@pytest.mark.parametrize("change", [{"base_url": ""}, {"base_url": "server/v1"}, {"base_url": "file:///etc/passwd"}, {"base_url": "https://a:b@server/v1"},
                                    {"base_url": "https://server/v1?key=x"}, {"base_url": "https://[x/v1"}, {"model": " "}, {"api_key": "zwei teile"}])
def test_bad_llm_connection_is_rejected(change):
    assert client.put("/api/llm", json={"base_url": "https://server/v1", "model": "m", **change}).status_code == 422
    assert not client.get("/api/llm").json()["custom"]


def test_models_without_adjustable_temperature_work(monkeypatch):
    sent = []

    def handle(request):
        sent.append("temperature" in json.loads(request.content))
        if sent[-1]:
            return httpx.Response(400, json={"error": {"message": "Unsupported value: 'temperature'"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"a": 1}'}}]})
    llm_server(monkeypatch, handle)
    assert asyncio.run(llm_client.ask("t", "s", "u", {})) == {"a": 1} and sent == [True, False]


def test_llm_file_of_old_versions_is_ignored():
    # Datei früherer Versionen: darf nicht mehr wirken
    (Path(config.DATA_DIR) / "llm.json").write_text('{"base_url": "http://alt/v1", "model": "alt", "api_key": "geheim"}')
    health = client.get("/api/health")
    assert health.json()["llm_base_url"] == config.LLM_BASE_URL and "geheim" not in health.text


def test_icons_are_served_with_relative_paths():
    links = re.findall(r'<link rel="[^"]*icon" href="([^"]+)"', client.get("/").text)
    assert len(links) == 3 and all(not x.startswith("/") and client.get(f"/{x}").status_code == 200 for x in links)


def test_every_script_import_is_served():
    root = Path(main.__file__).parent / "static"
    scripts = list((root / "js").rglob("*.js"))
    imports = [(f, x) for f in scripts for x in re.findall(r'^import .*? from "([^"]+)"', f.read_text(encoding="utf-8"), re.M)]
    assert len(imports) > len(scripts)
    for file, target in imports:
        path = (file.parent / target).resolve().relative_to(root.resolve())
        assert client.get(f"/{path.as_posix()}").status_code == 200, f"{file.name} lädt {target}"


def test_old_llm_file_is_removed_on_start():
    old, criteria = (Path(config.DATA_DIR) / name for name in ("llm.json", "criteria.txt"))
    old.write_text('{"api_key": "geheim"}')
    criteria.write_text("Eigene Kriterien")
    with TestClient(main.app):
        assert not old.exists() and criteria.exists()
    with TestClient(main.app):  # auch ohne Datei startet die App
        pass
    criteria.unlink()


def make_zip(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()


def test_zip_nested_unsupported_and_too_large():
    data = make_zip({"a/b.pdf": b"x", "bild.png": b"x", "innen.zip": make_zip({"c.txt": b"y"}), "gross.txt": b"0" * 2000,
                     "__MACOSX/._b.pdf": b"", "defekt.zip": b"kein zip"})
    files, skipped = files_from_zip(data, 1000)
    assert [f[0] for f in files] == ["a/b.pdf", "innen.zip/c.txt"]
    assert len(skipped) == 3
    with pytest.raises(ValueError):
        files_from_zip(b"kein zip", 1000)


def test_export_has_folder_per_part_with_sources():
    r = client.post("/api/export", json={
        "name": "A", "documents": ["a.pdf"], "verdict": "RFP", "reasoning": "Weil [1].", "parts": [
            {"name": "Preise/Vergütung", "summary": [{"text": "Fest\x0bpreis", "sources": [4]}],
             "questions": [{"topic": "T", "issue": "I", "question": "Was gilt?", "sources": [4]}],
             "predictions": [{"clause": "7.2", "risk": "hoch", "issue": "R", "objection": "E", "quote": "Z", "sources": [4],
                              "precedents": [{"organisation": "Org A", "document": "alt.pdf", "objection": "o"}]}],
             "findings": [{"clause": "7.2", "risk": "hoch", "issue": "P", "quote": "Z", "sources": [4]}],
             "passages": [{"number": 4, "document": "a.pdf", "location": "Seite 9", "text": "Originalstelle"}]}]})
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert z.namelist() == ["00 Überblick/Einstufung.docx", "01 Preise_Vergütung/Preise_Vergütung.docx",
                            "01 Preise_Vergütung/Kritische Prüfung Preise_Vergütung.docx",
                            "01 Preise_Vergütung/Legal-Vorhersage Preise_Vergütung.docx",
                            "01 Preise_Vergütung/Fragenkatalog Preise_Vergütung.docx"]
    text = "\n".join(p.text for p in Document(io.BytesIO(z.read(z.namelist()[1]))).paragraphs)
    assert "Festpreis [4]" in text and "a.pdf, Seite 9" in text and "Originalstelle" in text
    row = Document(io.BytesIO(z.read(z.namelist()[4]))).tables[0].rows[1]
    assert [c.text for c in row.cells] == ["1", "T", "I", "Was gilt?", "a.pdf, Seite 9"]


# ---------- Schreibzugriffe fremder Webseiten ----------
@pytest.mark.parametrize("headers, status", [
    ({}, 200),                                                                      # Programm ohne Browser
    ({"Sec-Fetch-Site": "same-origin", "Origin": "https://firma.example"}, 200),    # Proxy hat den Host geändert
    ({"Sec-Fetch-Site": "cross-site", "Origin": "https://fremd.example"}, 403),
    ({"Sec-Fetch-Site": "same-site", "Origin": "https://andere.firma.example"}, 403),
    ({"Origin": "http://testserver"}, 200),                                         # http im internen Netz
    ({"Origin": "http://firma.example", "X-Forwarded-Host": "firma.example"}, 200),
    ({"Origin": "http://fremd.example"}, 403),
    ({"Origin": "null"}, 403),
])
def test_foreign_sites_cannot_write(headers, status):
    assert client.put("/api/criteria", json={"text": ""}, headers=headers).status_code == status


def test_foreign_links_can_still_open_pages():
    assert client.get("/healthz", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200


def test_json_without_content_type_is_rejected():
    r = client.post("/api/reports", content=b'{"title": "Fremd"}')
    assert r.status_code == 422


# ---------- Fragenkatalog ----------
def workbook(*sheets):
    book = Workbook()
    book.remove(book.active)
    for i, rows in enumerate(sheets):
        sheet = book.create_sheet(f"Blatt {i}")
        for row in rows:
            sheet.append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def read_questions(name, data):
    r = client.post("/api/catalog/read", files={"file": (name, data)})
    return [(q["topic"], q["question"]) for q in r.json()["questions"]] if r.status_code == 200 else r.status_code


def test_catalog_is_read_from_excel_with_topics():
    data = workbook([["Hinweise zum Ausfüllen dieser Datei"]],
                    [["Katalog 2026"], [], ["Nr.", "Thema", "Frage"], [1, "Vertrag", "Welche  Haftung?"], [2, None, "Laufzeit?"], [3, "Team", "Welche Rollen?"],
                     [4, "Team", "welche rollen?"], [5, "Team", "x" * 1501]])
    assert read_questions("k.xlsx", data) == [("Vertrag", "Welche Haftung?"), ("Vertrag", "Laufzeit?"), ("Team", "Welche Rollen?")]
    r = client.post("/api/catalog/read", files={"file": ("k.xlsx", data)}).json()
    assert r["notes"] == ["1 doppelt", "1 länger als 1500 Zeichen"]
    assert [q["id"] for q in client.get("/api/catalog").json()] == ["platzhalter-referenz"]   # Lesen speichert nichts


@pytest.mark.parametrize("text, expected", [
    ("Thema;Frage\nVertrag;Gibt es Pönalen, und wenn ja, welche?", [("Vertrag", "Gibt es Pönalen, und wenn ja, welche?")]),
    ('Frage,Thema\n"Pönalen, Haftung?",Vertrag', [("Vertrag", "Pönalen, Haftung?")]),
    ("Frage\nGibt es Pönalen, und welche?\n", [("", "Gibt es Pönalen, und welche?")]),
    ("Gibt es Pönalen, und welche?\n\nWann ist Abgabe?", [("", "Gibt es Pönalen, und welche?"), ("", "Wann ist Abgabe?")]),
    ("1;Wann ist die Abgabe?\n2;Wer ist Auftraggeber?", [("", "Wann ist die Abgabe?"), ("", "Wer ist Auftraggeber?")]),
])
@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1252"])
def test_catalog_is_read_from_csv(text, expected, encoding):
    assert read_questions("k.csv", text.encode(encoding)) == expected


def test_unreadable_catalogs_are_reported():
    assert [read_questions(*x) for x in (("k.docx", b"x"), ("k.xlsx", b"x"), ("k.csv", b" \n"), ("k.xlsx", workbook([])))] == [422] * 4


def test_catalog_answers_keep_manual_text():
    questions = [{"id": "q1", "topic": "Vertrag", "question": "Welche Haftung?"}, {"id": "q2", "topic": "", "question": "Laufzeit?"}]
    saved = client.put("/api/catalog", json=questions).json()
    assert [{k: q[k] for k in questions[0]} for q in saved] == questions
    assert client.put("/api/catalog", json=[questions[0], {**questions[0], "id": "q3"}]).status_code == 400
    assert client.put("/api/catalog", json=[{**questions[0], "question": " "}]).status_code == 422
    path = "/api/opportunities/" + client.post("/api/opportunities", json=report_body()).json()["id"]
    assert client.get(path).json()["answers"] == {}

    def put(**value):
        return client.put(path + "/answers", json={"field": "q1", "topic": "Vertrag", "question": "Welche Haftung?", **value}).json().get("q1")
    assert put(text="1 Mio.", sources=[4]) == {"text": "1 Mio.", "sources": [4], "edited": False, "topic": "Vertrag", "question": "Welche Haftung?",
                                                  "references": [], "reference_key": ""}
    by_hand = put(text="2 Mio.", edited=True)
    assert by_hand["text"] == "2 Mio." and put(text="1 Mio.", sources=[4]) == by_hand
    client.put(path, json=report_body())
    file = client.get(path).json()
    assert file["answers"] == {"q1": by_hand} and file["cover"] == {}
    assert put(text="", edited=True) is None
    client.delete(path)
    assert client.put(path + "/answers", json={"field": "q1", "question": "Welche Haftung?"}).status_code == 404
    client.put("/api/catalog", json=[])


def test_reference_text_belongs_to_its_question_only():
    question = {"id": "q1", "question": "Passt unsere Haftung?", "needs_reference": True}

    def save(**extra):
        return client.put("/api/catalog", json=[{**question, **extra}])
    assert save().json()[0]["reference_key"] == "" and client.get("/api/catalog/q1/reference").status_code == 404   # Text fehlt noch
    first = save(reference="Haftung bis 1 Mio.\n\nLaufzeit zwei Jahre.").json()[0]["reference_key"]
    assert [(p["number"], p["document"], p["text"]) for p in client.get("/api/catalog/q1/reference").json()] == [
        (1, "Referenzdokument", "Haftung bis 1 Mio."), (2, "Referenzdokument", "Laufzeit zwei Jahre.")]
    assert first and save(reference="Haftung bis 2 Mio.").json()[0]["reference_key"] not in ("", first)
    assert save(reference="x" * 500_001).status_code == 422
    assert save(needs_reference=False, reference="Haftung").json()[0]["reference_key"] == ""
    assert client.get("/api/catalog/q1/reference").status_code == 404
    client.put("/api/catalog", json=[])


# ---------- Risikokatalog ----------
def test_risk_template_can_be_changed_and_reset():
    path = "/api/risk-template"
    assert client.get(path).json() == {"fields": defaults.RISK_TEMPLATE, "default": defaults.RISK_TEMPLATE}
    field = {"id": "a", "name": "Schaden", "type": "choice", "options": [" klein ", "", "groß", "klein"]}
    assert client.put(path, json=[field]).json()["fields"] == [{**field, "options": ["klein", "groß"]}]
    assert client.put(path, json=[{**field, "type": "number"}]).json()["fields"][0]["options"] == []
    assert client.put(path, json=[{**field, "options": [" "]}]).status_code == 422
    assert client.put(path, json=[{**field, "name": " "}]).status_code == 422
    assert client.put(path, json=[{**field, "type": "farbe"}]).status_code == 422
    assert client.put(path, json=[field, {**field, "id": "b", "name": "schaden"}]).status_code == 400
    assert client.put(path, json=[]).json()["fields"] == defaults.RISK_TEMPLATE


def test_risks_survive_template_changes_and_new_analysis():
    template = [{"id": "t", "name": "Titel", "type": "text", "options": []}, {"id": "s", "name": "Stufe", "type": "choice", "options": ["niedrig", "hoch"]}]
    client.put("/api/risk-template", json=template)
    path = "/api/opportunities/" + client.post("/api/opportunities", json=report_body()).json()["id"]
    assert client.get(path).json()["risks"] == []
    risk = f'{path}/risks/{client.post(path + "/risks").json()["id"]}'

    def put(field, text):
        return client.put(risk, json={"field": field, "text": text})
    put("t", " Ausfall ")
    assert put("s", "hoch").json()["values"] == {"t": {"name": "Titel", "text": "Ausfall"}, "s": {"name": "Stufe", "text": "hoch"}}
    assert put("s", "mittel").status_code == 400 and put("x", "y").status_code == 400

    client.put("/api/risk-template", json=[{**template[1], "options": ["gelb"]}])   # Feld „Titel“ und Wert „hoch“ entfallen
    client.put(path, json=report_body())
    put("s", "gelb")
    assert client.get(path).json()["risks"][0]["values"] == {"t": {"name": "Titel", "text": "Ausfall"}, "s": {"name": "Stufe", "text": "gelb"}}
    assert put("s", "").json()["values"] == {"t": {"name": "Titel", "text": "Ausfall"}}

    assert client.delete(risk).status_code == 200 and client.delete(risk).status_code == 404
    assert put("s", "gelb").status_code == 404 and client.get(path).json()["risks"] == []
    client.delete(path)
    assert client.post(path + "/risks").status_code == 404
    client.put("/api/risk-template", json=[])


@pytest.mark.parametrize("kind, good, bad", [
    ("number", ["12", "-1.5", "1e21"], ["zwölf", "1,5", "nan", "٣"]),
    ("date", ["2027-02-28"], ["2027-02-30", "28.02.2027", "20270228"]),
    ("long", ["Zeile 1\nZeile 2"], []),
])
def test_risk_values_must_fit_the_type(kind, good, bad):
    client.put("/api/risk-template", json=[{"id": "f", "name": "Feld", "type": kind}])
    path = "/api/opportunities/" + client.post("/api/opportunities", json=report_body()).json()["id"]
    risk = f'{path}/risks/{client.post(path + "/risks").json()["id"]}'
    assert [client.put(risk, json={"field": "f", "text": x}).status_code for x in good + bad] == [200] * len(good) + [400] * len(bad)
    client.delete(path)
    client.put("/api/risk-template", json=[])
