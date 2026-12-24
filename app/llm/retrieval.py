"""Suche im Chat (RAG): die Absätze finden, aus denen sich eine Frage beantworten lässt.
Ablauf: Frage den Teilen der RFx-Anatomie zuordnen und danach filtern, in den übrigen Chunks mit Embeddings und BM25 suchen, die besten
vom Reranker neu sortieren lassen. Größe der Chunks, Schwellen, Gewichtung, Zahl der Treffer und Umfang der Anfrage stehen in der
Steering-Datei. Rechenarbeit über alle Chunks läuft in einem Thread, damit die App bei großen Unterlagen erreichbar bleibt."""
from dataclasses import asdict, dataclass, field

import httpx
from fastapi.concurrency import run_in_threadpool

import steering
from chunks import cut, title
from llm import client, embeddings, reranker
from llm.answers import TEXT, array, header, list_of, obj, text_of
from llm.chat import conversation
from search import by_meaning, by_words, fuse

FAILURES = (httpx.HTTPError, httpx.InvalidURL, ValueError)   # Ausfall oder unbrauchbare Antwort einer Suchstufe
MAX_TERMS = 12

_PLAN_SYSTEM = (
    "Du bereitest die Suche in deutschen Ausschreibungsunterlagen vor. Beantworte die Frage nicht.\n"
    "- frage: die Frage so, dass sie ohne das bisherige Gespräch verständlich ist. Ist sie das schon, übernimm sie unverändert.\n"
    "- suchbegriffe: fünf bis zehn Begriffe, die in den gesuchten Textstellen wörtlich vorkommen dürften: die Fachwörter der Frage, "
    "Synonyme und in Vergabeunterlagen übliche Bezeichnungen, z. B. zu \"Strafe\" auch \"Vertragsstrafe\" und \"Pönale\".\n"
    "- teile: Nummern der TEILE, in denen die Antwort am ehesten steht, mit sicherheit von 0 bis 100. Nenne mehrere, wenn die Antwort "
    "in mehreren stehen kann. Betrifft die Frage die ganze Ausschreibung oder keinen Teil, liefere eine leere Liste.\n"
    'Antworte nur mit JSON: {"frage": "...", "suchbegriffe": ["..."], "teile": [{"nummer": 2, "sicherheit": 80}]}'
)
_PLAN_SCHEMA = obj(frage=TEXT, suchbegriffe=array(TEXT), teile=array(obj(nummer={"type": "integer"}, sicherheit={"type": "integer"})))


@dataclass
class Found:
    """Ergebnis der Suche."""
    numbers: list[int] = field(default_factory=list)       # Nummern der Absätze für die Antwort
    chunks: list[dict] = field(default_factory=list)       # Metadaten der besten Chunks
    terms: list[str] = field(default_factory=list)         # Suchbegriffe der KI für BM25
    recognized: list[dict] = field(default_factory=list)   # erkannte Teile {"id", "certainty"}, sicherste zuerst
    filtered: list[str] = field(default_factory=list)      # Teile, auf die die Suche begrenzt war, leer = überall gesucht
    filter_note: str = ""         # warum trotz erkannter Teile nicht gefiltert wurde
    keywords_only: bool = False   # nur BM25, ohne Embeddings
    reranked: bool = False        # vom Reranker sortiert
    problems: list[str] = field(default_factory=list)      # ausgefallene Stufen


def _chunks(passages: list[dict]) -> list[dict]:
    s = steering.values
    return cut(passages, s.chars(s.chunk_tokens), s.chars(s.overlap_tokens))


def _texts(chunks: list[dict]) -> list[str]:
    """Text eines Chunks mit Dokument und Fundstelle, damit auch Überschriften und Dateinamen gefunden werden."""
    return [f'{title(c)}\n{c["text"]}' for c in chunks]


def _metadata(chunks: list[dict]) -> list[dict]:
    """Alles außer dem Text, dazu die geschätzte Länge in Token."""
    return [{**{k: v for k, v in c.items() if k != "text"}, "tokens": round(len(c["text"]) / steering.values.chars_per_token)} for c in chunks]


async def index(passages: list[dict]) -> dict:
    """Die nächsten Chunks einbetten. Liefert {"total", "missing"}, die Oberfläche ruft auf, bis nichts mehr fehlt."""
    texts = await run_in_threadpool(lambda: _texts(_chunks(passages)))
    if not embeddings.enabled():
        return {"total": len(texts), "missing": 0}
    todo = embeddings.missing(texts)
    await embeddings.embed(todo[:embeddings.BATCH])
    return {"total": len(texts), "missing": len(embeddings.missing(texts))}


async def find_passages(name: str, question: str, history: list[dict], passages: list[dict], parts: list[dict], only: str = "",
                        half: bool = False) -> dict:
    """Absätze für die Antwort suchen, geliefert werden die Felder von Found. Fällt eine Stufe aus, geht es ohne sie weiter.
    parts: Teile der Anatomie, denen die Frage zugeordnet werden kann. only: von Hand gewählter Teil, ersetzt die Zuordnung.
    half: nur die Hälfte des erlaubten Textes liefern, die andere ist für ein Referenzdokument."""
    s = steering.values
    limit = s.chars(s.context_tokens) // (2 if half else 1)
    chunks = await run_in_threadpool(_chunks, passages)
    found = Found()
    if only:
        found.filtered = [only]
        chunks = _of_parts(chunks, [only])
        passages = _passages_of(chunks, passages)
    if _size(passages) <= limit:   # passt ganz in eine Anfrage, keine Suche nötig
        found.numbers, found.chunks = [p["number"] for p in passages], _metadata(chunks)
        return asdict(found)

    plan = await _plan(name, question, history, parts if s.part_filter and not only else [])
    found.terms, found.recognized = plan["terms"], plan["recognized"]
    if found.recognized:
        chunks, passages = _filter(found, chunks, passages)
    best = [chunks[i] for i in await _rank(found, question, plan, _texts(chunks))]
    opening = 0 if found.filtered else s.chars(s.opening_tokens)
    found.numbers, found.chunks = _pick(passages, best, limit, opening), _metadata(best)
    return asdict(found)


