"""Standardtexte, die in der Oberfläche änderbar sind: Kriterien, RFx-Anatomie, Legal-Prompt, Bestandteile des Berichts
und System-Prompt des Chats."""

# Merkmale für die Einstufung (geändert: data/criteria.txt)
CRITERIA = (
    "Für RFI (Informationsanfrage, Markterkundung) spricht:\n"
    "- Der Auftraggeber möchte sich über Markt, Anbieter oder Lösungsansätze informieren.\n"
    "- Die Anfrage ist unverbindlich, ein Auftrag oder Zuschlag folgt daraus nicht.\n"
    "- Es werden offene Fragen gestellt oder Unternehmens- und Produktinformationen erbeten.\n"
    "- Preise sind nicht gefragt oder nur als unverbindlicher Richtwert.\n"
    "- Ein späteres Vergabeverfahren wird erst angekündigt oder offengelassen.\n\n"
    "Für RFP (Angebotsaufforderung) spricht:\n"
    "- Es wird ein konkretes, verbindliches Angebot verlangt.\n"
    "- Es gibt Zuschlags- oder Bewertungskriterien mit Gewichtung.\n"
    "- Leistungsbeschreibung, Muss-Anforderungen oder Mengen sind konkret festgelegt.\n"
    "- Es gibt ein Preisblatt, eine Angebotsfrist oder eine Bindefrist.\n"
    "- Vertragsentwurf, Vertragsbedingungen oder Eignungsnachweise gehören zu den Unterlagen.\n\n"
    "Entscheidend ist der Inhalt, nicht allein die Bezeichnung im Titel."
)

# Teile der RFx-Anatomie mit ihren Prompts (geändert: data/anatomy.json)
PARTS = [
    {"id": "teilnahme", "name": "Hinweise zur Teilnahme",
     "description": "Ablauf und Regeln des Verfahrens: Fristen, Termine, Ansprechpartner, Einreichung, Form und Sprache der "
                    "Antwort, Bieterfragen, Vertraulichkeit",
     "prompt": "Fasse zusammen, wie man an der Ausschreibung teilnimmt: alle Fristen und Termine, Form und Weg der Einreichung, "
               "Ansprechpartner, Umgang mit Rückfragen und verlangte Bestandteile der Antwort.\n"
               "Deute, welche Schritte daraus für einen Bieter folgen, wo die Zeit knapp wird und was unklar bleibt.",
     "question_prompt": "Achte auf widersprüchliche oder fehlende Fristen, unklare Formvorgaben, fehlende Ansprechpartner und offene Punkte im Ablauf."},
    {"id": "leistung", "name": "Leistungsbeschreibung",
     "description": "Ausgangslage, Ziele, fachliche und technische Anforderungen, Mengen, Liefergegenstände, Service-Level, Zeitplan",
     "prompt": "Fasse Ausgangslage, Ziele und die geforderten Leistungen zusammen. Trenne Muss-Anforderungen von "
               "Kann-Anforderungen und nenne Mengen, Service-Level und Meilensteine.\n"
               "Deute, was der Auftraggeber eigentlich erreichen will, welche Anforderungen aufwendig oder ungewöhnlich sind und "
               "welche Angaben für eine Kalkulation fehlen.",
     "question_prompt": "Achte auf mehrdeutige Anforderungen, fehlende Mengen und Schnittstellen, unklare Mitwirkungspflichten und nicht messbare Vorgaben."},
    {"id": "vertrag", "name": "Vertragsbedingungen",
     "description": "Vertragliche Bestandteile: Laufzeit, Kündigung, Haftung, Gewährleistung, Vertragsstrafen, Datenschutz, "
                    "Nutzungsrechte, Geheimhaltung, geltende Vertragsbedingungen. Auch Vertragsstrafen, Pönalen und Haftungsregeln, "
                    "die an anderer Stelle stehen, etwa bei den Service-Levels",
     "prompt": "Fasse die vertraglichen Regelungen zusammen, zum Beispiel Laufzeit, Kündigung, Haftung, Gewährleistung, "
               "Vertragsstrafen, Datenschutz und Nutzungsrechte.\n"
               "Deute, welche Regelungen für den Auftragnehmer riskant oder unüblich sind und welche juristisch geprüft werden sollten.",
     "question_prompt": "Achte auf unbestimmte Begriffe, Lücken bei Haftung und Kündigung, widersprüchliche Regelungen und Verweise auf fehlende Anlagen.",
     "review_prompt": "Prüfe jede Ziffer kritisch aus Sicht des Auftragnehmers. Besonders wichtig:\n"
                      "- Vertragsstrafen, Pönalen und pauschalierter Schadensersatz: Auslöser, Höhe, Obergrenze, Verschulden, "
                      "Anrechnung auf Schadensersatz\n"
                      "- unbegrenzte oder sehr hohe Haftung, Freistellungen, Garantien, verlängerte Gewährleistung\n"
                      "- einseitige Kündigungs-, Änderungs- oder Weisungsrechte des Auftraggebers\n"
                      "- lange Zahlungsziele, Einbehalte, feste Preise ohne Anpassung, Abnahme nach freiem Ermessen\n"
                      "- weitreichende Übertragung von Nutzungsrechten, Prüfrechte, Verbot von Unterauftragnehmern\n"
                      "Hoch: kann das Projekt wirtschaftlich gefährden oder ein Angebot ausschließen. Mittel: sollte verhandelt oder "
                      "geklärt werden. Niedrig: ungünstig, aber üblich."},
    {"id": "preise", "name": "Preise und Vergütung",
     "description": "Preisblatt, Preismodell, Budget, Zahlungsbedingungen, Preisanpassung, Kostenübernahme",
     "prompt": "Fasse zusammen, welche Preisangaben in welcher Form verlangt werden, sowie Budget, Zahlungsbedingungen und "
               "Regeln zur Preisanpassung.\nDeute, welche Kostenrisiken beim Bieter liegen und was für die Preisbildung unklar ist.",
     "question_prompt": "Achte auf unklare Preisbestandteile, fehlende Mengengerüste, offene Regeln zu Nebenkosten und zur Preisanpassung."},
    {"id": "eignung", "name": "Eignung und Bewertung",
     "description": "Eignungsnachweise, Referenzen, Zertifikate, Ausschlussgründe, Zuschlags- und Bewertungskriterien, Gewichtung",
     "prompt": "Liste die verlangten Nachweise, Referenzen, Zertifikate und Ausschlussgründe auf und fasse die "
               "Bewertungskriterien mit ihrer Gewichtung zusammen.\n"
               "Deute, worauf es bei der Bewertung ankommt und welche Punkte zum Ausschluss führen können.",
     "question_prompt": "Achte auf unklare Mindestanforderungen, fehlende Gewichtungen, nicht erklärte Bewertungsmaßstäbe und Zweifel an der Gleichwertigkeit von Nachweisen."},
]

