# BookXP website

The source of <https://silitho.github.io/BookXP/>. `.github/workflows/pages.yml` builds and publishes
it when a change to this folder, `src/bkx/`, `help.md`, `help_de.md` or `pyproject.toml` reaches `main`.

Try it locally:

```
.venv/bin/python website/build.py
.venv/bin/python website/check_links.py
```

The result is in `website/site/`, English at the root and German in `de/`.

- **Text:** `src/*.html`. `[[Deutsch||English]]` holds both languages, `{{name}}` is filled in by `build.py`.
- **Documentation page:** comes from `help.md`, the German one from `help_de.md`. A paragraph that starts with a bold label (`**Search:**`) becomes a section.
- **Wiki:** `wiki.py` builds the pages from the same two help files and `.github/workflows/wiki.yml` publishes them.
- **Screenshots:** `src/img/`. Web mode: `.venv/bin/python website/shots.py BOOK.bin` and `.venv/bin/python website/shots_features.py BOOK.bin SECOND.bin ENGINE` (need Google Chrome). Terminal mode (`terminal-*.png`): screenshots of BookXP in Ghostty, without the title bar.
- **Release:** the download buttons use the latest GitHub release.
- **Terminal on the home page:** BookXP itself, run by [Pyodide](https://pyodide.org) and drawn into [xterm.js](https://xtermjs.org). `src/demo/demo.py` is the Textual driver for the page (it also tells the page where the board picture goes), `src/demo/demo.js` the page's side. `build.py` packs `src/bkx` into `demo/bkx.zip`; `fetch_runtime.py` fetches Python and the packages once into `.cache/` (pinned by SHA-256, not in the repository; the site serves them itself). Licences: Pyodide MPL-2.0, python-chess GPL-3.0+, Textual, Rich and xterm.js MIT (`src/vendor/xterm.LICENSE`); each wheel carries its own.
- **Sample book:** `src/demo/sample.bin`, made with `.venv/bin/python website/demo_book.py GAMES.pgn.zst` from the [Lichess database](https://database.lichess.org) (CC0, `lichess_db_standard_rated_2013-01.pgn.zst`).
