"""Unterlagen für die Suche in überlappende Chunks schneiden. Jeder Chunk trägt Metadaten seiner Herkunft und die Nummern seiner
Absätze, damit Antworten weiter auf die genaue Fundstelle verweisen."""
from bisect import bisect_left, bisect_right
from itertools import accumulate, groupby
from pathlib import PurePath

from passages import place


def cut(passages: list[dict], size: int, overlap: int) -> list[dict]:
    """Je Dokument Stücke von höchstens `size` Zeichen. Etwa `overlap` Zeichen vom Ende stehen auch am Anfang des nächsten.

    Metadaten je Chunk: document, type (Dateityp), locations (Seiten, Abschnitte oder Blätter), index und total (der wievielte
    Chunk des Dokuments), start und end (Position im Text des Dokuments), numbers (Absätze) und parts (Anteil je Teil der RFx-Anatomie)."""
    return [c for document, items in groupby(passages, key=lambda p: p["document"]) for c in _document(document, list(items), size, overlap)]


def _document(document: str, items: list[dict], size: int, overlap: int) -> list[dict]:
    text = "\n".join(p["text"] for p in items).rstrip("\n")
    firsts = [0, *accumulate(len(p["text"]) + 1 for p in items)][:-1]   # Anfang und Ende jedes Absatzes im Text, beide aufsteigend
    lasts = [first + len(p["text"]) for first, p in zip(firsts, items)]
    kind = PurePath(document).suffix.lstrip(".").lower()
    chunks, start = [], 0
    while start < len(text):
        end = _cut_end(text, start, size)
        touched = range(bisect_right(lasts, start), bisect_left(firsts, end))   # Absätze, die in den Ausschnitt hineinreichen
        inside = [(min(lasts[i], end) - max(firsts[i], start), items[i]) for i in touched]
        if inside:
            chunks.append({"document": document, "type": kind, "locations": list(dict.fromkeys(p["location"] for _, p in inside if p["location"])),
                           "start": start, "end": end, "numbers": [p["number"] for _, p in inside], "parts": _shares(inside),
                           "text": text[start:end].strip()})
        if end >= len(text):
            break
        start = _next_start(text, start, end, overlap)
    return [{**c, "index": i, "total": len(chunks)} for i, c in enumerate(chunks, 1)]


def title(chunk: dict) -> str:
    return place(chunk["document"], " · ".join(chunk["locations"]))


def _shares(inside: list[tuple[int, dict]]) -> dict[str, float]:
    """Anteil des Chunks (0 bis 1), den die KI dem jeweiligen Teil der RFx-Anatomie zugeordnet hat. Absätze können zu mehreren
    Teilen gehören, die Anteile ergeben zusammen also nicht unbedingt 1."""
    total = sum(n for n, _ in inside)
    shares: dict[str, float] = {}
    for n, p in inside:
        for part in p.get("parts", []):
            shares[part] = shares.get(part, 0) + n / total
    return {part: round(share, 3) for part, share in sorted(shares.items(), key=lambda x: -x[1])}


def _cut_end(text: str, start: int, size: int) -> int:
    """Möglichst am Satz- oder Zeilenende schneiden, sonst zwischen zwei Wörtern."""
    end = start + size
    if end >= len(text):
        return len(text)
    earliest = start + size * 2 // 3
    for marks in ((".\n", ". ", "\n"), (" ",)):
        at = max(text.rfind(m, earliest, end) for m in marks)
        if at >= 0:
            return at + 1
    return end


def _next_start(text: str, start: int, end: int, overlap: int) -> int:
    """Um den Overlap zurück und dort auf einen Wortanfang."""
    back = max(end - overlap, start + 1)
    while back < end and not text[back - 1].isspace():
        back += 1
    return back
