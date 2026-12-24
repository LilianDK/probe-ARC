"""Arbeitsliste eines Opportunity Files als Excel-Datei."""
import io
import re

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from defaults import STATUSES
from models.worklist import WorklistExport

COLUMNS = (("Kategorie", 26), ("Art", 22), ("Eintrag", 70), ("Status", 19), ("Zuständig, Notiz", 34), ("Quelle", 42))
STATUS_COLUMN = 3
STATUS = {x["value"]: f'{x["value"]} % {x["name"]}' for x in STATUSES}
COLORS = {0: "E3E8EF", 25: "FFDDA8", 50: "C9DDFB", 80: "DDD0F5", 100: "C5E8D0"}   # helle Töne der Farben aus static/css/theme.css
HEAD_ROW = 3
MAX_CELL = 32767   # Grenze von Excel


def _cell(sheet, value: str, **style) -> WriteOnlyCell:
    """Immer Text: Ein Eintrag wie „=…“ aus den Unterlagen darf in Excel nicht als Formel laufen."""
    cell = WriteOnlyCell(sheet, value=None)
    cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)[:MAX_CELL]
    cell.data_type = "s"
    cell.quotePrefix = True
    for key, x in style.items():
        setattr(cell, key, x)
    return cell


def build(req: WorklistExport) -> bytes:
    book = Workbook(write_only=True)
    sheet = book.create_sheet(re.sub(r"[\[\]:*?/\\]", " ", req.name).strip(" '")[:31] or "Arbeitsliste")
    for i, (_, width) in enumerate(COLUMNS, 1):
        sheet.column_dimensions[get_column_letter(i)].width = width
    sheet.freeze_panes = f"A{HEAD_ROW + 1}"
    sheet.auto_filter.ref = f"A{HEAD_ROW}:{get_column_letter(len(COLUMNS))}{HEAD_ROW + len(req.rows)}"
    sheet.print_title_rows = f"{HEAD_ROW}:{HEAD_ROW}"
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToHeight = 0
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.append([_cell(sheet, f"{req.name}: {req.title}", font=Font(bold=True, size=14))])
    sheet.append([])
    sheet.append([_cell(sheet, name, font=Font(bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor="0B1F3D")) for name, _ in COLUMNS])
    wrap = Alignment(wrap_text=True, vertical="top")
    for r in req.rows:
        values = (r.category, r.kind, r.text, STATUS[r.status], r.note, r.source)
        cells = [_cell(sheet, v, alignment=wrap) for v in values]
        cells[STATUS_COLUMN].fill = PatternFill("solid", fgColor=COLORS[r.status])
        sheet.append(cells)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()
