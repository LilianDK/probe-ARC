# probe-ARC

Ausschreibungsunterlagen mit einem lokalen LLM einordnen und in ihre RFx-Anatomie zerlegen. Design und Rahmenbedingungen
stammen aus [quackflow-F14](https://github.com/LilianDK/quackflow-F14).

```
Browser ──► app (FastAPI, :8765) ──► extractor (FastAPI, :8001)   Unterlagen → Text mit Fundstelle
                     └────────────► lokales LLM /v1/chat/completions
```

## Start

```bash
cp .env.example .env        # LLM_BASE_URL und LLM_MODEL eintragen
docker compose up -d --build
```

Dann http://localhost:8765 öffnen. Läuft quackflow-F14 auf demselben Rechner, in der `.env` einen anderen `APP_PORT` setzen.
Das LLM steht in der `.env`: `LLM_BASE_URL`, `LLM_MODEL` und bei Bedarf `LLM_API_KEY` (Ollama, LM Studio, vLLM oder jede andere
OpenAI-kompatible Schnittstelle). `LLM_JSON_MODE=false` hilft, falls der Server `response_format` nicht kennt, `LLM_VERIFY_SSL=false` bei
selbstsignierten Zertifikaten. Nach einer Änderung `docker compose up -d` ausführen. In der Oberfläche ist die Verbindung nicht änderbar.

## Ablauf

1. **Hochladen:** PDF, Word (.docx), Excel (.xlsx), Text oder ZIP. Ein ZIP ist eine Ausschreibung, gemeinsam ausgewählte Dateien ebenso.
2. **Einstufen:** Die KI sucht Textstellen, die für RFI oder RFP sprechen, und begründet die Einstufung damit. Jedes Zitat wird im
   Originaltext gesucht. Steht es dort nicht, wird es verworfen. Angezeigt wird der Text aus dem Dokument mit Name und Fundstelle.
3. **Zerlegen:** Jeder Absatz wird den passenden Teilen der Anatomie zugeordnet, auch mehreren. Was nirgends passt, steht unter „Nicht zugeordnet“.
4. **Ausgabedokumente:** Je Teil entstehen Zusammenfassung und Deutung mit Quellen. „Dokumente herunterladen“ liefert ein ZIP mit
   einem Ordner je Teil und darin Word-Dateien für Auswertung, Fragenkatalog, kritische Prüfung und Legal-Vorhersage.
5. **Kritische Prüfung:** Bei den Vertragsbedingungen markiert die KI ungünstige Ziffern, etwa Pönalen und Haftung, mit Risiko, Wortlaut
   und Empfehlung. Befunde ohne nachweisbares Zitat werden verworfen. Mit einem Prüf-Prompt geht das auch für andere Teile.
   Die Prüfung ist eine Lesehilfe, sie kann Ziffern übersehen und ersetzt keine Rechtsberatung.
6. **Abgleich mit früheren Legal-Kommentaren:** Unter **Frühere Legal-Kommentare** werden Kommentare aus alten Vertragsprüfungen je
   Organisation hochgeladen (PDF-Text und PDF-Kommentare). Die KI sagt daraus vorher, bei welchen Ziffern Legal Einspruch erhebt, und nennt
   Risiko und Handlungsmöglichkeiten (vermeiden, vermindern, übertragen, akzeptieren). Jede Vorhersage nennt den früheren Einwand, auf dem
   sie beruht. Der Prompt ist änderbar. Der Abgleich läuft für Teile mit Prüf-Prompt.
7. **Bieterfragen:** Je Teil sucht die KI unverständliche, widersprüchliche oder fehlende Angaben und formuliert dazu Bieterfragen mit
   Fundstelle. Aussagen aus den anderen Teilen kennt sie dabei nur in zusammengefasster Form, vor dem Versand also prüfen,
   ob eine Frage an anderer Stelle schon beantwortet ist.
8. **Überblick:** Am Ende steht eine Zusammenfassung, worum es geht, mit einem Vorschlag für den Eintrag in
   [spotter-ARC](https://github.com/LilianDK/spotter-ARC). Angelegt wird er erst nach Prüfung und Klick auf „OK“, über `POST /api/tenders`.
9. **Management-Bericht:** Eine HTML-Datei mit zwei Seiten zum Umblättern (Knöpfe, Pfeiltasten, Wischen), im Querformat auf A4 druckbar (bei sehr vielen Angaben mehr als zwei Blätter).
   Seite 1 ist die inhaltliche, Seite 2 die vertragliche Analyse. Beim OK wird er unter `data/reports/` abgelegt und im Eintrag in
   spotter-ARC verlinkt. Er liegt auch im heruntergeladenen ZIP. Jeder der 19 Bestandteile hat seinen eigenen, änderbaren Prompt.

Teile, Zuordnung und Prompts sind unter **RFx-Anatomie und Prompts** änderbar, die Merkmale der Einstufung unter **Kriterien für RFI und RFP**.
Nach einer Prompt-Änderung lässt sich ein einzelner Teil neu erstellen.

## Grenzen

- Eingescannte PDFs ohne Textebene werden nicht gelesen (keine OCR), ebenso alte Office-Formate (.doc, .xls).
- Die Fundstelle ist bei PDF die Seite, bei Word die Überschrift, bei Excel das Blatt, bei Text der Zeilenbereich.
- Abgelegte Berichte sind ohne Anmeldung für jeden lesbar, der den Link kennt. Gelöscht werden sie nur von Hand in `data/reports/`.
- Der Link nutzt `PUBLIC_URL`. Ohne diesen Wert gilt die Adresse, unter der die Oberfläche geöffnet ist, bei `localhost` also nur auf diesem Rechner.
- „Zahl prüfen“ im Bericht heißt: Eine Zahl im Eintrag kommt in der angegebenen Quelle nicht vor.
- Eingelesene Legal-Einwände liegen im Klartext in `data/legal.json` und sind für alle Nutzer der Installation sichtbar.
- Kommentare in Word-Dateien (Sprechblasen) werden nicht gelesen, solche Dateien vorher mit Kommentaren als PDF speichern.
- Automatisch erzeugte Nummern in Word-Dateien (Gliederung, Listen) stehen nicht im ausgelesenen Text. Solche Ziffern erscheinen
  ohne Nummer, die Fundstelle nennt dann nur die Überschrift.
- Bei Aussagen in Zusammenfassung und Deutung ist geprüft, dass die Quelle existiert, nicht, ob die KI sie richtig deutet.
- Ergebnisse liegen nur im Browser und sind nach dem Neuladen weg. Kriterien, Anatomie und Prompts liegen in `data/`.
- Eine Anmeldung gibt es nur für den Admin, mit einem gemeinsamen Konto. Das ist eine bekannte Schwäche und nur für den Prototyp gedacht
  (siehe [Prompts nur für den Admin](#prompts-nur-für-den-admin)). Einstellungen gelten für alle Nutzer der Installation. Prompts ändern darf nur der Admin
  (siehe unten), Legal-Kommentare hochladen und entfernen dürfen alle.
- spotter-ARC verlangt keine Anmeldung zum Anlegen. Seine Adresse steht in `SPOTTER_URL`, im Cluster unter `spotter.baseUrl`.
- Bis Version 0.2.0 ließ sich die Verbindung in der Oberfläche speichern. Diese `data/llm.json` wird nicht mehr gelesen
  und beim Start gelöscht, weil sie einen API-Schlüssel im Klartext enthalten kann.
- Ist Langfuse aktiviert, gehen Dokumentinhalte dorthin, außer mit `LANGFUSE_LOG_CONTENT=false`.
- Lange Unterlagen werden in Pakete von `LLM_CHUNK_CHARS` Zeichen geteilt. Bei Ollama sollte `OLLAMA_CONTEXT_LENGTH` mindestens 16384 sein.

## Entwicklung

```bash
pip install -r extractor/requirements.txt -r app/requirements.txt pytest
python -m pytest tests
(cd extractor && uvicorn main:app --port 8001) &
(cd app && ADMIN_PASSWORD=test DATA_DIR=../data LLM_BASE_URL=http://localhost:11434/v1 uvicorn main:app --port 8765 --reload)
```

Der Code ist nach Aufgaben geordnet:

| Ort | Inhalt |
| --- | --- |
| `app/api/` | Schnittstellen der App, getrennt nach Einstellungen, Verarbeitung, Legal-Kommentaren und Berichten |
| `app/llm/` | je Aufgabe an das Sprachmodell eine Datei mit Anfrage, Antwortformat und Prüfung der Antwort |
| `app/storage/` | alles, was in `data/` gespeichert wird |
| `app/defaults.py` | Standardtexte: Kriterien, Anatomie-Teile und alle Prompts, die in der Oberfläche änderbar sind |
| `app/templates/` | Aussehen und Umblättern des Management-Berichts |
| `app/static/js/panels/` | aufklappbare Bereiche links |
| `app/static/js/analysis/` | Ablauf einer Auswertung |
| `app/static/js/viewer/` | Ansicht rechts, je Reiter eine Datei |
| `extractor/` | Text aus PDF, Word, Excel und Textdateien auslesen |

`tools/mock_llm.py` ersetzt das LLM beim Ausprobieren der Oberfläche. Das Aussehen steht in `app/static/css/theme.css`.
Der Müllroboter im Hintergrund steckt in `app/static/css/roamer.css` und lässt sich oben rechts ausschalten.
Die Versionsnummer steht in `app/VERSION` und wird bei jeder Änderung hochgezählt. Die Release Notes hinter dem Info-Symbol stehen in
`app/static/release-notes.md` und lassen sich direkt auf GitHub bearbeiten: `## Überschrift`, darunter Punkte mit `- `. Nach dem Speichern auf
`main` baut GitHub neue Images.

Welche Pakete in welcher Version und mit welcher Lizenz in den Images stecken, steht als SBOM (CycloneDX 1.6) in `sbom/`, je Image eine Datei.
GitHub Actions erneuert sie nach jedem Bau auf `main`. In Python-Pakete fest eingebaute Bibliotheken, etwa PDFium, sind nicht einzeln aufgeführt.

## Kubernetes

Chart: `charts/probe-arc`, Argo CD: `argocd/application.yaml`. GitHub Actions baut die Images bei Push auf `main`, lädt sie zu Docker Hub
und trägt den Tag in die Values ein. Nötig sind das Repository, die Secrets `DOCKERHUB_USERNAME` und `DOCKERHUB_TOKEN` und
optional das Kubernetes-Secret `probe-arc-secrets` (`ADMIN_USER`, `ADMIN_PASSWORD`, `LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`). Adresse und Modell stehen in den Values unter `llm`.
Eine Auswertung schickt viele einzelne Anfragen. Das Zeitlimit der Plattform muss für eine einzelne LLM-Antwort reichen.

### Prompts nur für den Admin

Alle sehen die Prompts, ändern kann sie nur der Admin. Das gilt für RFx-Anatomie, Kriterien, Legal-Abgleich und Bericht. Oben rechts schaltet
der Admin den Admin-Modus mit Benutzername und Passwort ein und wieder aus. Beides steht als `ADMIN_USER` (Standard `admin`) und
`ADMIN_PASSWORD` im Kubernetes-Secret, bei Docker Compose in der `.env`. Nach einer Änderung die App neu starten. Ohne Passwort kann niemand
Prompts ändern. Die Anmeldung gilt acht Stunden, höchstens bis zum Neustart der App. Nach fünf Fehlversuchen ist sie eine Minute gesperrt.

**Bekannte Schwäche, für den Prototyp bewusst so gewählt:** Es gibt nur ein gemeinsames Admin-Konto. Das Passwort steht als Klartext in der
Konfiguration der App, es gibt keinen zweiten Faktor, und die App hält nicht fest, wer einen Prompt geändert hat. Für den Prototyp reicht das.
Vor einem produktiven Einsatz sollte eine zentrale Anmeldung mit persönlichen Konten und Rollen an diese Stelle treten.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
