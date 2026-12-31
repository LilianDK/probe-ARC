"""Arbeitsliste eines Opportunity Files: Kategorien, Prüfliste, Bearbeitungsstände und Export."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from models.common import Name, not_blank
from models.tender import Passage

Status = Literal[0, 25, 50, 80, 100]               # Stufen aus defaults.STATUSES


class Category(BaseModel):
    """Kategorie der Arbeitsliste."""
    id: str = Field(min_length=1, max_length=60)  # Kennung der Kategorie
    name: str = Field(max_length=100)  # Name der Kategorie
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
    id: str = Field(min_length=1, max_length=60)  # Kennung der Kategorie
    selected: bool  # true = hinzunehmen, false = weglassen


class CheckCategory(BaseModel):
    id: str = Field(min_length=1, max_length=60)  # Kennung der Kategorie
    name: str = Field(max_length=100)  # Name der Kategorie
    task: str = Field(min_length=1, max_length=2000)  # wonach die KI die Unterlagen durchsucht


class CheckFindRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    categories: list[CheckCategory] = Field(min_length=1)  # Kategorien, zu denen Stellen gesucht werden
    passages: list[Passage] = Field(min_length=1)  # Absätze, die durchsucht werden


class CheckedDocument(BaseModel):
    """Kategorie mit den Beschreibungen der Stellen, die in einem Dokument gefunden wurden."""
    id: str = Field(min_length=1, max_length=60)  # Kennung der Kategorie
    name: str = Field(max_length=100)  # Name der Kategorie
    texts: list[str] = Field(min_length=1)  # Beschreibungen der gefundenen Stellen


class CheckDescribeRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    document: Name  # Name des Dokuments, das beschrieben wird
    categories: list[CheckedDocument] = Field(min_length=1)  # Kategorien, zu denen im Dokument etwas gefunden wurde


class CheckKey(BaseModel):
    """Ein Dokument oder eine Stelle darin, je Kategorie höchstens einmal."""
    category: str = Field(min_length=1, max_length=60)  # Kennung der Kategorie
    document: Name  # Name des Dokuments
    whole: bool = False   # das ganze Dokument, sonst die Stelle location
    location: str = Field("", max_length=1000)  # Fundstelle im Dokument, z. B. "Seite 3"


class CheckItem(CheckKey):
    text: str = Field("", max_length=5000)   # was zu prüfen und zu klären ist
    sources: list[int] = []  # Nummern der Absätze, in denen die Stelle steht


class CheckResult(BaseModel):
    """Ergebnis der KI für ein Dokument. Es ersetzt die früheren Vorschläge zu diesen Kategorien."""
    document: Name  # Name des durchsuchten Dokuments
    categories: list[str] = Field(min_length=1)  # Kennungen der durchsuchten Kategorien
    items: list[CheckItem]  # gefundene Stellen und das Dokument selbst, je mit Beschreibung


class Progress(BaseModel):
    """Bearbeitungsstand zu einem Eintrag der Arbeitsliste oder zu einer Bieterfrage."""
    section: str = Field(max_length=80)  # Bereich der Arbeitsliste, in dem der Eintrag steht
    text: str = Field(min_length=1, max_length=5000)  # Wortlaut des Eintrags, daran hängt der Stand
    status: Status = 0  # Fortschritt in Prozent: 0, 25, 50, 80 oder 100
    note: str = Field("", max_length=2000)  # Zuständigkeit und Notiz des Teams
    category: str = Field("", max_length=60)   # von Hand gewählte Kategorie, leer = nach den Quellen
    remove: bool = False                       # eigenen Eintrag löschen


class WorklistRow(BaseModel):
    category: str = ""  # Name der Kategorie
    kind: str = ""      # z. B. Muss-Anforderungen
    text: str  # Wortlaut des Eintrags
    status: Status = 0  # Fortschritt in Prozent: 0, 25, 50, 80 oder 100
    note: str = ""  # Zuständigkeit und Notiz des Teams
    source: str = ""  # Quelle des Eintrags als Text


class WorklistExport(BaseModel):
    name: str = Field(min_length=1, max_length=100)  # Name der Arbeitsliste, zugleich Name des Tabellenblatts
    title: Name  # Titel der Ausschreibung
    rows: list[WorklistRow] = Field(max_length=10000)  # Zeilen der Tabelle
