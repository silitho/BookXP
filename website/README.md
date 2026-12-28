# BookXP website

The source of <https://silitho.github.io/BookXP/>. `.github/workflows/pages.yml` builds and publishes
it when a change to this folder, `help.md`, `help_de.md` or `pyproject.toml` reaches `main`.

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
