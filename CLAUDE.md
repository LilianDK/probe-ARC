# Rules for every new version

- Increase `app/VERSION` and add a short summary of the version at the top of `app/static/release-notes.md` (German) and
  `app/static/release-notes.en.md` (English).
- If packages have changed, mention this in one point of the summary.
- Documentation on GitHub is written in English. The interface is written in German in the code; add the English version of every new text to
  `app/static/js/lang-en.js` (checked by `tests/test_lang.py`).
- The workflow `docker-hub.yml` creates the SBOM under `sbom/` after the build on `main`. Do not edit it by hand, but check after the
  build whether the commit `sbom: probe-arc sha-…` for the new image has arrived.