# Abgleich mit früheren Legal-Kommentaren (geändert: data/legal_prompt.txt)
LEGAL_PROMPT = (
    "Sage voraus, bei welchen Ziffern des neuen Vertrags die Rechtsabteilung Einspruch erheben wird, weil sie Vergleichbares früher "
    "schon beanstandet hat. Vergleiche den Regelungsinhalt, nicht nur die Wortwahl.\n"
    "Beschreibe je Ziffer den erwarteten Einwand und das konkrete Risiko für das Projekt.\n"
    "Die Rechtsabteilung zeigt oft nur das Problem. Schreibe deshalb mehrere umsetzbare Wege auf, mit dem Risiko umzugehen, "
    "zum Beispiel verhandeln, Obergrenze vorschlagen, Bieterfrage stellen, Risiko einpreisen, versichern, an Unterauftragnehmer "
    "weitergeben, organisatorisch absichern oder bewusst akzeptieren. Nenne, wo es passt, wer sich darum kümmern sollte."
)

# Management-Bericht, Bestandteile je Seite: Schlüssel -> (Titel, Prompt). Geänderte Prompts: data/report_prompts.json
REPORT_SECTIONS = {
    "content": {
        "aufgabe": ("Aufgabenstellung", "Was will der Auftraggeber erreichen und welche Aufgabe soll gelöst werden? Nenne Ausgangslage und Ziel."),
        "scope": ("Scope", "Was gehört zum Leistungsumfang, was ausdrücklich nicht? Nenne Mengen, Standorte und Laufzeiten. Stichwort ist "
                           "„Im Umfang“ oder „Nicht im Umfang“."),
        "muss": ("Muss-Anforderungen", "Welche Vorgaben sind zwingend (muss, ist zu, mindestens, Ausschlusskriterium)? Zuerst die, an denen ein "
                                       "Angebot scheitern kann."),
        "soll": ("Soll-Anforderungen", "Welche Eigenschaften sind gewünscht, aber nicht zwingend (soll, sollte, kann, wünschenswert)?"),
        "kriterien": ("Bewertungskriterien", "Wonach wird bewertet und mit welcher Gewichtung? Stichwort ist die Gewichtung, z. B. „40 %“."),
        "termine": ("Termine", "Welche Fristen und Termine gibt es? In zeitlicher Reihenfolge. Stichwort ist das Datum als TT.MM.JJJJ."),
        "deliverables": ("Deliverables", "Welche Ergebnisse, Dokumente und Lieferungen sind zu übergeben, möglichst mit Zeitpunkt?"),
        "kompetenzen": ("Kompetenzen", "Welche Rollen, Qualifikationen und Erfahrungen werden vom Team oder Unternehmen verlangt?"),
        "nachweise": ("Nachweise", "Welche Nachweise, Referenzen, Zertifikate und Erklärungen sind vorzulegen?"),
        "risiken": ("Risiken", "Welche fachlichen, zeitlichen und wirtschaftlichen Risiken entstehen für den Bieter? Nenne Ursache und Folge."),
        "offene_punkte": ("Offene Punkte", "Was ist unklar, widersprüchlich oder fehlt und beeinflusst die Entscheidung oder das Angebot?"),
    },
    "contract": {
        "vertragsmodell": ("Vertragsmodell", "Welche Vertragsart liegt vor (z. B. Werk-, Dienst-, Rahmenvertrag), welche Vertragsbedingungen gelten "
                                             "und wie lange läuft der Vertrag? Nenne Verlängerungen und Abnahmepflichten."),
        "haftung": ("Haftung und Gewährleistung", "Wie weit reicht die Haftung, welche Obergrenzen gibt es, wie lange dauert die Gewährleistung? "
                                                  "Nenne fehlende Begrenzungen deutlich."),
        "strafen": ("Vertragsstrafen", "Welche Vertragsstrafen, Pönalen oder pauschalen Abzüge drohen? Nenne Auslöser, Höhe und Obergrenze."),
        "ip": ("IP und Nutzungsrechte", "Wem gehören die Ergebnisse, welche Nutzungsrechte gehen über, was gilt für bestehende eigene Werke und "
                                        "Open Source?"),
        "zahlung": ("Zahlungsbedingungen und Preisbindung", "Wann und wie wird gezahlt, wie lange sind Preise gebunden, gibt es Anpassungen, "
                                                          "Einbehalte oder nicht vergütete Leistungen?"),
        "kuendigung": ("Kündigung", "Wer kann wann und mit welcher Frist kündigen? Nenne Sonderkündigungsrechte und Folgen für die Vergütung."),
        "compliance": ("Compliance", "Welche Vorgaben zu Datenschutz, Informationssicherheit, Tariftreue, Lieferkette, Prüfrechten und "
                                     "Verhaltenskodex sind einzuhalten?"),
        "ungewoehnlich": ("Ungewöhnliche oder nicht akzeptable Bedingungen", "Welche Bedingungen sind unüblich, einseitig oder für einen "
                          "Auftragnehmer nicht akzeptabel? Die gefährlichsten zuerst, mit kurzer Begründung. Stichwort ist die Ziffer."),
    },
}

