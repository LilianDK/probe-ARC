# Regeln für jede neue Version

- `app/VERSION` hochzählen und in `app/static/release-notes.md` oben eine kurze Zusammenfassung der Version ergänzen.
- Haben sich Pakete geändert, das in der Zusammenfassung in einem Punkt nennen.
- Die SBOM unter `sbom/` erzeugt der Workflow `docker-hub.yml` nach dem Bau auf `main`. Nicht von Hand bearbeiten, aber nach dem
  Bau prüfen, ob der Commit `sbom: probe-arc sha-…` zum neuen Image angekommen ist.