def _filter(found: Found, chunks: list[dict], passages: list[dict]) -> tuple[list[dict], list[dict]]:
    """Auf die sicher erkannten Teile begrenzen. Geht das nicht, bleibt alles und filter_note nennt den Grund."""
    s = steering.values
    sure = [p["id"] for p in found.recognized if p["certainty"] >= s.min_certainty]
    inside = _of_parts(chunks, sure)
    if not sure:
        found.filter_note = "Zuordnung zu unsicher"
    elif len(inside) < s.min_chunks:
        found.filter_note = "zu wenige Chunks in diesen Teilen"
    else:
        found.filtered = sure
        return inside, _passages_of(inside, passages)
    return chunks, passages


async def _rank(found: Found, question: str, plan: dict, texts: list[str]) -> list[int]:
    """Positionen der besten Texte."""
    s = steering.values
    meaning = await _by_meaning(found, plan["question"], texts) if embeddings.enabled() and s.embedding_weight > 0 else []
    found.keywords_only = not meaning
    words = await run_in_threadpool(by_words, texts, " ".join([question, plan["question"], *plan["terms"]]))
    # Fallen die Embeddings aus, zählt BM25 voll
    order = fuse((s.embedding_weight, meaning), (1 - s.embedding_weight if meaning else 1, words))[:s.rerank_chunks]
    if reranker.enabled() and order:
        try:
            order = [order[i] for i in await reranker.rerank(plan["question"], [texts[i] for i in order])]
            found.reranked = True
        except FAILURES as exc:
            found.problems.append(f"Reranker: {client.error_text(exc)}")
    return order[:s.top_chunks]


async def _by_meaning(found: Found, question: str, texts: list[str]) -> list[int]:
    try:
        *vectors, wanted = await embeddings.embed([*texts, question])
        return await run_in_threadpool(by_meaning, vectors, wanted)
    except FAILURES as exc:
        found.problems.append(f"Embeddings: {client.error_text(exc)}")
        return []


async def _plan(name: str, question: str, history: list[dict], parts: list[dict]) -> dict:
    """Frage vorbereiten: {"question" ohne Bezug auf das Gespräch, "terms", "recognized"}. Ist die Antwort der KI unbrauchbar, wird mit der
    Frage selbst überall gesucht."""
    listing = "\n".join(f'{i}. {p["name"]}: {p["description"]}' for i, p in enumerate(parts, 1)) or "-"
    user = f"{header(name)}\n\nTEILE:\n{listing}\n\n{conversation(history)}FRAGE: {question}\n\nAUFTRAG: Bereite die Suche vor."
    try:
        reply = await client.ask("llm-chat-plan", _PLAN_SYSTEM, user, _PLAN_SCHEMA)
    except ValueError:
        reply = {}
    terms = (" ".join(x.split())[:80] for x in list_of(reply, "suchbegriffe") if isinstance(x, str))
    certainty: dict[str, float] = {}
    for x in list_of(reply, "teile"):
        number, value = (x.get("nummer"), x.get("sicherheit")) if isinstance(x, dict) else (None, None)
        if isinstance(number, int) and 1 <= number <= len(parts) and isinstance(value, (int, float)):
            part = parts[number - 1]["id"]
            certainty[part] = max(certainty.get(part, 0), min(max(value, 0), 100) / 100)
    return {"question": text_of(reply, "frage")[:2000] or question, "terms": list(dict.fromkeys(x for x in terms if x))[:MAX_TERMS],
            "recognized": [{"id": p, "certainty": c} for p, c in sorted(certainty.items(), key=lambda x: -x[1])]}


def _of_parts(chunks: list[dict], parts: list[str]) -> list[dict]:
    return [c for c in chunks if any(c["parts"].get(p, 0) >= steering.values.min_share for p in parts)]


def _passages_of(chunks: list[dict], passages: list[dict]) -> list[dict]:
    wanted = {n for c in chunks for n in c["numbers"]}
    return [p for p in passages if p["number"] in wanted]


def _size(passages: list[dict]) -> int:
    return sum(len(p["text"]) for p in passages)


def _pick(passages: list[dict], best: list[dict], limit: int, opening: int) -> list[int]:
    """Absätze der besten Chunks und vom Anfang der Unterlagen, zusammen höchstens `limit` Zeichen, in der Reihenfolge der Unterlagen.
    Überlappende Chunks teilen sich Absätze, jeder kommt nur einmal vor."""
    size = {p["number"]: len(p["text"]) for p in passages}
    chosen, used = set(), 0
    for p in passages:
        if used + size[p["number"]] > min(opening, limit):
            break
        chosen.add(p["number"])
        used += size[p["number"]]
    for number in (n for c in best for n in c["numbers"]):
        if number not in chosen and used + size[number] <= limit:
            chosen.add(number)
            used += size[number]
    return sorted(chosen or {p["number"] for p in passages[:1]})
