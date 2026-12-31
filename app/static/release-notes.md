## 0.19.0 (31.12.2026)
- Neu: Was Menschen eintragen, gibt es jetzt auf Deutsch und Englisch. Wer einen Text in einer Sprache ändert, überschreibt damit die andere Fassung. Das eigene Sprachmodell übersetzt im Hintergrund und holt nach, was ohne Verbindung liegen bleibt
- Das gilt im Opportunity File für Deckblatt, Antworten im Fragenkatalog, Risiken, Notizen und Beschreibungen der Prüfliste, dazu für Deckblattfelder, Fragenkatalog, Kategorien und das Template des Risikokatalogs
- Unter „Übersetzungen“ steht zu jeder Übersetzung Quelle, Richtung, Zeitpunkt, Modell und Version der Anweisung
- Die KI bekommt Fragen weiterhin genau in dem Wortlaut, den jemand geschrieben hat. Ihre eigenen Texte, Kriterien und Prompts werden nicht übersetzt
- Pakete unverändert

## 0.18.0 (31.12.2026)
- Neu: Die ganze Anwendung gibt es jetzt auch auf Englisch. Der Knopf „EN“ oder „DE“ oben rechts schaltet die Sprache um, der Browser merkt sich die Wahl. Auswertungen bleiben in der Sprache, in der die KI sie geschrieben hat
- Pakete unverändert

## 0.17.2 (31.12.2026)
- An der Bedienung ändert sich nichts. Im Quellcode steht jetzt an jedem Datenfeld, was es bedeutet. Der Datenkatalog von KIMS-F14 liest das dort aus
- Pakete unverändert

## 0.17.1 (30.12.2026)
- Oben auf jeder Seite steht jetzt der Hinweis, dass probe-ARC ein Prototyp ist und gerade nutzerzentrierte Tests laufen
- Pakete unverändert

## 0.17.0 (30.12.2026)
- Sicherheit: App und Extractor laufen jetzt auf gehärteten Docker-Images (Docker Hardened Images), wie bei Bloodhound. Sie enthalten keine Shell und kein apt (die Paketverwaltung von Debian) und laufen nicht mehr als root. Pythons pip bringt das Basis-Image weiterhin mit
- Im Cluster ist nichts umzustellen. Wer probe-ARC mit Docker Compose unter Linux betreibt, muss den Ordner `data` einmal für den neuen Benutzer freigeben, die Schritte stehen in der README
- Zum Selberbauen ist einmal `docker login dhi.io` nötig, mit einem kostenlosen Docker-Konto
- Python-Pakete der App unverändert. Die Systempakete kommen jetzt aus dem gehärteten Debian 13

## 0.16.1 (30.12.2026)
- Große PDFs: Das Auslesen braucht jetzt auch bei 300 dicht beschriebenen Seiten nur rund 100 MB Speicher statt fast 4 GB. Vorher konnte der Extractor schon bei etwa 80 solchen Seiten abstürzen. Es geht auch etwas schneller, und für sehr große Dateien ist bis zu zehn Minuten Zeit statt zwei
- Eine laufende Auswertung übersteht den Neustart der App bei einem Update: Sie wartet bis zu fünf Minuten, zeigt „probe-ARC startet neu, es geht gleich weiter“ und macht an derselben Stelle weiter. Vorher brach sie mit „Fehler 503“ ab. Große Unterlagen traf das eher, weil ihre Auswertung länger läuft
- Was von Hand gespeichert oder neu angelegt wird, wiederholt die App nicht von selbst. Dort steht dann, dass sie gerade neu startet
- Pakete unverändert

## 0.16.0 (30.12.2026)
- Neu: Der Eintrag für spotter-ARC wird jetzt als Datei heruntergeladen und in spotter-ARC unter „Datei aus probe-ARC“ hochgeladen. Das ersetzt die direkte Übertragung, eine Verbindung zwischen den Anwendungen ist nicht mehr nötig. Dafür braucht es spotter-ARC ab 0.10.0
- Das geht direkt nach der Auswertung und später im Opportunity File. Der Management-Bericht ist wie bisher verlinkt
- Die Einstellungen `SPOTTER_URL` und `spotter.baseUrl` entfallen
- Pakete unverändert

## 0.15.1 (25.12.2026)
- Gespeicherte Ausschreibungen lassen sich jetzt auch später an spotter-ARC übertragen: Im Opportunity File, das sich über das Menü „Ausschreibungen“ öffnet, gibt es dafür den Abschnitt „spotter-ARC“. Bisher ging das nur direkt nach der Auswertung
- Wie bisher sind die Angaben vorausgefüllt und änderbar, und angelegt wird erst mit OK. Das geht in beiden Sichten
- Pakete unverändert

