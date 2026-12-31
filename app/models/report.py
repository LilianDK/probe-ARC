"""Management-Bericht."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from models.common import Amount, Name, Risk
from models.tender import Passage


class ReportItem(BaseModel):
    label: str = ""  # Stichwort vor dem Eintrag, z. B. Datum oder Gewichtung
    text: str  # Aussage des Eintrags
    sources: list[int] = []  # Nummern der Absätze, die den Eintrag belegen
    unverified: bool = False   # eine Zahl im Eintrag steht in keiner der Quellen


class AnalysisRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    kind: Literal["content", "contract"]  # Seite des Berichts: content = Inhalt, contract = Vertrag
    passages: list[Passage] = Field(min_length=1)  # Absätze, aus denen die Angaben gelesen werden


class CondenseRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    key: str = Field(max_length=60)  # Bestandteil des Berichts, z. B. "termine", siehe defaults.py
    items: list[ReportItem] = Field(min_length=1)  # Einträge, die zusammengefasst werden
    passages: list[Passage] = []  # Absätze, auf die sich die Einträge stützen


class ReportClause(BaseModel):
    clause: str = ""  # Ziffer, z. B. "§ 7 Abs. 2"
    topic: str = ""  # Stichwort zum Inhalt der Ziffer
    risk: Risk  # Risiko hoch, mittel oder niedrig
    issue: str  # was an der Ziffer ungünstig ist
    quote: str = ""  # wörtliches Zitat aus dem Vertrag
    measure: str = ""  # Vorschlag, wie man mit dem Risiko umgeht
    legal: bool = False   # Legal hat Vergleichbares früher beanstandet
    sources: list[int] = []  # Nummern der Absätze, in denen die Ziffer steht


class ReportRequest(BaseModel):
    title: Name  # Titel der Ausschreibung
    client: str = ""  # Auftraggeber
    verdict: str = ""  # Einstufung: RFI, RFP oder unklar
    deadline: date | None = None  # Abgabefrist
    volume_eur: Amount | None = None  # Auftragswert in Euro
    content: dict[str, list[ReportItem]] = {}  # Angaben zum Inhalt je Bestandteil des Berichts
    contract: dict[str, list[ReportItem]] = {}  # Angaben zum Vertrag je Bestandteil des Berichts
    clauses: list[ReportClause] = []  # kritische Ziffern
    passages: list[Passage] = []  # Absätze, auf die der Bericht verweist