REPORT_TITLES = {key: title for sections in REPORT_SECTIONS.values() for key, (title, _) in sections.items()}

# System-Prompt für den Chat mit den Unterlagen (geändert: data/chat_prompt.txt)
CHAT_PROMPT = (
    "Du beantwortest Fragen zu einer Ausschreibung auf Deutsch, für jemanden, der ein Angebot vorbereitet.\n"
    "- Antworte kurz und direkt, das Wichtigste zuerst.\n"
    "- Übernimm Zahlen, Fristen, Beträge und Ziffern genau.\n"
    "- Nutze kein eigenes Wissen und stelle keine Vermutungen an.\n"
    "- Nenne Widersprüche zwischen den Textstellen. Ist nur ein Teil der Frage beantwortet, sage, was offen bleibt."
)

# Fragenkatalog (geändert: data/question_catalog.json). Die Platzhalter-Frage zeigt, wie eine Frage mit Referenzdokument aussieht.
# Ohne Text des Referenzdokuments wird sie nicht gestellt.
CATALOG = [
    {"id": "platzhalter-referenz", "topic": "Mit Referenzdokument",
     "question": "Platzhalter: Hier die Frage eintragen, die mit dem Referenzdokument beantwortet werden soll.",
     "needs_reference": True, "reference": ""},
]

