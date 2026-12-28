# BookXP (Book Explorer)

Kleines Terminal-Werkzeug zum Ansehen von Schach-Eröffnungsbüchern (Polyglot `.bin`, PGN, EPD).

**Zuerst lesen:** `docs/uebergabe/UEBERGABE.md` (Stand und offene Punkte; nur lokal, nicht im Repository), dann [docs/SPEC.md](docs/SPEC.md). Ideen: [docs/IDEEN.md](docs/IDEEN.md).

## Festgelegt

- Eigenes Werkzeug, nicht Teil von BenchLab
- Python, python-chess, Textual, Unicode-Figuren
- Kern (`src/bkx/core.py`) getrennt von der Oberfläche; Browser über textual-serve
- Ziel: klein und schnell

## Arbeitsweise

- Kommunikation auf Deutsch
- Tests: `.venv/bin/pytest`. Tests entstehen aus der Spezifikation, nicht aus dem Code
- Bei jeder Änderung die letzte Stelle der Version hochzählen (`pyproject.toml`, `src/bkx/__init__.py`) und danach `tools/build_app.sh` ausführen, damit `build/bkx` immer aktuell ist
- Jede sichtbare Änderung in `docs/CHANGELOG.md`, `README.md`, `README_de.md` und `help.md` nachziehen
- Issues in Linear im Projekt „BookXP“; neue Issues nur auf Michaels Wunsch, mit Status „Backlog“, bei Arbeitsbeginn „In Progress“

## Wie bei SiCE (von dort übernommen, bei Bedarf ändern)

- Issues von Claude Code erhalten das Label `agent:claude`
- Commits unter Michaels Namen, ohne Zeilen, die Claude nennen
