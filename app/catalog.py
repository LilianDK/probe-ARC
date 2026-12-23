"""Fragenkatalog aus einer Excel-, CSV- oder Textdatei lesen: eine Frage je Zeile, auf Wunsch mit Thema."""
import csv
import io
import re
import zipfile
from hashlib import sha256
from pathlib import PurePosixPath

from openpyxl import load_workbook

MAX_QUESTIONS = 500                  # wie in models.Catalog
MAX_QUESTION = 1500                  # Zeichen, wie in models.CatalogQuestion
MAX_TOPIC = 100
MAX_ROWS = 5000                      # so viele Zeilen je Blatt werden höchstens gelesen
MAX_COLUMNS = 50
MAX_UNPACKED = 100 * 1024 * 1024     # entpackte Excel-Datei, schützt den Arbeitsspeicher
HEAD_ROWS = 20                       # in den ersten Zeilen darf die Überschrift stehen
QUESTION_HEADS = re.compile(r"fragen?|fragestellung|fragetext|frage an die unterlagen|questions?")
TOPIC_HEADS = re.compile(r"thema|themen|themengebiet|kategorie|bereich|rubrik|abschnitt|topic|category")

Rows = list[list[str]]


def read_catalog(filename: str, data: bytes) -> dict:
    """Liefert {"questions": [{"id", "topic", "question"}], "notes": Hinweise zu Weggelassenem}. ValueError mit Grund, wenn nichts lesbar ist."""
    kind = PurePosixPath(filename).suffix.lower()
    if kind == ".xlsx":
        tables = _excel(data)
    elif kind in (".csv", ".txt"):
        tables = [_text(data)]
    else:
        raise ValueError("Dateityp nicht unterstützt. Möglich sind Excel (.xlsx), CSV und Text (.txt).")
    # Hat ein Blatt eine Spalte „Frage“, sind Blätter ohne sie Deckblätter oder Hinweise
    found = [(table, _head(table)) for table in tables]
    if any(head for _, head in found):
        found = [(table, head) for table, head in found if head]
    questions, notes = {}, []
    double = too_long = 0
    for table, head in found:
        for topic, question in _questions(table, head):
            key = question.casefold()
            if len(question) > MAX_QUESTION:
                too_long += 1
            elif key in questions:
                double += 1
            else:
                # Kennung aus dem Text: Nach erneutem Hochladen passen die Antworten noch zu ihren Fragen
                questions[key] = {"id": f"frage-{sha256(key.encode()).hexdigest()[:16]}", "topic": topic[:MAX_TOPIC], "question": question}
    if not questions and not too_long:
        raise ValueError("In der Datei wurden keine Fragen gefunden.")
    if double:
        notes.append(f"{double} doppelt")
    if too_long:
        notes.append(f"{too_long} länger als {MAX_QUESTION} Zeichen")
    if len(questions) > MAX_QUESTIONS:
        notes.append(f"{len(questions) - MAX_QUESTIONS} über der Grenze von {MAX_QUESTIONS} Fragen")
    return {"questions": list(questions.values())[:MAX_QUESTIONS], "notes": notes}


def _excel(data: bytes) -> list[Rows]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            size = sum(i.file_size for i in zf.infolist())
        if size <= MAX_UNPACKED:
            book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            return [_clean(sheet.iter_rows(max_row=MAX_ROWS, max_col=MAX_COLUMNS, values_only=True)) for sheet in book.worksheets]
    except Exception as exc:  # beschädigt oder verschlüsselt, openpyxl meldet das sehr unterschiedlich
        raise ValueError(f"Die Excel-Datei konnte nicht gelesen werden ({exc.__class__.__name__}).")
    raise ValueError("Die Excel-Datei ist entpackt zu groß.")


def _text(data: bytes) -> Rows:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # CSV aus Excel unter Windows
    try:
        return _clean(csv.reader(io.StringIO(text, newline=""), delimiter=_delimiter(text)))[:MAX_ROWS]
    except csv.Error:
        raise ValueError("Die Datei konnte nicht gelesen werden.")


def _delimiter(text: str) -> str:
    """Trennzeichen laut Überschrift. Ohne Überschrift zählt ein Komma als Teil der Frage."""
    lines = [x for x in text.splitlines() if x.strip()]
    for line in lines[:HEAD_ROWS]:
        for delimiter in ";\t,":
            if delimiter in line and _head(_clean(csv.reader([line], delimiter=delimiter))):
                return delimiter
    for delimiter in ";\t":
        if sum(delimiter in x for x in lines) > len(lines) / 2:
            return delimiter
    return "\x1f"   # kommt in Texten nicht vor: Jede Zeile ist eine Frage


def _clean(rows) -> Rows:
    cells = ([" ".join(str(v).split()) if v is not None else "" for v in row] for row in rows)
    return [row for row in cells if any(row)]


def _head(rows: Rows) -> tuple[int, int, int | None] | None:
    """Überschrift suchen: (Zeile, Spalte der Fragen, Spalte der Themen)."""
    for i, row in enumerate(rows[:HEAD_ROWS]):
        names = [x.casefold().strip(" :*") for x in row]
        column = next((k for k, x in enumerate(names) if QUESTION_HEADS.fullmatch(x)), None)
        if column is not None:
            return i, column, next((k for k, x in enumerate(names) if TOPIC_HEADS.fullmatch(x)), None)
    return None


def _questions(rows: Rows, head: tuple[int, int, int | None] | None):
    """(Thema, Frage) je Zeile. Ohne Überschrift gilt die Spalte mit dem meisten Text."""
    if head is None:
        width = max((len(r) for r in rows), default=0)
        column = max(range(width), key=lambda k: sum(len(r[k]) for r in rows if k < len(r)), default=0)
        head = (-1, column, None)
    start, column, topic_column = head
    topic = ""
    for row in rows[start + 1:]:
        cell = lambda k: row[k] if k is not None and k < len(row) else ""
        topic = cell(topic_column) or topic   # verbundene Zellen: Das Thema steht nur in der ersten Zeile
        if cell(column):
            yield topic, cell(column)