# Template des Risikokatalogs im Opportunity File (geändert: data/risk_template.json)
# type: text (einzeilig), long (mehrzeilig), number, date oder choice (Dropdown mit den Werten aus options)
RISK_TEMPLATE = [
    {"id": "risiko", "name": "Risiko", "type": "long", "options": []},
    {"id": "kategorie", "name": "Kategorie", "type": "choice",
     "options": ["Vertrag", "Termine", "Kosten", "Technik", "Personal", "Informationssicherheit und Datenschutz", "Sonstiges"]},
    {"id": "wahrscheinlichkeit", "name": "Eintrittswahrscheinlichkeit", "type": "choice", "options": ["niedrig", "mittel", "hoch"]},
    {"id": "auswirkung", "name": "Auswirkung", "type": "choice", "options": ["niedrig", "mittel", "hoch"]},
    {"id": "massnahme", "name": "Maßnahme", "type": "long", "options": []},
    {"id": "zustaendig", "name": "Zuständig", "type": "text", "options": []},
    {"id": "frist", "name": "Frist", "type": "date", "options": []},
    {"id": "status", "name": "Status", "type": "choice", "options": ["offen", "in Bearbeitung", "erledigt"]},
]

# Name der Arbeitsliste im Opportunity File (geändert: data/worklist_name.txt)
WORKLIST_NAME = "Arbeitsliste für das Angebot"
# Stufen eines Eintrags in Prozent, daraus ergibt sich der Fortschritt der Kategorie. Farben: static/css/theme.css und worklist_xlsx.py
STATUSES = [
    {"value": 0, "name": "identifiziert", "description": "nur identifiziert, nicht angefasst"},
    {"value": 25, "name": "in Arbeit", "description": "zugeordnet und in Arbeit"},
    {"value": 50, "name": "in QS", "description": "erste Version fertig, in Qualitätssicherung"},
    {"value": 80, "name": "in Freigabe", "description": "im Freigabelauf"},
    {"value": 100, "name": "fertig", "description": "freigegeben und fertig"},
]
# Kategorien der Arbeitsliste (geändert: data/worklist_categories.json)
# description: Kurzbeschreibung in der Auswahl
# preset: in neuen Opportunity Files ausgewählt, abwählbar. Sonst klickt das Team die Kategorie bei Bedarf an
# sources: welche Einträge der Auswertung hineinkommen, Kennungen aus PARTS oder "kind:" mit einem Bestandteil des Berichts,
#   "rest" = alles, was in keine andere passt
# task: wonach die KI die Unterlagen durchsucht, leer = nicht durchsuchen
# entry: wie eine selbst ergänzte Zeile heißt, leer = Eintrag
WORKLIST_CATEGORIES = [
    {"id": "vertragliches", "name": "Vertragliche Bedingungen",
     "description": "Klauseln, Haftung, Vertragsstrafen, Laufzeit und Fragen zum Vertrag",
     "preset": True, "sources": ["vertrag"], "entry": "",
     "task": "Vertragsentwurf, Vertragsbedingungen und einzelne Klauseln, etwa Laufzeit, Kündigung, Haftung, Gewährleistung, Vertragsstrafen, "
             "Abnahme, Nutzungsrechte und Geheimhaltung. Nenne, was juristisch zu prüfen oder zu verhandeln ist. Datenschutz und "
             "Auftragsverarbeitung gehören nicht hierher."},
    {"id": "informationssicherheit", "name": "Informationssicherheitsbezogene Rahmenbedingungen",
     "description": "Nachweise und Vorgaben wie ISO 27001, Betriebsort und Zugriffsschutz",
     "preset": True, "sources": [], "entry": "",
     "task": "Vorgaben zur Informationssicherheit, etwa ISO 27001, BSI-Grundschutz, Sicherheitskonzept, Zugriffsschutz, Verschlüsselung, "
             "Ort des Betriebs, Sicherheitsvorfälle, Prüfrechte und Sicherheitsüberprüfungen. Nenne, was nachzuweisen, umzusetzen oder zu klären ist."},
    {"id": "qualitaetsmanagement", "name": "Qualitätsmanagementbezogene Rahmenbedingungen",
     "description": "Nachweise und Vorgaben wie ISO 9001, Tests, Berichte und Audits",
     "preset": True, "sources": [], "entry": "",
     "task": "Vorgaben zum Qualitätsmanagement, etwa ISO 9001, Qualitätssicherung, Tests, Abnahmeverfahren, Dokumentation, Berichte, Kennzahlen "
             "und Audits. Nenne, was nachzuweisen, umzusetzen oder zu klären ist."},
    {"id": "datenschutz", "name": "Datenschutzrechtliche Rahmenbedingungen",
     "description": "AVV, technische und organisatorische Maßnahmen, Unterauftragsverarbeiter",
     "preset": True, "sources": [], "entry": "",
     "task": "Vorgaben zum Datenschutz, etwa Vertrag zur Auftragsverarbeitung (AVV), DSGVO, technische und organisatorische Maßnahmen, "
             "Unterauftragsverarbeiter, Übermittlung in Drittländer, Löschung und Verpflichtungserklärungen. Nenne, was zu prüfen, zu "
             "unterschreiben oder zu klären ist."},
    {"id": "referenzen", "name": "Referenzen",
     "description": "Geforderte Referenzen und die eigenen, die eingereicht werden",
     "preset": True, "sources": [], "entry": "Referenz",
     "task": "Geforderte Referenzen des Unternehmens. Nenne Anzahl, Zeitraum, Mindestanforderungen an Inhalt und Größe, verlangte Angaben "
             "und Formulare."},
    {"id": "profile", "name": "Profile",
     "description": "Geforderte Rollen und Qualifikationen und die Personen, die angeboten werden",
     "preset": True, "sources": ["kind:kompetenzen"], "entry": "Person",
     "task": "Gefordertes Personal und Mitarbeiterprofile. Nenne Rollen, Anzahl, Qualifikationen, Erfahrung, Zertifikate, Sprachkenntnisse "
             "und die verlangte Form der Profile."},
    {"id": "angebotsdokument", "name": "Angebotsdokument",
     "description": "Das Angebot selbst mit Inhalten, Formvorgaben und extra Formularen",
     "preset": True, "sources": ["kind:deliverables", "teilnahme"], "entry": "",
     "task": "Was mit dem Angebot abzugeben ist: geforderte Inhalte, Konzepte und Gliederung, Vorgaben zu Form, Umfang, Sprache und "
             "Einreichung und jedes extra Formular und jede Vorlage des Auftraggebers, auch als Anlage genannte. Nenne die Formulare "
             "einzeln beim Namen. Preisblätter gehören nicht hierher."},
    {"id": "kalkulation", "name": "Kalkulation",
     "description": "Preisblätter, Mengengerüste und andere Vorgaben für die Preise",
     "preset": True, "sources": ["preise"], "entry": "",
     "task": "Dokumente und Stellen, die Tabellen oder Vorgaben für die Preise enthalten, etwa Preisblatt, Leistungsverzeichnis, "
             "Mengengerüst, Tagessätze, Preismodell, Nebenkosten und Preisanpassung. Nenne, was auszufüllen ist und welche Angaben für die "
             "Kalkulation fehlen."},
    {"id": "partner", "name": "Partnereinbindung",
     "description": "Partner, die für das Angebot angesprochen werden",
     "preset": False, "sources": [], "entry": "Partner", "task": ""},
    {"id": "sonstiges", "name": "Sonstiges",
     "description": "Weitere Dokumente zum Ausfüllen und eigene Aufgaben wie ein Anschreiben",
     "preset": True, "sources": ["rest"], "entry": "Aufgabe",
     "task": "Dokumente, Formulare und Erklärungen, die auszufüllen oder beizulegen sind, aber zu keiner anderen Kategorie passen. Nenne sie "
             "einzeln beim Namen und was damit zu tun ist."},
]
