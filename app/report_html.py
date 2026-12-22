"""Aussehen des Management-Berichts: eine HTML-Datei ohne externe Bestandteile, zwei Seiten zum Umblättern."""
import base64
import re
from html import escape
from pathlib import Path

from models import ReportItem, ReportRequest

# Icon steckt in der Datei, damit der Bericht auch ohne die App vollständig ist
ICON = base64.b64encode((Path(__file__).parent / "static/img/favicon.svg").read_bytes()).decode()
VERDICTS = {"RFI": "eher RFI", "RFP": "eher RFP"}

CSS = """
:root{--navy:#0b1f3d;--blue:#1f5fbf;--link:#2b6cd4;--text:#0f1f38;--muted:#5b6b82;--line:#dde4ee;--soft:#f6f8fc;--orange:#ff8c00;--red:#b3261e;--amber:#c58a00}
*{box-sizing:border-box}
body{margin:0;padding:24px;background:#e3e9f2;color:var(--text);font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
.stage{max-width:1240px;margin:0 auto;perspective:2600px}
.sheet{display:grid;transform-style:preserve-3d;transition:transform .9s cubic-bezier(.4,.1,.2,1)}
.sheet.turned{transform:rotateY(-180deg)}
.page{grid-area:1/1;display:flex;flex-direction:column;background:#fff;border-radius:6px;box-shadow:0 10px 34px rgba(15,31,56,.22);backface-visibility:hidden;-webkit-backface-visibility:hidden;overflow:hidden}
.page.back{transform:rotateY(180deg)}
.head{padding:20px 28px 16px;background:var(--navy);color:#fff}
.head .kind{font:600 11px/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:#8ea3c0}
.head h1{margin:8px 0 10px;font-size:25px;line-height:1.2;font-weight:600;overflow-wrap:anywhere}
.facts{display:flex;flex-wrap:wrap;gap:6px 24px;font-size:13px;color:#c9d5e6}
.facts b{color:#fff;font-weight:600}
.body{flex:1;display:grid;grid-template-columns:repeat(6,1fr);gap:18px 24px;align-content:start;padding:20px 28px}
section{grid-column:span 2;min-width:0}
section.w3{grid-column:span 3}section.w4{grid-column:span 4}section.w6{grid-column:span 6}
h2{margin:0 0 7px;padding-bottom:4px;border-bottom:2px solid var(--blue);font-size:13.5px;color:var(--navy)}
section.alert h2{border-color:var(--orange)}
ul{margin:0;padding:0;list-style:none}
li{margin-bottom:5px;overflow-wrap:anywhere}
li b{color:var(--navy)}
.none{color:var(--muted);font-style:italic}
a.ref{color:var(--link);font-size:11px;font-weight:600;text-decoration:none;white-space:nowrap}
.check{font-size:11px;font-weight:600;color:var(--amber);white-space:nowrap}
.bar{height:6px;margin-top:3px;background:var(--line);border-radius:3px}.bar i{display:block;height:100%;background:var(--blue);border-radius:3px}
.time li{position:relative;padding-left:16px}
.time li::before{content:"";position:absolute;left:0;top:6px;width:8px;height:8px;border-radius:50%;background:var(--blue)}
.time li:not(:last-child)::after{content:"";position:absolute;left:3.5px;top:16px;bottom:-9px;width:1px;background:var(--line)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.tiles li{margin:0;padding:9px 11px;background:var(--soft);border-left:3px solid var(--blue);border-radius:4px}
.tiles li b{display:block}
table{width:100%;border-collapse:collapse}
th{padding:5px 8px;text-align:left;font-size:11.5px;color:var(--muted);border-bottom:1px solid var(--line)}
td{padding:7px 8px;vertical-align:top;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
td q{display:block;margin-top:2px;font-size:12px;font-style:italic;color:var(--muted)}
.risk{display:inline-block;white-space:nowrap;padding:0 6px;border-radius:3px;font-size:11.5px;font-weight:600;color:#fff;background:var(--muted)}
.risk.hoch{background:var(--red)}.risk.mittel{background:var(--amber)}
.legal{display:block;margin-top:3px;font-size:11.5px;font-weight:600;color:var(--red)}
.foot{display:flex;justify-content:space-between;gap:16px;padding:9px 28px;border-top:1px solid var(--line);font-size:11.5px;color:var(--muted)}
.nav{display:flex;justify-content:center;align-items:center;gap:14px;margin:18px 0}
.nav button{padding:8px 18px;border:0;border-radius:4px;background:var(--blue);color:#fff;font:600 14px/1.3 inherit;font-family:inherit;cursor:pointer}
.nav button:disabled{opacity:.35;cursor:default}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--orange);outline-offset:2px}
details{max-width:1240px;margin:0 auto;padding:12px 20px;background:#fff;border-radius:6px}
summary{cursor:pointer;font-weight:600}
.src{margin:10px 0;font-size:13px;overflow-wrap:anywhere}.src b{color:var(--link)}.src:target{background:#fff3e0}
@media screen and (max-width:900px){body{padding:10px}.body{grid-template-columns:1fr;padding:16px}section,section.w3,section.w4,section.w6{grid-column:1}.head{padding:16px}.foot{flex-direction:column;padding:9px 16px}
table,tbody,tr,td{display:block}thead{display:none}td{border:0;padding:3px 0}tr{padding:8px 0;border-bottom:1px solid var(--line)}}
@media(prefers-reduced-motion:reduce){.sheet{transition:none}}
@media print{@page{size:A4 landscape;margin:0}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{padding:0;background:#fff;font-size:10px;line-height:1.32}.nav,details{display:none}.stage{max-width:none;perspective:none}
.sheet,.sheet.turned{display:block;transform:none}.page,.page.back{display:block;min-height:209mm;overflow:visible;transform:none;border-radius:0;box-shadow:none;break-after:page}section li,tr{break-inside:avoid}h2{break-after:avoid}.page.back{break-after:auto}
.head{padding:9px 24px 8px}.head h1{margin:4px 0 5px;font-size:17px}.facts{font-size:10px}.body{grid-template-columns:repeat(6,1fr);gap:8px 18px;padding:9px 24px}
section{grid-column:span 2}section.w3{grid-column:span 3}section.w4{grid-column:span 4}section.w6{grid-column:span 6}
h2{margin-bottom:4px;font-size:11px}li{margin-bottom:2px}.bar{height:4px;margin-top:1px}td{padding:3px 6px}td q,.legal,.risk,.check,a.ref,.foot{font-size:8.5px}.tiles li{padding:5px 8px}.foot{padding:4px 24px}}
"""