## 0.15.0 (25.12.2026)
- Neu: Unter „KI-Verbindung“ trägt der Admin Adresse, Modell und API-Key eines Sprachmodells ein. Das gilt sofort und ohne Neustart für alle, auch nach einem Update. „Auf Konfiguration zurücksetzen“ stellt das voreingestellte Modell wieder her
- Der API-Key wird nach dem Speichern nicht mehr angezeigt und nur an die Adresse geschickt, für die er eingetragen wurde
- „Fehler 504“ nennt jetzt die Ursache: Das Sprachmodell hat länger gebraucht, als das Gateway vor probe-ARC wartet
- Modelle, die keine Temperatur annehmen, funktionieren ebenfalls
- Pakete unverändert

## 0.14.1 (24.12.2026)
- Kopfzeile: Das Info-Icon neben der Versionsnummer ist jetzt genauso hoch wie die Nummer und steht auf derselben Linie. Es bleibt gut anklickbar
- Pakete unverändert

## 0.14.0 (24.12.2026)
- Bid-Deckblatt als A4-Blatt auf der rechten Seite: Beim Anlegen und Ändern der Felder sieht der Admin dort, wie es aussieht. Jede Eingabe erscheint sofort. Das ersetzt die kleine Vorschau neben den Feldern
- Im Opportunity File gibt es rechts den Reiter „Deckblatt“ für alle, mit den Werten der Ausschreibung
- Pakete unverändert

## 0.12.0 (24.12.2026)
- Bid-Deckblatt in zwei Spalten: Der Admin gibt jedem Feld eine 1 (linke Spalte), 2 (rechte Spalte) oder 3 (über beide Spalten). Eine Vorschau zeigt dabei, wie die Felder auf dem A4-Blatt stehen
- Bildschirm und Ausdruck folgen dieser Anordnung, gedruckt wird auf A4. Auf schmalen Bildschirmen stehen die Felder untereinander
- Vorhandene Felder stehen zunächst abwechselnd links und rechts
- Pakete unverändert

## 0.10.0 (24.12.2026)
- Bid-Deckblatt direkt im Opportunity File anlegen: In der Admin-Sicht gibt es dort jetzt „Deckblatt anlegen“ und „Deckblatt bearbeiten“. Die Felder gelten weiter für alle Ausschreibungen
- Auch im Opportunity File lässt sich oben rechts zwischen Admin- und Nicht-Admin-Sicht wechseln
- Auf der Hauptseite sind „Bid-Deckblatt“ und „Arbeitsliste“ zwei eigene Abschnitte, vorher standen die Felder des Deckblatts unter den Kategorien
- Pakete unverändert

## 0.9.1 (24.12.2026)
- Der gesamte Code von App und Oberfläche ist neu geordnet: kleinere Dateien, weniger Doppeltes. Bedienung und Ergebnisse bleiben gleich, gespeicherte Ausschreibungen und Einstellungen gelten weiter
- Chat: Die Suche in sehr großen Unterlagen hält die App nicht mehr an, andere können währenddessen weiterarbeiten. Sie ist auch schneller und findet dasselbe wie vorher
- Die SBOM umfasst jetzt auch das Image des Rerankers
- Pakete unverändert

## 0.9.0 (24.12.2026)
- Neu: Risikokatalog in jedem Opportunity File. Das Team trägt Risiken von Hand ein, jede Eingabe wird sofort gespeichert und gilt für alle
- Der Admin legt im Template fest, welche Felder ein Risiko hat und welchen Typ: Text, Zahl, Datum oder Dropdown mit eigenen Werten. Ein Vorschlag mit acht Feldern ist schon angelegt
- Ändert sich das Template, geht nichts verloren: Was nicht mehr passt, bleibt beim Risiko als früherer Wert sichtbar
- Pakete unverändert

## 0.8.0 (23.12.2026)
- Neu: Fragenkatalog. Der Admin lädt ihn als Excel, CSV oder Text hoch oder trägt die Fragen von Hand ein, auf Wunsch nach Themen gruppiert
- Nach jeder Auswertung beantwortet der Chat die Fragen aus den Unterlagen. Die Antworten stehen mit Quelle im Opportunity File und sind von Hand änderbar. Die Auswertung dauert dadurch je Frage länger
- Eine Frage kann ein Referenzdokument haben: Der Admin fügt dessen Text direkt bei der Frage ein. Quellen daraus heißen [R1] und sind von denen der Ausschreibung getrennt. In den Chat zur Ausschreibung kommt der Text nicht
- Eine Platzhalter-Frage mit Referenzdokument ist schon angelegt. Solange der Text fehlt, wird sie nicht gestellt
- Pakete unverändert

