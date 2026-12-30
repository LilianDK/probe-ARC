# probe-ARC

Ausschreibungsunterlagen mit einem lokalen LLM einordnen und in ihre RFx-Anatomie zerlegen. Design und Rahmenbedingungen
stammen aus [quackflow-F14](https://github.com/LilianDK/quackflow-F14).

```
Browser ──► app (FastAPI, :8765) ──► extractor (FastAPI, :8001)   Unterlagen → Text mit Fundstelle
                     ├────────────► lokales LLM /v1/chat/completions und /v1/embeddings
                     └────────────► reranker (llama.cpp, :8080)     Treffer im Chat neu sortieren
```

## Start

```bash
docker login dhi.io         # einmalig, mit kostenlosem Docker-Konto
cp .env.example .env        # LLM_BASE_URL und LLM_MODEL eintragen
docker compose up -d --build
```

App und Extractor bauen auf [Docker Hardened Images](https://docs.docker.com/dhi/) auf. Sie enthalten weder Shell noch apt (pip bringt das Basis-Image mit) und laufen
als Benutzer `nonroot` (65532) statt als root. Unter Linux muss dieser Benutzer in `data/` schreiben dürfen, auch nach einem Update von
einer Version vor 0.17.0: `sudo chown -R 65532:65532 data`. Alternativ in der `.env` `APP_USER` auf den eigenen Benutzer setzen,
zum Beispiel `1000:1000`. Mit Docker Desktop ist nichts zu tun.

Dann http://localhost:8765 öffnen. Läuft quackflow-F14 auf demselben Rechner, in der `.env` einen anderen `APP_PORT` setzen.
Das LLM steht in der `.env`: `LLM_BASE_URL`, `LLM_MODEL` und bei Bedarf `LLM_API_KEY` (Ollama, LM Studio, vLLM oder jede andere
OpenAI-kompatible Schnittstelle). `LLM_JSON_MODE=false` hilft, falls der Server `response_format` nicht kennt, `LLM_VERIFY_SSL=false` bei
selbstsignierten Zertifikaten. Nach einer Änderung `docker compose up -d` ausführen. Das ist die Voreinstellung:
In der Admin-Sicht lassen sich Adresse, Modell und API-Key unter **KI-Verbindung** ohne Neustart überschreiben und dort auch wieder zurücksetzen.

Der Chat braucht zusätzlich ein Embedding-Modell, bei Ollama einmal `ollama pull bge-m3`. Siehe [Chat mit den Unterlagen](#chat-mit-den-unterlagen).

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
   [spotter-ARC](https://github.com/LilianDK/spotter-ARC). Nach der Prüfung lädt man ihn als Datei herunter und in spotter-ARC hoch.
   Das geht auch später, im Opportunity File unter „spotter-ARC“.
9. **Management-Bericht:** Eine HTML-Datei mit zwei Seiten zum Umblättern (Knöpfe, Pfeiltasten, Wischen), im Querformat auf A4 druckbar (bei sehr vielen Angaben mehr als zwei Blätter).
   Seite 1 ist die inhaltliche, Seite 2 die vertragliche Analyse. Beim Herunterladen der Datei für spotter-ARC wird er unter `data/reports/` abgelegt und im Eintrag in
   spotter-ARC verlinkt. Er liegt auch im heruntergeladenen ZIP. Jeder der 19 Bestandteile hat seinen eigenen, änderbaren Prompt.
10. **Chat:** Im Reiter „Chat“ beantwortet die KI Fragen zu den Unterlagen, auch Rückfragen, jede Aussage mit Quelle. Das geht, sobald der
    Text ausgelesen ist, auch während die Auswertung noch läuft.
11. **Opportunity File:** Jede Auswertung wird unter `data/opportunities/` abgelegt und lässt sich als eigene Seite öffnen, als Arbeitsgrundlage für das
    Angebot. Anforderungen, Nachweise, Deliverables und Bieterfragen haben je einen Status und eine Notiz. Die Arbeitsliste zeigt alle gesammelten Angaben,
    nicht nur die höchstens fünf je Bestandteil aus dem Bericht. Vorn steht ein Deckblatt aus Titel und eigenen Feldern. Der Admin legt sie direkt auf
    dem Deckblatt oder unter **Opportunity File: Bid-Deckblatt** auf der Hauptseite an, je mit einer Frage, die der Chat nach der Auswertung beantwortet. Von Hand geänderte Werte bleiben beim
    erneuten Ausfüllen stehen. Das Deckblatt hat zwei Spalten: Je Feld wählt der Admin 1 (links), 2 (rechts) oder 3 (über beide) und sieht rechts, wie das A4-Blatt aussieht. Im Opportunity File zeigt es der Reiter **Deckblatt** mit den Werten.
12. **Arbeitsliste:** Sie steht im Opportunity File und ist nach Kategorien gegliedert, die das Team je Ausschreibung hinzufügt oder entfernt. Nach der Auswertung liest die
    KI alle Unterlagen noch einmal und listet je ausgewählter Kategorie die betroffenen Dokumente und Stellen, mit einer Beschreibung, was zu prüfen und zu klären
    ist. Hat ein Dokument mehrere Stellen, bekommt es dazu eine eigene Zeile. Beschreibungen sind änderbar, ein neuer Durchlauf lässt geänderte stehen und
    behält Einträge mit Status oder Notiz. Anforderungen, Bieterfragen und Vertragsrisiken kommen in die Kategorie, deren Stellen dieselben Absätze nennen, sonst in
    die zu ihrem Teil der RFx-Anatomie, zuletzt unter „Sonstiges“. In der Listenansicht lassen sie sich verschieben.
    Der Status geht von 0 % (identifiziert) über 25 % (in Arbeit), 50 % (in QS) und 80 % (in Freigabe) bis 100 % (fertig), der Fortschritt einer Kategorie ist der
    Mittelwert ihrer Einträge. Wird eine Kategorie entfernt, bleibt Bearbeitetes in einer anderen sichtbar. Eigene Zeilen gehen in jeder Kategorie. Der
    Excel-Export enthält immer die ganze Liste. Name, Kategorien und wonach die KI je Kategorie sucht, ändert der Admin unter **Opportunity File: Arbeitsliste**.
13. **Fragenkatalog:** Unter **Fragenkatalog** hinterlegt der Admin Fragen, die der Chat nach jeder Auswertung beantwortet. Hochladen lassen sich Excel (.xlsx), CSV und
    Text mit einer Frage je Zeile. Die Spalte „Frage“ ist die Frage, „Thema“ gruppiert. Ohne Überschrift zählt die Spalte mit dem meisten Text. Die Antworten stehen mit
    Quelle im Opportunity File. Von Hand geänderte bleiben stehen, auch wenn die Frage aus dem Katalog verschwindet. Ändert sich eine Frage, gilt ihre Antwort wieder als offen.
    Eine Frage kann ein Referenzdokument haben, dessen Text der Admin dort einfügt. Die KI durchsucht ihn getrennt von der Ausschreibung und bekommt von beiden je
    höchstens die Hälfte von `kontext` aus der Steering-Datei. Fehlt der Text, wird die Frage nicht gestellt.
14. **Risikokatalog:** Jedes Opportunity File enthält einen Risikokatalog, den das Team von Hand ausfüllt. Welche Felder ein Risiko hat, legt der Admin unter
    **Risikokatalog: Template** fest: Name, Reihenfolge und Typ (Text ein- oder mehrzeilig, Zahl, Datum, Dropdown mit eigenen Werten). Das Template gilt für alle
    Ausschreibungen. Ändert es sich, bleiben eingetragene Werte erhalten: Passt ein Wert nicht mehr zum Feld oder gibt es das Feld nicht mehr, steht er als früherer Wert
    beim Risiko. Das gilt auch, wenn ein Dropdown-Wert umbenannt wird. Die Risiken aus der Auswertung stehen weiter in eigenen Abschnitten.

Das Menü **Ausschreibungen** in der Kopfzeile führt zu allen abgelegten Opportunity Files.

Teile, Zuordnung und Prompts sind unter **RFx-Anatomie und Prompts** änderbar, die Merkmale der Einstufung unter **Kriterien für RFI und RFP**.
Ändern lassen sie sich nur in der Admin-Sicht. Umgeschaltet wird oben rechts, auf der Hauptseite und im Opportunity File, nach jedem Laden gilt die Nicht-Admin-Sicht, die alles nur anzeigt.
Nach einer Prompt-Änderung lässt sich ein einzelner Teil neu erstellen.

## Chat mit den Unterlagen

Ablauf (RAG):

1. **Einlesen:** Nach dem Auslesen schneidet die App jedes Dokument in überlappende Chunks und berechnet Embeddings. Metadaten je Chunk: Dokument,
   Dateityp, Seite, Abschnitt oder Blatt, Position, Absätze und der Anteil an jedem Teil der RFx-Anatomie, sobald die Absätze zugeordnet sind.
2. **Frage zuordnen:** Die KI formuliert die Frage eigenständig, nennt Suchbegriffe und erkennt die passenden Teile der Anatomie. Gesucht wird dann nur
   dort. Ist die Zuordnung unsicher, bleiben zu wenige Chunks oder findet sich dort keine Antwort, wird überall gesucht.
3. **Suchen:** Embeddings (Bedeutung) und BM25 (Wörter) laufen zusammen, danach sortiert der Reranker die besten Chunks neu.
4. **Antworten:** Die besten Chunks gehen an das Sprachmodell. Passen die Unterlagen ganz in eine Anfrage, entfällt die Suche.

| Was | Wo |
| --- | --- |
| Embedding-Modell | Helm-Values `embedding`, lokal `EMBED_MODEL`, `EMBED_BASE_URL`, `EMBED_API_KEY`. Standard: `bge-m3` auf dem Server des Sprachmodells |
| Reranker | Helm-Values `reranker`, lokal `RERANK_MODEL`, `RERANK_BASE_URL`, `RERANK_API_KEY`. Standard: `bge-reranker-v2-m3` als eigener Dienst |
| Chunk-Größe, Overlap, Gewichtung, Top x, Filter, Token-Grenzen | Steering-Datei [`charts/probe-arc/steering.toml`](charts/probe-arc/steering.toml) |
| System-Prompt | Oberfläche, **Chat mit den Unterlagen**, in der Admin-Sicht |

- Ollama hat keine Rerank-Schnittstelle. Deshalb startet der Chart (`reranker.deploy: true`) bzw. Docker Compose einen kleinen llama.cpp-Server. Er rechnet auf
  der CPU, darf bis zu 3 GB Speicher nutzen und lädt beim Start rund 640 MB von `huggingface.co`. Ohne diesen Zugang einen eigenen Server mit `/rerank` eintragen,
  zum Beispiel vLLM (`reranker.deploy: false` und `reranker.baseUrl`).
- Fällt das Embedding-Modell oder der Reranker aus, antwortet der Chat ohne diese Stufe und sagt es unter der Antwort.
- Embeddings liegen nur im Arbeitsspeicher. Nach einem Neustart oder einem anderen Modell werden sie bei der nächsten Frage neu berechnet.
- `app/static/js/chat.js` ist ein eigenständiger Baustein und lässt sich mit `mountChat(element, …)` auch auf anderen Seiten einbinden.

## Grenzen

- Der Chat sieht nur die gefundenen Chunks. Fragen, die eine vollständige Liste verlangen („alle Muss-Anforderungen“), beantwortet er womöglich lückenhaft.
- Geprüft ist, dass die Quelle einer Chat-Antwort existiert, nicht, ob die KI sie richtig wiedergibt. Text in den Unterlagen kann Antworten beeinflussen.
- Prozentwerte an Chunks sind Textanteile. Die Sicherheit bei erkannten Teilen ist eine Selbsteinschätzung der KI. Beides sind keine Wahrscheinlichkeiten.
- Token im Chat sind geschätzt.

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
- Ein Opportunity File enthält Auswertung, Notizen und den ausgelesenen Text der Unterlagen im Klartext, nicht die Originaldateien. Es ist für alle Nutzer der
  Installation sichtbar und von ihnen änderbar und löschbar. Der Chatverlauf wird nicht gespeichert.
- Auf dem Deckblatt ist geprüft, dass die Quelle existiert, nicht, ob die Antwort stimmt. Jedes Feld kostet bei der Auswertung bis zu drei zusätzliche KI-Anfragen, bei erweiterter Suche mehr.
- Der Fragenkatalog hat höchstens 500 Fragen. Jede kostet so viele KI-Anfragen wie ein Feld des Deckblatts, mit Referenzdokument eine mehr. Texte der Referenzdokumente liegen
  im Klartext in `data/question_catalog.json` und sind für alle Nutzer der Installation sichtbar.
- Ein Risikokatalog hat höchstens 1000 Einträge, das Template höchstens 50 Felder. Der Katalog wird nicht von der KI befüllt und steht nicht im Excel-Export der Arbeitsliste.
- Neu auswerten geht nur, solange die Ausschreibung in der Liste der Hauptseite steht. Nach dem Neuladen die Unterlagen erneut hochladen, das ergibt ein neues Opportunity File.
- Nach einer neuen Auswertung können Einträge anders lauten. Ihr Status und ihre Notizen stehen dann weiter in der Arbeitsliste, mit dem Vermerk „frühere Auswertung“.
- Es gibt keine Anmeldung. Einstellungen gelten für alle Nutzer der Installation.
- **Bekannte Schwäche, für den Prototyp bewusst so gewählt:** Admin-Sicht und Nicht-Admin-Sicht trennen nur die Ansichten, sie sind kein Schutz.
  Jeder kann ohne Passwort zur Admin-Sicht wechseln, der Server prüft keine Rolle, und es wird nicht festgehalten, wer einen Prompt geändert
  hat. Vor einem produktiven Einsatz sollte die Rolle aus der Anmeldung der übergeordneten App kommen und auf dem Server geprüft werden.
- probe-ARC und spotter-ARC sprechen nicht direkt miteinander. Der Eintrag geht als Datei hinüber: hier herunterladen, in spotter-ARC (ab 0.10.0) unter „Datei aus probe-ARC“ hochladen.
- Die unter **KI-Verbindung** eingetragene Verbindung liegt samt API-Key im Klartext in `data/llm_connection.json`, lesbar nur für den Benutzer der App. Die Oberfläche
  bekommt den Key nie zurück, und bei einer neuen Adresse wird er verworfen. Weil es keine Anmeldung gibt, kann aber jeder mit Zugang zur Oberfläche die Adresse
  ändern. Die Texte der Unterlagen gehen dann dorthin. Wer das nicht will, muss den Zugang zur App beschränken.
- Embeddings und Reranker nutzen weiter die Adressen aus der Konfiguration, auch wenn unter **KI-Verbindung** ein anderes Sprachmodell steht.
- Die `data/llm.json` aus Versionen bis 0.2.0 wird nicht gelesen und beim Start gelöscht.
- Ist Langfuse aktiviert, gehen Dokumentinhalte dorthin, außer mit `LANGFUSE_LOG_CONTENT=false`.
- Lange Unterlagen werden in Pakete von `LLM_CHUNK_CHARS` Zeichen geteilt. Bei Ollama sollte `OLLAMA_CONTEXT_LENGTH` mindestens 16384 sein.

## Entwicklung

```bash
pip install -r extractor/requirements.txt -r app/requirements.txt pytest
python -m pytest tests
(cd extractor && uvicorn main:app --port 8001) &
(cd app && DATA_DIR=../data LLM_BASE_URL=http://localhost:11434/v1 uvicorn main:app --port 8765 --reload)
```

Der Code ist nach Aufgaben geordnet:

| Ort | Inhalt |
| --- | --- |
| `app/api/` | Schnittstellen der App, je Aufgabe eine Datei. Hier steht nur, was HTTP betrifft |
| `app/models/` | Datenmodelle der Schnittstellen |
| `app/llm/` | je Aufgabe an das Sprachmodell eine Datei mit Anfrage, Antwortformat und Prüfung der Antwort, dazu die Suche für den Chat (`retrieval.py`) |
| `app/chunks.py`, `app/search.py`, `app/steering.py` | Chunks, hybride Suche und Steering-Datei für den Chat |
| `app/documents/` | Dateien zum Herunterladen: Word, Excel, ZIP und Management-Bericht (Aussehen: `templates/`) |
| `app/storage/` | alles, was in `data/` gespeichert wird: Einstellungen, Opportunity Files, Legal-Kommentare und Berichte |
| `app/defaults.py` | Standardtexte: Kriterien, Anatomie-Teile und alle Prompts, die in der Oberfläche änderbar sind |
| `app/static/js/panels/` | aufklappbare Bereiche links, Gemeinsames in `editor.js` |
| `app/static/js/analysis/` | Ablauf einer Auswertung |
| `app/static/js/viewer/` | Ansicht rechts, je Reiter eine Datei |
| `app/static/js/chat.js`, `ask.js` | Chat als eigenständiger Baustein: Anzeige und Ablauf einer Frage |
| `app/static/js/opportunity/` | eigene Seite eines Opportunity Files (`opportunity.html`), die Arbeitsliste in `worklist/` |
| `extractor/` | Text aus PDF, Word, Excel und Textdateien auslesen |

`tools/mock_llm.py` ersetzt das LLM beim Ausprobieren der Oberfläche. Das Aussehen steht in `app/static/css/theme.css`.
Der Müllroboter im Hintergrund steckt in `app/static/css/roamer.css` und lässt sich oben rechts ausschalten.
Die Versionsnummer steht in `app/VERSION` und wird bei jeder Änderung hochgezählt. Die Release Notes hinter dem Info-Symbol stehen in
`app/static/release-notes.md` und lassen sich direkt auf GitHub bearbeiten: `## Überschrift`, darunter Punkte mit `- `. Nach dem Speichern auf
`main` baut GitHub neue Images.

Welche Pakete in welcher Version und mit welcher Lizenz in den Images stecken, steht als SBOM (CycloneDX 1.6) in `sbom/`, je Image eine Datei:
App, Extractor und das fremde Image des Rerankers (llama.cpp). GitHub Actions erneuert sie nach jedem Bau auf `main`. Nicht darin stehen
in Python-Pakete fest eingebaute Bibliotheken, etwa PDFium, und Modelle: das des Rerankers, das beim Start geladen wird, und die auf dem Server des Sprachmodells.

## Kubernetes

Chart: `charts/probe-arc`, Argo CD: `argocd/application.yaml`. GitHub Actions baut die Images bei Push auf `main`, lädt sie zu Docker Hub
und trägt den Tag in die Values ein. Nötig sind das Repository, die Secrets `DOCKERHUB_USERNAME` und `DOCKERHUB_TOKEN` (gilt auch für die Basis-Images auf `dhi.io`) und
optional das Kubernetes-Secret `probe-arc-secrets` (`LLM_API_KEY`, `EMBED_API_KEY`, `RERANK_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`). Adresse und Modell stehen in den Values unter `llm`, in der Oberfläche lassen sie sich überschreiben.
Eine Auswertung schickt viele einzelne Anfragen. Das Zeitlimit der Plattform (HTTPRoute oder Gateway, nicht Teil dieses Charts)
muss für eine einzelne LLM-Antwort reichen. Sonst bricht das Gateway mit „Fehler 504“ ab, obwohl die App selbst bis zu `llm.timeout` Sekunden wartet.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