# Blättern per Knopf, Pfeiltasten und Wischen. Die verdeckte Seite ist für Tastatur und Vorleser ausgeblendet.
JS = """
(function(){var s=document.querySelector('.sheet'),p=document.querySelectorAll('.page'),b=document.querySelectorAll('.nav button'),n=document.getElementById('num'),x=null;
function show(i){s.classList.toggle('turned',i===1);p[0].inert=i===1;p[1].inert=i===0;b[0].disabled=i===0;b[1].disabled=i===1;n.textContent='Seite '+(i+1)+' von 2'}
b[0].onclick=function(){show(0);b[1].focus()};b[1].onclick=function(){show(1);b[0].focus()};
document.addEventListener('keydown',function(e){if(e.key==='ArrowRight')show(1);if(e.key==='ArrowLeft')show(0)});
s.addEventListener('touchstart',function(e){x=e.touches[0].clientX},{passive:true});
s.addEventListener('touchend',function(e){var d=e.changedTouches[0].clientX-x;if(Math.abs(d)>70)show(d<0?1:0)},{passive:true});
document.addEventListener('click',function(e){if(e.target.closest('a.ref'))document.querySelector('details').open=true});
show(0)})();
"""


def _refs(sources: list[int]) -> str:
    return " ".join(f'<a class="ref" href="#q{n}">[{n}]</a>' for n in sources) or '<span class="check">ohne Quelle</span>'


def _item(i: ReportItem, extra: str = "") -> str:
    label = f"<b>{escape(i.label)}</b> " if i.label else ""
    check = ' <span class="check">Zahl prüfen</span>' if i.unverified else ""
    return f"<li>{label}{escape(i.text)} {_refs(i.sources)}{check}{extra}</li>"


def _bar(i: ReportItem) -> str:
    match = re.search(r"(\d{1,3})(?:[.,]\d+)?\s*(?:%|Prozent)", i.label)
    return f'<div class="bar"><i style="width:{min(int(match.group(1)), 100)}%"></i></div>' if match else ""


def _section(title: str, items: list[ReportItem], css: str = "", list_css: str = "", bars: bool = False) -> str:
    body = "".join(_item(i, _bar(i) if bars else "") for i in items)
    body = f'<ul class="{list_css}">{body}</ul>' if body else '<div class="none">In den Unterlagen nichts gefunden.</div>'
    return f'<section class="{css}"><h2>{escape(title)}</h2>{body}</section>'


def _head(req: ReportRequest, kind: str) -> str:
    facts = [("Einstufung", VERDICTS.get(req.verdict, "nicht eindeutig")), ("Auftraggeber", req.client),
             ("Abgabefrist", f"{req.deadline:%d.%m.%Y}" if req.deadline else ""),
             ("Volumen", f"{req.volume_eur:,.0f} €".replace(",", ".") if req.volume_eur is not None else "")]
    listing = "".join(f"<span>{k}: <b>{escape(v)}</b></span>" for k, v in facts if v)
    return f'<div class="head"><div class="kind">{kind}</div><h1>{escape(req.title)}</h1><div class="facts">{listing}</div></div>'


