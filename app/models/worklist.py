"""Arbeitsliste eines Opportunity Files: Kategorien, Prüfliste, Bearbeitungsstände und Export."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from models.common import Name, not_blank
from models.tender import Passage

Status = Literal[0, 25, 50, 80, 100]               # Stufen aus defaults.STATUSES


class Category(BaseModel):
    """Kategorie der Arbeitsliste."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    description: str = Field("", max_length=200)   # Kurzbeschreibung in der Auswahl
    preset: bool = False                      # in neuen Opportunity Files ausgewählt
    sources: list[str] = []                   # Einträge der Auswertung: wie in defaults.py
    task: str = Field("", max_length=2000)    # wonach die KI die Unterlagen durchsucht, leer = nicht durchsuchen
    entry: str = Field("", max_length=40)     # Bezeichnung einer selbst ergänzten Zeile, z. B. "Partner"

    @field_validator("name")
    @classmethod
    def category_not_blank(cls, v: str) -> str:
        return not_blank(v, "Jede Kategorie braucht einen Namen.")


class WorklistSettings(BaseModel):
    text: str = Field("", max_length=100)       # Name der Arbeitsliste, leer = Standard
    categories: list[Category] | None = None    # None = Standard


class CategoryChoice(BaseModel):
    """Kategorie für eine Ausschreibung hinzunehmen oder weglassen."""
    id: str = Field(min_length=1, max_length=60)
    selected: bool


class CheckCategory(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    task: str = Field(min_length=1, max_length=2000)


class CheckFindRequest(BaseModel):
    name: Name
    categories: list[CheckCategory] = Field(min_length=1)
    passages: list[Passage] = Field(min_length=1)


class CheckedDocument(BaseModel):
    """Kategorie mit den Beschreibungen der Stellen, die in einem Dokument gefunden wurden."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(max_length=100)
    texts: list[str] = Field(min_length=1)


class CheckDescribeRequest(BaseModel):
    name: Name
    document: Name
    categories: list[CheckedDocument] = Field(min_length=1)


class CheckKey(BaseModel):
    """Ein Dokument oder eine Stelle darin, je Kategorie höchstens einmal."""
    category: str = Field(min_length=1, max_length=60)
    document: Name
    whole: bool = False   # das ganze Dokument, sonst die Stelle location
    location: str = Field("", max_length=1000)


class CheckItem(CheckKey):
    text: str = Field("", max_length=5000)   # was zu prüfen und zu klären ist
    sources: list[int] = []


class CheckResult(BaseModel):
    """Ergebnis der KI für ein Dokument. Es ersetzt die früheren Vorschläge zu diesen Kategorien."""
    document: Name
    categories: list[str] = Field(min_length=1)
    items: list[CheckItem]


class Progress(BaseModel):
    """Bearbeitungsstand zu einem Eintrag der Arbeitsliste oder zu einer Bieterfrage."""
    section: str = Field(max_length=80)
    text: str = Field(min_length=1, max_length=5000)
    status: Status = 0
    note: str = Field("", max_length=2000)
    category: str = Field("", max_length=60)   # von Hand gewählte Kategorie, leer = nach den Quellen
    remove: bool = False                       # eigenen Eintrag löschen


class WorklistRow(BaseModel):
    category: str = ""
    kind: str = ""      # z. B. Muss-Anforderungen
    text: str
    status: Status = 0
    note: str = ""
    source: str = ""


class WorklistExport(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    title: Name
    rows: list[WorklistRow] = Field(max_length=10000)
