"""Eintrag in spotter-ARC anlegen (POST /api/tenders). Wird nur nach OK in der Oberfläche aufgerufen."""
import httpx

import config


class SpotterError(Exception):
    pass


async def create(entry: dict) -> dict:
    """entry: Felder von spotter-ARC (title, client, source, url, deadline, volume_eur, notes). Liefert den neuen Eintrag."""
    if not config.SPOTTER_URL:
        raise SpotterError("spotter-ARC ist nicht eingerichtet (SPOTTER_URL fehlt).")
    url = f"{config.SPOTTER_URL}/api/tenders"
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            r = await client.get(url)
            r.raise_for_status()
            existing = r.json()
            same = any(t.get("title", "").strip().casefold() == entry["title"].casefold() and not t.get("example") for t in existing)
        except (httpx.HTTPError, httpx.InvalidURL, ValueError, AttributeError) as exc:
            raise SpotterError(f"spotter-ARC nicht erreichbar ({exc.__class__.__name__}). Es wurde nichts angelegt.")
        if same:
            raise SpotterError("In spotter-ARC gibt es schon einen Eintrag mit diesem Titel. Bitte dort prüfen oder den Titel ändern.")
        try:
            r = await client.post(url, json=entry)
        except httpx.HTTPError as exc:
            raise SpotterError(f"Keine Antwort von spotter-ARC ({exc.__class__.__name__}). Bitte dort nachsehen, ob der Eintrag angelegt wurde.")
    if r.status_code != 201:
        raise SpotterError(f"spotter-ARC hat den Eintrag abgelehnt (Fehler {r.status_code}): {r.text[:300]}")
    return r.json()