## 0.7.0 (23.12.2026)
- Jedes Opportunity File beginnt mit einem Deckblatt: Der Admin legt die Felder an, je mit einer Frage. Der Chat füllt sie aus den Unterlagen, mit Quelle und von Hand änderbar. Zu Beginn gibt es keine Felder
- Arbeitsliste nach Kategorien, von „Vertragliche Bedingungen“ bis „Sonstiges“, oder als Tabelle. Kategorien lassen sich je Ausschreibung hinzufügen und entfernen, ohne dass Bearbeitetes verloren geht. Name und Kategorien ändert der Admin
- Je Kategorie listet die KI betroffene Dokumente und Stellen und beschreibt, was zu prüfen und zu klären ist, mit Quelle und von Hand änderbar. Die Auswertung dauert dadurch länger, weil die KI alle Unterlagen ein weiteres Mal liest
- Status mit Farbe statt Haken: 0 % identifiziert, 25 % in Arbeit, 50 % in QS, 80 % in Freigabe, 100 % fertig. Daraus ergibt sich der Fortschritt je Kategorie. Vorhandene Haken werden zu 100 %
- Eigene Zeilen in jeder Kategorie, zum Beispiel Partner, Referenzen, Personen oder Aufgaben
- Export der Arbeitsliste als Excel-Datei, mit den Farben des Status
- Neues Paket in der App: openpyxl 3.1.5 für den Excel-Export, bisher nur im Extractor

## 0.6.0 (23.12.2026)
- Neu: Zu jeder Ausschreibung entsteht nach der Auswertung ein Opportunity File, eine eigene Seite als Arbeitsgrundlage für das Angebot: Auftrag, Termine, Bewertungskriterien, Arbeitsliste, Bieterfragen, Vertragsrisiken und RFx-Anatomie
- Anforderungen, Nachweise und Bieterfragen lassen sich dort abhaken und mit Zuständigkeit oder Notiz versehen, gemeinsam für alle
- Der Chat mit den Unterlagen ist auch im Opportunity File da
- Neues Menü „Ausschreibungen“ in der Kopfzeile mit allen bisher ausgewerteten Ausschreibungen, auch nach dem Neuladen
- Neu gespeichert wird dafür der ausgelesene Text der Unterlagen, sichtbar für alle Nutzer der Installation. Die Originaldateien werden nicht gespeichert.
- Pakete unverändert

