"""Standard-Teile der RFx-Anatomie. In der Oberfläche änderbar, gespeichert in data/anatomy.json."""

DEFAULT_PARTS = [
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
