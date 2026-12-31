"""Chat mit den Unterlagen. Einlesen, Suchen und Antworten sind eigene Aufrufe, damit keiner zu lange dauert."""
from fastapi import APIRouter

import defaults
from api.common import dump, run_llm
from llm import chat, retrieval
from models.chat import ChatIndexRequest, ChatRequest
from models.common import TextSetting
from storage import settings
from translations import original_question

router = APIRouter(prefix="/api/chat")


@router.get("/prompt")
def get_prompt():
    return {"text": settings.chat_prompt.load(), "default": defaults.CHAT_PROMPT}


@router.put("/prompt")
def put_prompt(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.chat_prompt.save(body.text)
    return get_prompt()


@router.post("/index")
async def index(body: ChatIndexRequest):
    """Ein Dokument schrittweise einbetten: je Aufruf ein Paket, bis missing 0 ist."""
    return await run_llm(retrieval.index(dump(body.passages)))


@router.post("/search")
async def search(body: ChatRequest):
    """Absätze suchen, die zur Frage passen."""
    return await run_llm(retrieval.find_passages(body.name, original_question(body.question), dump(body.history), dump(body.passages),
                                                 dump(body.parts), body.only, body.half))


@router.post("/answer")
async def answer(body: ChatRequest):
    """Frage aus den gefundenen Absätzen beantworten, jede Aussage mit Quellen."""
    return await run_llm(chat.answer(body.name, original_question(body.question), dump(body.history), dump(body.passages),
                                     settings.chat_prompt.load()))