## 0.5.0 (23.12.2026)
- Neuer Reiter „Chat“: Fragen zu den hochgeladenen Unterlagen stellen, jede Aussage verweist auf ihre Textstelle
- Die Unterlagen werden beim Hochladen in überlappende Chunks geschnitten und eingebettet. Jeder Chunk kennt Dokument, Seite oder Abschnitt, Position und seinen Anteil an den Teilen der RFx-Anatomie
- Die KI erkennt, zu welchen Teilen der Anatomie eine Frage gehört, und sucht zuerst dort: hybrid mit Embeddings und BM25, danach sortiert ein Reranker
- Der System-Prompt des Chats ist sichtbar und in der Admin-Sicht änderbar
- Neue [Steering-Datei](https://github.com/LilianDK/probe-ARC/blob/main/charts/probe-arc/steering.toml) für Chunk-Größe, Overlap, Gewichtung, Top x und Token-Grenzen
- Vor dem Einsatz: Embedding-Modell bge-m3 auf dem KI-Server bereitstellen. Der Reranker läuft als neuer, dritter Dienst mit llama.cpp und lädt sein Modell beim Start von Hugging Face
- Python-Pakete unverändert. Das Image des Rerankers ist nicht Teil der SBOM

## 0.4.1 (22.12.2026)
- Zwei Sichten, umschaltbar oben rechts: Nicht-Admin (Standard) sieht Prompts und Kriterien, Admin kann sie auch ändern
- Bekannte Schwäche: Der Wechsel geht ohne Passwort und ist kein Schutz. Für den Prototyp reicht das.

## 0.3.6 (22.12.2026)
- Schreibende Aufrufe von fremden Webseiten werden abgelehnt
- Pakete aktualisiert: FastAPI mit Starlette, python-multipart und pdfplumber mit pdfminer.six

## 0.3.5 (22.12.2026)
- Zu jeder Version entsteht automatisch eine [Stückliste (SBOM)](https://github.com/LilianDK/probe-ARC/tree/main/sbom) mit allen Paketen, Versionen und Lizenzen
- Alle Funktionen als User Stories, am Ende dieser Release Notes

## 0.3.4 (22.12.2026)
- Code neu aufgeteilt und aufgeräumt. Oberfläche, Prompts und Ergebnisse bleiben gleich.

## 0.3.3 (22.12.2026)
- Neues Symbol im Browser-Tab: der Müllroboter im selben Stil wie firefly-ARC

## 0.3.2 (22.12.2026)
- Ein Müllroboter fährt durch den Hintergrund und ist auch das neue Symbol im Browser-Tab. Oben rechts lässt er sich ausschalten.
- Release Notes über das Info-Symbol neben der Versionsnummer

## 0.3.1 (22.12.2026)
- Eine früher in der Oberfläche gespeicherte KI-Verbindung wird beim Start gelöscht

## 0.3.0 (22.12.2026)
- Die KI-Verbindung wird nur noch in der Konfiguration eingestellt

## 0.2.0 (22.12.2026)
- Management-Bericht mit inhaltlicher und vertraglicher Analyse zum Umblättern
- Eigener, änderbarer Prompt für jeden Bestandteil des Berichts
- Link zum Bericht im Eintrag von spotter-ARC

## Funktionsumfang als User Stories
Alle Funktionen, die in der Anwendung stecken (Stand 0.3.4), so beschrieben, als würden sie als Anforderungen in eine Eigenentwicklung gehen. Die Rollen sind Annahmen, denn die Anwendung kennt keine Benutzerrollen: **Bid-Management** bearbeitet Ausschreibungen, **Vertragsprüfung** liest die Vertragsbedingungen, **Management** entscheidet über die Teilnahme, **Betrieb** stellt die Anwendung bereit.

## A. Unterlagen hochladen
- **A1 Dateien hochladen:** Als Bid-Management möchte ich PDF, Word, Excel und Textdateien per Ziehen oder Klicken hochladen, damit ich ohne Vorarbeit starten kann. Fertig, wenn .pdf, .docx, .xlsx, .txt, .md und .csv angenommen, andere Dateitypen mit Hinweis abgelehnt werden und die Auswertung von selbst beginnt.
- **A2 ZIP hochladen:** Als Bid-Management möchte ich ein ZIP-Archiv hochladen, damit ich Vergabeunterlagen nicht einzeln entpacken muss. Fertig, wenn Unterordner und ZIPs im ZIP (bis zwei Ebenen tief) gelesen und übersprungene Dateien mit Grund genannt werden.
- **A3 Dateien zusammenfassen:** Als Bid-Management möchte ich, dass zusammengehörige Dateien als eine Ausschreibung gelten, damit ich ein gemeinsames Ergebnis bekomme. Fertig, wenn jedes ZIP und jede gemeinsame Auswahl von Einzeldateien genau eine Ausschreibung ergibt.
- **A4 Text mit Fundstelle auslesen:** Als Bid-Management möchte ich zu jedem Text die Fundstelle sehen, damit ich ihn im Original wiederfinde. Fertig, wenn bei PDF die Seite, bei Word die Überschrift, bei Excel das Blatt und bei Text der Zeilenbereich angegeben ist.
- **A5 Grenzen beim Upload:** Als Betrieb möchte ich große Uploads begrenzen, damit der Server stabil bleibt. Fertig, wenn Dateien über dem einstellbaren Limit (Standard 50 MB) abgelehnt werden und ein ZIP höchstens 500 Dateien und 100 MB entpackt liefert.

## B. Auswertung steuern
- **B1 Fortschritt sehen:** Als Bid-Management möchte ich sehen, welcher Schritt gerade läuft, damit ich die Wartezeit einschätzen kann. Fertig, wenn die Tabelle je Ausschreibung Einstufung, Zahl der Textstellen und den aktuellen Schritt zeigt.
- **B2 Mehrere Ausschreibungen:** Als Bid-Management möchte ich mehrere Ausschreibungen hintereinander hochladen, damit ich nicht auf jede warten muss. Fertig, wenn sie nacheinander abgearbeitet werden und ich zwischen den Ergebnissen wechseln kann.
- **B3 Teilfehler überstehen:** Als Bid-Management möchte ich trotz einzelner Fehler ein Ergebnis bekommen, damit nicht die ganze Auswertung verloren ist. Fertig, wenn nicht lesbare Dateien und unbrauchbare KI-Antworten als Hinweis erscheinen und der Rest weiterläuft. Nur ein Ausfall des KI-Servers bricht ab.
- **B4 Wiederholen und leeren:** Als Bid-Management möchte ich eine Auswertung neu starten oder die Liste leeren, damit ich nach Änderungen sauber beginne. Fertig, wenn „Neu auswerten“ alles neu berechnet und „Leeren“ laufende Auswertungen beendet.

## C. Einstufung RFI oder RFP
- **C1 Einstufen:** Als Bid-Management möchte ich wissen, ob eine Ausschreibung eher RFI oder eher RFP ist, damit ich den Aufwand richtig plane. Fertig, wenn das Ergebnis „eher RFI“, „eher RFP“ oder „nicht eindeutig“ lautet.
- **C2 Begründung mit Belegen:** Als Bid-Management möchte ich eine Begründung mit zitierten Textstellen, damit ich die Einstufung nachvollziehen kann. Fertig, wenn jeder Beleg Zitat, Dokument, Fundstelle und Richtung nennt und entscheidende von weiteren Belegen getrennt sind.
- **C3 Zitate prüfen:** Als Bid-Management möchte ich nur echte Zitate sehen, damit ich keiner erfundenen Stelle vertraue. Fertig, wenn jedes Zitat im Original gesucht und sonst verworfen wird und die Zahl der verworfenen Stellen angezeigt wird.
- **C4 Warnung bei Zweifeln:** Als Bid-Management möchte ich gewarnt werden, wenn die Einstufung wackelt, damit ich genauer hinsehe. Fertig, wenn ein Hinweis erscheint, sobald die Begründung keinen Beleg nennt oder von der Mehrheit der Textstellen abweicht.
- **C5 Kriterien ändern:** Als Bid-Management möchte ich die Kriterien für RFI und RFP ansehen und ändern, damit sie zu unserem Verständnis passen. Fertig, wenn Änderungen ab der nächsten Auswertung gelten und sich auf den Standard zurücksetzen lassen.

## D. RFx-Anatomie
- **D1 Abschnittsweise zerlegen:** Als Bid-Management möchte ich die Unterlagen nach Themen aufgeteilt bekommen, damit ich auch in einem einzigen großen Dokument schnell finde, was ich brauche. Fertig, wenn jeder Absatz einem oder mehreren Teilen zugeordnet ist und der Rest unter „Nicht zugeordnet“ steht.
- **D2 Vorgegebene Teile:** Als Bid-Management möchte ich mit fertigen Teilen starten, damit ich nichts einrichten muss. Fertig, wenn Hinweise zur Teilnahme, Leistungsbeschreibung, Vertragsbedingungen, Preise und Vergütung sowie Eignung und Bewertung vorhanden sind.
- **D3 Zusammenfassung und Deutung:** Als Bid-Management möchte ich je Teil lesen, was drinsteht und was es bedeutet, damit ich nicht alles selbst lesen muss. Fertig, wenn beides getrennt erscheint und jede Aussage auf ihre Quellen verweist oder als „ohne Quelle“ markiert ist.
- **D4 Teile und Prompts anpassen:** Als Bid-Management möchte ich Teile hinzufügen, umbenennen und entfernen und ihre Prompts ändern, damit die Auswertung zu unseren Ausschreibungen passt. Fertig, wenn Beschreibung und Prompts für Zusammenfassung, Fragen und Prüfung je Teil bearbeitbar und zurücksetzbar sind.
- **D5 Einzelnen Teil neu erstellen:** Als Bid-Management möchte ich nach einer Prompt-Änderung nur einen Teil neu erstellen, damit ich nicht auf die ganze Auswertung warte. Fertig, wenn die anderen Teile unverändert bleiben.

## E. Bieterfragen
- **E1 Fragenkatalog je Teil:** Als Bid-Management möchte ich zu unklaren, widersprüchlichen oder fehlenden Angaben fertige Bieterfragen, damit ich sie nach Prüfung an den Auftraggeber schicken kann. Fertig, wenn jede Frage Thema, Grund und Fundstelle hat und ohne weiteren Zusammenhang verständlich ist.
- **E2 Unnötige Fragen vermeiden:** Als Bid-Management möchte ich keine doppelten oder schon beantworteten Fragen, damit der Katalog kurz bleibt. Fertig, wenn Aussagen aus den anderen Teilen berücksichtigt und gleiche Fragen aus langen Teilen zusammengefasst werden.

## F. Kritische Vertragsprüfung
- **F1 Ungünstige Ziffern finden:** Als Vertragsprüfung möchte ich ungünstige Ziffern wie Pönalen und unbegrenzte Haftung markiert bekommen, damit ich weiß, was ich genau lesen muss. Fertig, wenn jeder Befund Risiko (hoch, mittel, niedrig), Problem und geprüften Wortlaut zeigt, dazu die Ziffer, sofern sie im Text steht, und hohe Risiken oben stehen.
- **F2 Umgang mit dem Risiko:** Als Vertragsprüfung möchte ich zu jedem Befund konkrete Handlungsmöglichkeiten, damit ich nicht nur das Problem kenne. Fertig, wenn Wege zum Vermeiden, Vermindern, Übertragen oder Akzeptieren vorgeschlagen werden.
- **F3 Prüfung auf andere Teile ausweiten:** Als Vertragsprüfung möchte ich auch andere Teile kritisch prüfen lassen, damit versteckte Risiken auffallen. Fertig, wenn ein Teil geprüft wird, sobald er einen Prüf-Prompt hat, und sonst nicht.

## G. Abgleich mit früheren Legal-Kommentaren
- **G1 Alte Kommentare einlesen:** Als Vertragsprüfung möchte ich Kommentare aus früheren Prüfungen hochladen, damit bekannte Schmerzpunkte nicht neu gesucht werden müssen. Fertig, wenn Einwände aus Text und PDF-Kommentaren mit geprüftem Zitat gespeichert werden, die Datei selbst aber nicht.
- **G2 Je Organisation verwalten:** Als Vertragsprüfung möchte ich Einwände je Organisation ansehen und entfernen, weil jede andere Punkte beanstandet. Fertig, wenn ich beim Abgleich alle, eine oder keine Organisation wählen kann.
- **G3 Einsprüche vorhersagen:** Als Vertragsprüfung möchte ich vorher wissen, bei welchen Ziffern Legal voraussichtlich widerspricht, damit ich früh reagieren kann. Fertig, wenn jede Vorhersage Wahrscheinlichkeit, erwarteten Einwand, Risiko, Handlungsmöglichkeiten und den früheren Einwand nennt, auf dem sie beruht.
- **G4 Prompt ändern:** Als Vertragsprüfung möchte ich den Prompt für den Abgleich sehen und ändern, damit ich steuern kann, worauf geachtet wird. Fertig, wenn er gespeichert und auf den Standard zurückgesetzt werden kann.

## H. Überblick und Management-Bericht
- **H1 Worum geht es:** Als Management möchte ich eine kurze Zusammenfassung der ganzen Ausschreibung, damit ich sie schnell einordnen kann. Fertig, wenn sie sagt, wer was wozu, in welchem Umfang und bis wann sucht, soweit das in den Unterlagen steht.
- **H2 Bericht mit zwei Seiten:** Als Management möchte ich einen Bericht mit einer inhaltlichen und einer vertraglichen Seite, damit ich über die Teilnahme entscheiden kann. Fertig, wenn er sich mit Knöpfen, Pfeiltasten und Wischen umblättern, auf A4 drucken und ohne die Anwendung öffnen lässt.
- **H3 Inhalte des Berichts:** Als Management möchte ich die entscheidenden Punkte auf einen Blick, damit ich nicht die Einzelauswertungen lesen muss. Fertig, wenn 19 Bestandteile von Aufgabe, Scope und Terminen bis Haftung, Vertragsstrafen und Kündigung mit je höchstens fünf Einträgen und Quellen erscheinen.
- **H4 Unsichere Zahlen erkennen:** Als Management möchte ich sehen, welche Zahlen nicht belegt sind, damit ich nicht auf falscher Grundlage entscheide. Fertig, wenn „Zahl prüfen“ erscheint, sobald eine Zahl in der angegebenen Quelle nicht vorkommt.
- **H5 Prompts des Berichts ändern:** Als Bid-Management möchte ich jeden Bestandteil mit eigenem Prompt steuern, damit der Bericht zu unseren Entscheidungen passt. Fertig, wenn sich die Prompts zurücksetzen lassen und der Bericht einzeln neu erstellt werden kann.

## I. Eintrag in spotter-ARC
- **I1 Eintrag vorschlagen:** Als Bid-Management möchte ich einen ausgefüllten Vorschlag für spotter-ARC, damit ich nichts abtippe. Fertig, wenn Titel, Auftraggeber, Abgabefrist, Volumen und Notiz vorbelegt sind, soweit bekannt, und sich ändern lassen.
- **I2 Als Datei übergeben:** Als Bid-Management möchte ich den geprüften Eintrag als Datei herunterladen und in spotter-ARC hochladen, damit die Übergabe ohne Verbindung zwischen den Anwendungen klappt. Fertig, wenn spotter-ARC die Datei annimmt und einen schon vorhandenen Titel ablehnt.
- **I3 Bericht verlinken:** Als Management möchte ich den Bericht aus spotter-ARC öffnen, damit ich ihn nicht suchen muss. Fertig, wenn er beim Herunterladen unter einer nicht erratbaren Adresse abgelegt und im Eintrag verlinkt wird.

## J. Quellen und Dokumente
- **J1 Zur Textstelle springen:** Als Bid-Management möchte ich von jeder Quelle direkt ins Original springen, damit ich Aussagen schnell prüfe. Fertig, wenn bei PDF die richtige Seite und bei anderen Dateien der Text mit markierter Stelle erscheint.
- **J2 Dokumente herunterladen:** Als Bid-Management möchte ich alle Ergebnisse als Dateien, damit ich sie weitergeben und bearbeiten kann. Fertig, wenn ein ZIP mit einem Ordner je Teil und Word-Dateien für Auswertung, Fragenkatalog, kritische Prüfung und Legal-Vorhersage entsteht, dazu Überblick, Einstufung und Management-Bericht.

- **J3 Unterlagen befragen:** Als Bid-Management möchte ich Fragen zu den Unterlagen stellen, damit ich nicht selbst suchen muss. Fertig, wenn die Antwort nur aus den Unterlagen kommt, jede Aussage ihre Quelle nennt, Rückfragen verstanden werden und fehlende Antworten als solche gemeldet werden.
- **J4 Suche nachvollziehen:** Als Bid-Management möchte ich sehen, worauf eine Antwort beruht, damit ich sie einschätzen kann. Fertig, wenn erkannte Teile der Anatomie, Suchbegriffe, verwendete Chunks mit Metadaten und ausgefallene Suchstufen angezeigt werden und ich die Suche selbst auf einen Teil begrenzen kann.
- **J5 System-Prompt des Chats:** Als Admin möchte ich den System-Prompt des Chats sehen und ändern, damit die Antworten zu unserer Arbeit passen. Fertig, wenn er ab der nächsten Frage gilt und sich zurücksetzen lässt.

## K. Oberfläche
- **K1 Hell und dunkel:** Als Nutzer der Anwendung möchte ich zwischen hellem und dunklem Modus wechseln, damit ich angenehm lesen kann. Fertig, wenn die Wahl im Browser gemerkt wird und anfangs die Einstellung des Systems gilt.
- **K2 Müllroboter:** Als Nutzer der Anwendung möchte ich den Müllroboter im Hintergrund ausschalten können, damit er mich nicht ablenkt. Fertig, wenn die Wahl im Browser gemerkt wird.
- **K3 Version und Neuerungen:** Als Nutzer der Anwendung möchte ich Version und Release Notes sehen, damit ich weiß, was sich geändert hat. Fertig, wenn die Version oben steht und das Info-Symbol die Release Notes öffnet.
- **K4 Aufgeklappte Bereiche:** Als Nutzer der Anwendung möchte ich Einstellungen auf- und zuklappen, damit die Seite übersichtlich bleibt. Fertig, wenn der Zustand nach dem Neuladen gleich ist.
- **K5 Zwei Sichten:** Als Admin möchte ich Prompts und Kriterien nur in einer eigenen Sicht ändern, damit sie niemand aus Versehen ändert. Fertig, wenn nach jedem Laden die Nicht-Admin-Sicht gilt, sie alles anzeigt, aber nichts ändern lässt, und ich oben rechts wechseln kann.

## L. Betrieb
- **L1 Lokales Sprachmodell:** Als Betrieb möchte ich ein eigenes Sprachmodell über eine OpenAI-kompatible Schnittstelle anbinden, damit wir selbst bestimmen, wohin Dokumentinhalte gehen. Fertig, wenn Adresse, Modell, Schlüssel, Zeitlimit und Paketgröße in der Konfiguration stehen und nicht in der Oberfläche änderbar sind.
- **L2 Status anzeigen:** Als Betrieb möchte ich sehen, ob Textauslesung und Sprachmodell erreichbar sind, damit ich Störungen schnell eingrenze. Fertig, wenn oben auf der Seite der Status steht und ein fehlendes Modell mit Lösungshinweis gemeldet wird.
- **L3 Lange Unterlagen:** Als Betrieb möchte ich lange Unterlagen in Pakete teilen, damit sie in das Sprachmodell passen. Fertig, wenn die Paketgröße einstellbar ist und Teilergebnisse zusammengeführt werden.
- **L4 Einstellungen behalten:** Als Betrieb möchte ich Kriterien, Anatomie, Prompts, Legal-Einwände und Berichte dauerhaft speichern, damit sie einen Neustart überstehen. Fertig, wenn alles ohne Datenbank in einem Datenordner liegt.
- **L5 Bereitstellen:** Als Betrieb möchte ich die Anwendung mit Docker Compose oder im Kubernetes-Cluster betreiben, damit sie in unsere Umgebung passt. Fertig, wenn Images bei jeder Code-Änderung auf main gebaut werden, Argo CD sie übernehmen kann und die Anwendung auch unter einem Unterpfad läuft.
- **L6 KI-Aufrufe nachverfolgen:** Als Betrieb möchte ich KI-Aufrufe wahlweise in Langfuse aufzeichnen, damit ich Dauer und Fehler auswerten kann. Fertig, wenn es ohne Schlüssel ausgeschaltet ist und sich Prompts, Dokumenttexte und Antworten ausblenden lassen.
- **L7 Suche im Chat steuern:** Als Betrieb möchte ich Chunk-Größe, Overlap, Gewichtung, Top x, Filter und Token-Grenzen in einer Datei einstellen, damit ich die Suche ohne neues Image anpassen kann. Fertig, wenn ungültige Werte gemeldet werden und die App trotzdem startet.

## M. Opportunity File
- **M1 Arbeitsgrundlage für das Angebot:** Als Bid-Management möchte ich nach jeder Auswertung eine eigene Seite mit allem, was das Angebot braucht, damit das Team sofort anfangen kann. Fertig, wenn sie ohne weiteres Zutun entsteht, sich separat öffnen lässt und jede Aussage zur Textstelle führt.
- **M2 Arbeitsliste führen:** Als Bid-Management möchte ich Anforderungen, Nachweise und Bieterfragen mit Status und Notiz versehen, damit klar ist, wie weit alles ist und wer sich kümmert. Fertig, wenn jede der fünf Stufen Prozent, Text und Farbe hat, der Stand für alle gilt und eine neue Auswertung keine Notiz löscht.
- **M3 Im Opportunity File fragen:** Als Bid-Management möchte ich dort Fragen zu den Unterlagen stellen, damit ich beim Schreiben nicht suchen muss. Fertig, wenn der Chat nur diese eine Ausschreibung kennt.
- **M4 Deckblatt:** Als Admin möchte ich die Felder des Deckblatts selbst anlegen, damit es zu unserem Vorgehen passt. Fertig, wenn jedes Feld einen Namen und eine Frage hat, nach der Auswertung mit Quelle befüllt ist, ohne Fund leer bleibt und von Hand Eingetragenes nie überschrieben wird.
- **M5 Arbeitsliste anpassen:** Als Admin möchte ich Name und Kategorien der Arbeitsliste ändern, auch wonach die KI je Kategorie sucht, damit sie zu unserem Vorgehen passt. Fertig, wenn alles in jedem Opportunity File gilt und sich auf den Standard zurücksetzen lässt.
- **M6 Nach Kategorien abarbeiten:** Als Bid-Management möchte ich die Arbeitsliste nach Kategorien oder als Tabelle sehen, damit ich sie Schritt für Schritt abarbeite. Fertig, wenn jede Kategorie ihren Fortschritt zeigt, ich Einträge nach Status filtern und Einträge in eine andere Kategorie verschieben kann.
- **M7 Excel-Export:** Als Bid-Management möchte ich die Arbeitsliste als Excel-Datei, damit ich sie weitergeben kann. Fertig, wenn Kategorie, Art, Eintrag, Status, Notiz und Quelle aller Einträge ausgewählter Kategorien darin stehen und kein Text als Formel ausgeführt wird.
- **M8 Alle Ausschreibungen finden:** Als Bid-Management möchte ich ein Menü mit allen bisher ausgewerteten Ausschreibungen, damit ich jede wieder öffnen kann. Fertig, wenn es auch nach dem Neuladen vollständig ist und sich Einträge löschen lassen.
- **M9 Kategorien auswählen:** Als Bid-Management möchte ich je Ausschreibung Kategorien hinzufügen und entfernen, damit die Liste nur Nötiges zeigt. Fertig, wenn die Standardkategorien vorausgewählt sind, die Auswahl für alle gilt, sich das Entfernen rückgängig machen lässt und bearbeitete Einträge einer entfernten Kategorie sichtbar bleiben.
- **M10 Betroffene Dokumente und Stellen:** Als Bid-Management möchte ich je Kategorie sehen, welche Dokumente und Stellen zu prüfen sind und was daran zu klären ist, damit nichts übersehen wird. Fertig, wenn jede Stelle zur Quelle führt, sich die Beschreibung ändern lässt und ein neuer Durchlauf keine Änderung von Hand überschreibt.
- **M11 Eigene Zeilen:** Als Bid-Management möchte ich Partner, Referenzen, Personen und Aufgaben selbst eintragen, damit alles an einem Ort steht. Fertig, wenn jede Zeile Status und Notiz hat, sich ändern und löschen lässt und eine neue Auswertung sie nicht löscht.
- **M12 Risikokatalog führen:** Als Bid-Management möchte ich zu jeder Ausschreibung Risiken eintragen, damit sie das Angebot begleiten. Fertig, wenn sich Einträge anlegen, ändern und löschen lassen, der Stand für alle gilt und eine neue Auswertung nichts davon löscht.
- **M13 Template des Risikokatalogs:** Als Admin möchte ich die Felder eines Risikos samt Typ und Dropdown-Werten festlegen, damit der Katalog zu unserem Vorgehen passt. Fertig, wenn das Template in jedem Opportunity File gilt, sich auf den Standard zurücksetzen lässt und vorhandene Einträge eine Änderung überstehen.


## Bewusst nicht enthalten
- Keine Anmeldung und keine getrennten Daten je Person. Die Admin-Sicht ist kein Zugriffsschutz. Einstellungen und Legal-Einwände gelten für alle Nutzer der Installation.
- Keine Texterkennung für eingescannte PDFs, keine alten Formate (.doc, .xls), keine Sprechblasen-Kommentare aus Word.
- Die Originaldateien werden nicht gespeichert. Nach dem Neuladen der Seite bleiben Opportunity Files und abgelegte Berichte, für eine neue Auswertung sind die Unterlagen erneut hochzuladen.
