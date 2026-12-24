"""Chat mit den Unterlagen."""
from pydantic import BaseModel, Field, field_validator

from models.common import Name, Phase, not_blank
from models.tender import Passage


class ChatPassage(Passage):
    parts: list[str] = []   # Teile der RFx-Anatomie, denen die KI den Absatz zugeordnet hat


class ChatIndexRequest(BaseModel):
    passages: list[Passage] = Field(min_length=1)


class ChatTurn(BaseModel):
    """Frühere Frage mit Antwort."""
    question: str = Field(max_length=2000)
    answer: str = Field("", max_length=20000)


class ChatPart(BaseModel):
    """Teil der RFx-Anatomie, dem die Frage zugeordnet werden kann."""
    id: str = Field(max_length=60)
    name: str = Field(max_length=100)
    description: str = Field("", max_length=2000)


class ChatRequest(BaseModel):
    """Frage zu den Unterlagen. passages: bei der Suche alle Absätze, bei der Antwort die gefundenen."""
    name: Name
    question: str = Field(max_length=2000)
    history: list[ChatTurn] = Field([], max_length=20)
    passages: list[ChatPassage] = Field(min_length=1)
    parts: list[ChatPart] = []     # Teile, denen die Frage zugeordnet werden kann, leer = nicht zuordnen
    only: str = Field("", max_length=60)   # von Hand gewählt: nur in diesem Teil suchen
    half: bool = False             # nur halb so viel Text liefern, wenn noch Text aus einem Referenzdokument dazukommt
    phase: Phase = ""              # nur Fragenkatalog: Bei RFI sagt die KI auch, ob die Frage in diese Phase passt

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Frage eingeben.")
