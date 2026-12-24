"""Werte auf dem Deckblatt und Antworten im Fragenkatalog mit der gewählten Phase. Die KI füllt sie, von Hand Eingetragenes geht vor."""
from storage.opportunities.folder import changing


def set_cover(opportunity_id: str, field: str, value: dict) -> dict:
    return _set(opportunity_id, "cover.json", field, value)


def set_answer(opportunity_id: str, question: str, value: dict) -> dict:
    return _set(opportunity_id, "answers.json", question, value)


def set_phase(opportunity_id: str, phase: str) -> dict:
    with changing(opportunity_id, "phase.json", dict) as chosen:
        chosen["phase"] = phase
    return chosen


def _set(opportunity_id: str, file: str, key: str, value: dict) -> dict:
    """Wert speichern und alle Werte der Datei liefern. Von Hand Eingetragenes ersetzt nur eine neue Eingabe von Hand.
    Ein von Hand geleertes Feld ist wieder unbefüllt."""
    with changing(opportunity_id, file, dict) as values:
        if value["edited"] and not value["text"].strip():
            values.pop(key, None)
        elif value["edited"] or not values.get(key, {}).get("edited"):
            values[key] = value
    return values
