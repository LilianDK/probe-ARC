"""Ausgabedokumente: ein ZIP mit einem Ordner je Anatomie-Teil und darin Auswertung und Fragenkatalog als Word-Dateien mit Quellen."""
import io
import re
import zipfile

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm, Pt, RGBColor

from models import ExportPart, ExportRequest, Passage, Point
from report_html import render

NAVY, BLUE, MUTED = RGBColor(0x0B, 0x1F, 0x3D), RGBColor(0x1F, 0x5F, 0xBF), RGBColor(0x5B, 0x6B, 0x82)
VERDICTS = {"RFI": "eher RFI", "RFP": "eher RFP"}


def clean(text: str) -> str:
    """Steuerzeichen entfernen, die Word-Dateien beschädigen."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]", "", text)


def safe_name(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", name).strip(" ._")[:80] or "Teil"


def _document(title: str, subtitle: str):
    doc = Document()
    doc.styles["Normal"].font.name = "Segoe UI"
    doc.styles["Normal"].font.size = Pt(10.5)
    for name, size in (("Title", 22), ("Heading 1", 14)):
        style = doc.styles[name]
        style.font.name, style.font.size, style.font.color.rgb = "Segoe UI", Pt(size), NAVY
        fonts = style.element.rPr.rFonts  # Design-Schriften der Vorlage hätten sonst Vorrang
        for key in list(fonts.attrib):
            if key.endswith("Theme"):
                del fonts.attrib[key]
    doc.add_paragraph(clean(title), style="Title")
    doc.add_paragraph().add_run(clean(subtitle)).font.color.rgb = MUTED
    return doc


def _hint(doc) -> None:
    run = doc.add_paragraph().add_run("Von einem lokalen Sprachmodell erstellt. Bitte vor der Verwendung anhand der Quellen prüfen.")
    run.italic, run.font.color.rgb = True, MUTED


def _points(doc, heading: str, points: list[Point]) -> None:
    if not points:
        return
    doc.add_heading(heading, 1)
    for p in points:
        par = doc.add_paragraph(clean(p.text) + " ", style="List Bullet")
        ref = par.add_run("".join(f"[{n}]" for n in p.sources) or "(ohne Quelle)")
        ref.font.color.rgb = BLUE


def _sources(doc, heading: str, passages: list[Passage]) -> None:
    if not passages:
        return
    doc.add_heading(heading, 1)
    for x in passages:
        par = doc.add_paragraph()
        head = par.add_run(clean(f"[{x.number}] {x.document}{', ' + x.location if x.location else ''}"))
        head.bold, head.font.color.rgb = True, BLUE
        par.add_run(clean(f"\n„{' '.join(x.text.split())}“"))


def _bytes(doc) -> bytes:
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def _classification(req: ExportRequest) -> bytes:
    doc = _document(f"Einstufung: {VERDICTS.get(req.verdict, 'nicht eindeutig')}", f"Ausschreibung: {req.name}")
    doc.add_heading("Begründung", 1)
    doc.add_paragraph(clean(req.reasoning))
    if req.evidence:
        doc.add_heading("Belege", 1)
    for e in req.evidence:
        par = doc.add_paragraph()
        head = par.add_run(clean(f"[{e.number}] {e.direction} · {e.document}{', ' + e.location if e.location else ''}"))
        head.bold, head.font.color.rgb = True, BLUE
        par.add_run(clean(f"\n„{e.quote}“\n{e.reason}"))
    doc.add_heading("Ausgewertete Dokumente", 1)
    for name in req.documents:
        doc.add_paragraph(clean(name), style="List Bullet")
    if req.warnings:
        doc.add_heading("Nicht oder nur teilweise ausgewertet", 1)
        for w in req.warnings:
            doc.add_paragraph(clean(w), style="List Bullet")
    _hint(doc)
    return _bytes(doc)


def _overview(req: ExportRequest) -> bytes:
    doc = _document("Worum geht es?", f"Ausschreibung: {req.name} · Einstufung: {VERDICTS.get(req.verdict, 'nicht eindeutig')}")
    _points(doc, "Zusammenfassung", req.summary)
    _sources(doc, "Quellen", req.summary_passages)
    _hint(doc)
    return _bytes(doc)


def _landscape(doc) -> None:
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Cm(29.7), Cm(21)
    section.left_margin = section.right_margin = Cm(2)


def _places(part: ExportPart, sources: list[int]) -> str:
    passages = {x.number: x for x in part.passages}
    return "\n".join(dict.fromkeys(f"{x.document}{', ' + x.location if x.location else ''}"
                                   for n in sources if (x := passages.get(n)))) or "ohne Quelle"


def _table(doc, columns: tuple, rows: list[tuple]) -> None:
    """columns: (Titel, Breite in cm)"""
    table = doc.add_table(rows=1, cols=len(columns), style="Light Grid Accent 1")
    table.autofit = False
    for cell, (title, _) in zip(table.rows[0].cells, columns):
        cell.text = title
    for row in rows:
        for cell, value in zip(table.add_row().cells, row):
            cell.text = clean(value)
    for column, (_, width) in zip(table.columns, columns):
        column.width = Cm(width)   # Word liest die Zellbreite, LibreOffice die Spaltenbreite
    for row in table.rows:
        for cell, (_, width) in zip(row.cells, columns):
            cell.width = Cm(width)
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(9)


def _measures(finding) -> str:
    return "\n".join(f"{m.kind.capitalize()}: {m.text}" if m.kind else m.text for m in finding.measures) or "–"


def _predictions(req: ExportRequest, part: ExportPart) -> bytes:
    doc = _document(f"Voraussichtliche Einwände von Legal: {part.name}", f"Ausschreibung: {req.name}")
    _landscape(doc)
    if part.predict_failed:
        doc.add_paragraph("Achtung: Der Abgleich ist unvollständig, ein Teil der Textstellen konnte nicht verglichen werden.")
    if part.predictions:
        _table(doc, (("Einspruch", 2.0), ("Ziffer", 2.2), ("Wortlaut", 5.0), ("Erwarteter Einwand", 4.2), ("Risiko", 3.8),
                     ("Handlungsmöglichkeiten", 5.4), ("Herkunft", 3.1)),
               [(p.risk, p.clause or p.topic, f"„{p.quote}“\n{_places(part, p.sources)}", p.objection, p.issue, _measures(p),
                 "\n".join(dict.fromkeys(f"{x.organisation}: {x.document}{', ' + x.location if x.location else ''}" for x in p.precedents)))
                for p in part.predictions])
    else:
        doc.add_paragraph("Zu den früheren Kommentaren wurde keine vergleichbare Ziffer gefunden. Neue Probleme kann der Abgleich nicht erkennen.")
    doc.add_paragraph()
    doc.add_paragraph("Vorhersage aus früheren Kommentaren, keine Rechtsberatung und keine Stellungnahme der Rechtsabteilung.")
    _hint(doc)
    return _bytes(doc)


def _review(req: ExportRequest, part: ExportPart) -> bytes:
    doc = _document(f"Kritische Prüfung: {part.name}", f"Ausschreibung: {req.name}")
    _landscape(doc)
    if part.review_failed:
        doc.add_paragraph("Achtung: Die Prüfung ist unvollständig, ein Teil der Textstellen konnte nicht geprüft werden.")
    if part.findings:
        _table(doc, (("Risiko", 1.7), ("Ziffer", 2.2), ("Thema", 2.8), ("Problem", 4.8), ("Wortlaut", 4.6), ("Handlungsmöglichkeiten", 5.6), ("Fundstelle", 3.8)),
               [(f.risk, f.clause or "–", f.topic, f.issue, f"„{f.quote}“", _measures(f), _places(part, f.sources)) for f in part.findings])
    else:
        doc.add_paragraph("Es wurden keine ungünstigen Ziffern gefunden. Das ersetzt keine eigene Durchsicht.")
    doc.add_paragraph()
    doc.add_paragraph("Diese Prüfung ist eine Lesehilfe und keine Rechtsberatung.")
    _hint(doc)
    return _bytes(doc)


def _questions(req: ExportRequest, part: ExportPart) -> bytes:
    doc = _document(f"Fragenkatalog: {part.name}", f"Ausschreibung: {req.name}")
    _landscape(doc)
    if part.questions:
        _table(doc, (("Nr.", 1.2), ("Thema", 3.3), ("Was ist unklar?", 6.2), ("Bieterfrage", 7.6), ("Fundstelle", 4.6)),
               [(str(i), q.topic, q.issue, q.question, _places(part, q.sources)) for i, q in enumerate(part.questions, 1)])
    else:
        doc.add_paragraph("Zu diesem Teil wurden keine offenen Fragen gefunden.")
    doc.add_paragraph()
    _hint(doc)
    return _bytes(doc)


def build_archive(req: ExportRequest) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        if req.summary:
            zf.writestr("00 Überblick/Zusammenfassung.docx", _overview(req))
        zf.writestr("00 Überblick/Einstufung.docx", _classification(req))
        if req.report:
            zf.writestr("00 Überblick/Management-Bericht.html", render(req.report))
        for i, part in enumerate(req.parts, 1):
            doc = _document(part.name, f"Ausschreibung: {req.name} · Einstufung: {VERDICTS.get(req.verdict, 'nicht eindeutig')}")
            if part.error:
                doc.add_paragraph(clean(f"Dieser Teil konnte nicht ausgewertet werden: {part.error}"))
            elif not part.passages:
                doc.add_paragraph("In den Unterlagen wurde zu diesem Teil nichts gefunden.")
            _points(doc, "Zusammenfassung", part.summary)
            _points(doc, "Deutung", part.interpretation)
            used = {n for p in [*part.summary, *part.interpretation] for n in p.sources}
            _sources(doc, "Quellen", [x for x in part.passages if x.number in used])
            _sources(doc, "Weitere zugeordnete Textstellen", [x for x in part.passages if x.number not in used])
            _hint(doc)
            name = safe_name(part.name)
            zf.writestr(f"{i:02d} {name}/{name}.docx", _bytes(doc))
            if part.findings is not None:
                zf.writestr(f"{i:02d} {name}/Kritische Prüfung {name}.docx", _review(req, part))
            if part.predictions is not None:
                zf.writestr(f"{i:02d} {name}/Legal-Vorhersage {name}.docx", _predictions(req, part))
            if part.passages and not part.error:
                zf.writestr(f"{i:02d} {name}/Fragenkatalog {name}.docx", _questions(req, part))
        if req.unassigned:
            doc = _document("Nicht zugeordnete Textstellen", f"Ausschreibung: {req.name}")
            _sources(doc, "Textstellen", req.unassigned)
            zf.writestr(f"{len(req.parts) + 1:02d} Nicht zugeordnet/Nicht zugeordnet.docx", _bytes(doc))
    return out.getvalue()
