"""Kleiner Fake-LLM-Server zum Testen ohne echtes Modell (Stichwortsuche statt Sprachverständnis).
Start: uvicorn mock_llm:app --port 11434, Modellname "mock"."""
import json
import re

from fastapi import FastAPI, Request

app = FastAPI()
SIGNALS = {"unverbindlich": "RFI", "Markterkundung": "RFI", "kein Zuschlag": "RFI", "Zuschlagskriterien": "RFP",
           "Bindefrist": "RFP", "verbindliches Angebot": "RFP"}
PARTS = [r"Frist|einzureichen|Rückfragen|Teilnahme|Markterkundung", r"System|Anforderung|Leistung|Nutzer",
         r"Vertrag|Haftung|Laufzeit|Kündigung", r"Preis|Budget|Zahlung", r"Referenz|Zuschlag|Zertifi|Nachweis"]


@app.get("/v1/models")
def models():
    return {"data": [{"id": "mock"}]}


def answer(system: str, prompt: str) -> dict:
    if "BESTANDTEILE:" in system:
        keys = re.findall(r"^- (\w+) \(", system.split("BESTANDTEILE:")[1], re.M)
        n = [int(x) for x in re.findall(r"^\[(\d+)\] \(", prompt, re.M)]
        labels = {"kriterien": "40 %", "termine": "12.03.2027", "scope": "Im Umfang"}
        return {k: [{"stichwort": labels.get(k, "Test"), "text": f"Testeintrag für {k} ohne echtes Modell.", "quellen": n[:1]}] for k in keys}
    if "GESAMMELTE ANGABEN" in prompt:
        rows = re.findall(r"^- (.*?) \| (.*) \(quellen: \[(.*?)\]\)$", prompt, re.M)
        return {"eintraege": [{"stichwort": a, "text": b, "quellen": [int(x) for x in c.split(",") if x.strip()]} for a, b, c in rows]}
    if "AUSZUG:" in prompt:
        text = prompt.split('"""')[1]
        found = [{"zitat": s.strip(), "richtung": d, "stark": True, "grund": f"Die Stelle nennt „{w}“."}
                 for s in re.split(r"(?<=\.)\s", text) for w, d in SIGNALS.items() if w in s]
        return {"signale": found + [{"zitat": "Diesen Satz hat das Modell erfunden.", "richtung": "RFP", "stark": True, "grund": "-"}]}
    if "BELEGE:" in prompt:
        rows = re.findall(r"^\[(\d+)\] spricht \w+ für (RF[IP])", prompt, re.M)
        rfi = [int(n) for n, d in rows if d == "RFI"]
        rfp = [int(n) for n, d in rows if d == "RFP"]
        win, lose = ("RFI", rfp) if len(rfi) > len(rfp) else ("RFP", rfi)
        main = rfi if win == "RFI" else rfp
        text = f"Die Unterlagen sprechen überwiegend für {win} {''.join(f'[{n}]' for n in main[:3])}."
        if lose:
            text += f" Dagegen spricht nur {''.join(f'[{n}]' for n in lose[:2])}."
        return {"einstufung": win, "begruendung": text, "belege": main[:3] + [999]}
    if "ANFANG DER UNTERLAGEN" in prompt:
        numbers = [int(n) for n in re.findall(r"^\[(\d+)\] ", prompt, re.M)]
        return {"titel": "Testtitel ohne echtes Modell", "auftraggeber": "Testauftraggeber", "frist": "2027-03-12",
                "frist_quellen": numbers[1:2], "volumen_eur": None,
                "zusammenfassung": [{"text": "Testzusammenfassung ohne echtes Modell.", "quellen": numbers[:2]}]}
    if "Sammle die Einwände" in prompt:
        return {"einwaende": [{"thema": "Vertragsstrafe", "einwand": "Testeinwand ohne echtes Modell.", "position": None, "zitat": x.strip()[:200]}
                              for x in re.findall(r"Kommentar: (.*)", prompt)] + [{"thema": "x", "einwand": "erfunden", "position": None, "zitat": "steht nirgendwo im Text"}]}
    if "FRÜHERE EINWÄNDE" in prompt:
        rows = re.findall(r"^\[(\d+)\] \(.*?\)\n(.*?)(?=\n\n\[\d+\] |\n\"\"\")", prompt, re.M | re.S)
        return {"vorhersagen": [{"ziffer": "7.2", "thema": "Vertragsstrafe", "wahrscheinlichkeit": "hoch", "einwand": "Testeinwand ohne echtes Modell.",
                                 "risiko": "Testrisiko.", "massnahmen": [{"art": "vermindern", "text": "Testmaßnahme A."}, {"art": "akzeptieren", "text": "Testmaßnahme B."}],
                                 "zitat": t.strip().split("\n")[-1][:200], "quellen": [int(n)], "fruehere": [1]} for n, t in rows if "strafe" in t]}
    if "PRÜFAUFTRAG" in prompt:
        rows = re.findall(r"^\[(\d+)\] \(.*?\)\n(.*?)(?=\n\n\[\d+\] |\n\"\"\")", prompt, re.M | re.S)
        return {"befunde": [{"ziffer": (re.search(r"\d+\.\d+", t) or [None])[0], "thema": "Vertragsstrafe" if "strafe" in t else "Haftung",
                             "risiko": "hoch" if "strafe" in t else "mittel", "problem": "Testbefund ohne echtes Modell.",
                             "massnahmen": [{"art": "vermindern", "text": "Testmaßnahme."}], "zitat": t.strip().split("\n")[-1][:200], "quellen": [int(n)]}
                            for n, t in rows if re.search("strafe|Haftung", t)]}
    if "Fragenkatalog" in prompt:
        rows = re.findall(r"^\[(\d+)\] \(", prompt, re.M)
        return {"fragen": [{"thema": "Testthema", "unklar": "Testhinweis ohne echtes Modell.",
                            "frage": "Können Sie diesen Punkt bitte näher erläutern?", "quellen": [int(rows[0]), 999]}]}
    if "ABSÄTZE" in prompt and "TEILE:" in prompt:
        rows = re.findall(r"^\[(\d+)\] (.*?)(?=\n\n\[\d+\] |\n\"\"\")", prompt.split('ABSÄTZE:\n"""\n')[1], re.M | re.S)
        return {"zuordnung": [{"absatz": int(n), "teile": [i for i, p in enumerate(PARTS, 1) if re.search(p, t)]} for n, t in rows]}
    rows = re.findall(r"^\[(\d+)\] \(.*?\)\n(.*?)(?=\n\n\[\d+\] |\n\"\"\")", prompt, re.M | re.S)
    points = [{"text": " ".join(t.split())[:180], "quellen": [int(n)]} for n, t in rows]
    return {"zusammenfassung": points, "deutung": [{"text": "Testdeutung ohne echtes Modell.", "quellen": [int(rows[0][0]), 999]}]
            if rows else [{"text": "ohne Beleg", "quellen": []}]}


@app.post("/v1/chat/completions")
async def chat(req: Request):
    m = (await req.json())["messages"]
    out = answer(m[0]["content"], m[-1]["content"])
    return {"choices": [{"message": {"content": "<think>Test</think>```json\n" + json.dumps(out, ensure_ascii=False) + "\n```"}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 40}}
