"""Management-Bericht."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from models.common import Amount, Name, Risk
from models.tender import Passage


class ReportItem(BaseModel):
    label: str = ""
    text: str
    sources: list[int] = []
    unverified: bool = False   # eine Zahl im Eintrag steht in keiner der Quellen


class AnalysisRequest(BaseModel):
    name: Name
    kind: Literal["content", "contract"]
    passages: list[Passage] = Field(min_length=1)


class CondenseRequest(BaseModel):
    name: Name
    key: str = Field(max_length=60)
    items: list[ReportItem] = Field(min_length=1)
    passages: list[Passage] = []


class ReportClause(BaseModel):
    clause: str = ""
    topic: str = ""
    risk: Risk
    issue: str
    quote: str = ""
    measure: str = ""
    legal: bool = False   # Legal hat Vergleichbares früher beanstandet
    sources: list[int] = []


class ReportRequest(BaseModel):
    title: Name
    client: str = ""
    verdict: str = ""
    deadline: date | None = None
    volume_eur: Amount | None = None
    content: dict[str, list[ReportItem]] = {}
    contract: dict[str, list[ReportItem]] = {}
    clauses: list[ReportClause] = []
    passages: list[Passage] = []