def _foot(page: int) -> str:
    return (f'<div class="foot"><span>Von einem lokalen Sprachmodell erstellt, vor Entscheidungen anhand der Quellen prüfen.'
            f'{" Keine Rechtsberatung." if page == 2 else ""}</span><span>probe-ARC · {page}/2</span></div>')


def _content(req: ReportRequest) -> str:
    c = lambda key: req.content.get(key, [])
    if not any(req.content.values()):
        return '<section class="w6"><div class="none">Die inhaltliche Analyse konnte nicht erstellt werden.</div></section>'
    return "".join((
        _section("Aufgabenstellung", c("aufgabe"), "w3"), _section("Scope", c("scope"), "w3"),
        _section("Muss-Anforderungen", c("muss"), "w3"), _section("Soll-Anforderungen", c("soll"), "w3"),
        _section("Bewertungskriterien", c("kriterien"), bars=True), _section("Termine", c("termine"), list_css="time"),
        _section("Deliverables", c("deliverables")),
        _section("Kompetenzen", c("kompetenzen"), "w3"), _section("Nachweise", c("nachweise"), "w3"),
        _section("Risiken", c("risiken"), "w3 alert"), _section("Offene Punkte", c("offene_punkte"), "w3 alert")))


def _clause_rows(req: ReportRequest) -> str:
    """Ungewöhnliche Bedingungen. Risiko, Legal-Hinweis und Gegenmaßnahme kommen aus der Prüfung derselben Textstelle."""
    items = req.contract.get("ungewoehnlich", [])
    if not items:
        return '<div class="none">Nichts gefunden. Das ersetzt keine eigene Durchsicht.</div>'
    rows = ""
    for i in items:
        found = [x for x in req.clauses if set(x.sources) & set(i.sources)]   # höchstes Risiko steht vorn
        risk = f'<span class="risk {found[0].risk}">{found[0].risk}</span>' if found else "–"
        legal = '<span class="legal">Legal hat Vergleichbares schon beanstandet</span>' if any(x.legal for x in found) else ""
        measure = next((x.measure for x in found if x.measure), "")
        check = ' <span class="check">Zahl prüfen</span>' if i.unverified else ""
        rows += (f"<tr><td>{risk}</td><td><b>{escape(i.label) or '–'}</b></td><td>{escape(i.text)} {_refs(i.sources)}{check}{legal}</td>"
                 f"<td>{escape(measure) or '–'}</td></tr>")
    return ('<table><thead><tr><th style="width:84px">Risiko</th><th style="width:130px">Ziffer</th><th>Bedingung</th><th style="width:32%">Handlungsmöglichkeit</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>")


def _contract(req: ReportRequest) -> str:
    c = lambda key: req.contract.get(key, [])
    if not any(req.contract.values()):
        return '<section class="w6"><div class="none">Zu den Vertragsbedingungen liegt keine Analyse vor.</div></section>'
    return "".join((
        _section("Vertragsmodell", c("vertragsmodell")), _section("Haftung und Gewährleistung", c("haftung")),
        _section("Vertragsstrafen", c("strafen"), "alert"),
        _section("IP und Nutzungsrechte", c("ip")), _section("Zahlungsbedingungen und Preisbindung", c("zahlung")),
        _section("Kündigung", c("kuendigung")), _section("Compliance", c("compliance"), "w6", "tiles"),
        f'<section class="w6 alert"><h2>Ungewöhnliche oder nicht akzeptable Bedingungen</h2>{_clause_rows(req)}</section>'))


def render(req: ReportRequest) -> str:
    groups = [*req.content.values(), *req.contract.values(), req.clauses]
    used = {n for items in groups for i in items for n in i.sources}
    sources = "".join(
        f'<div class="src" id="q{x.number}"><b>[{x.number}] {escape(x.document)}{escape(", " + x.location) if x.location else ""}</b><br>'
        f'„{escape(" ".join(x.text.split()))}“</div>' for x in req.passages if x.number in used)
    return (
        '<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta name="robots" content="noindex"><title>{escape(req.title)}</title><link rel="icon" href="data:image/svg+xml;base64,{ICON}"><style>{CSS}</style></head><body>'
        '<main class="stage"><div class="sheet">'
        f'<article class="page">{_head(req, "Inhaltliche Analyse")}<div class="body">{_content(req)}</div>{_foot(1)}</article>'
        f'<article class="page back">{_head(req, "Vertragliche Analyse")}<div class="body">{_contract(req)}</div>{_foot(2)}</article>'
        '</div></main><div class="nav"><button type="button">‹ Inhalt</button><span id="num" aria-live="polite">Seite 1 von 2</span>'
        '<button type="button">Vertrag ›</button></div>'
        f'<details><summary>Quellen</summary>{sources or "Keine Quellen vorhanden."}</details><script>{JS}</script></body></html>')
