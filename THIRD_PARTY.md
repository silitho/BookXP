# Third party

- `src/bkx/data/*.tsv`: opening names from [lichess-org/chess-openings](https://github.com/lichess-org/chess-openings), CC0 Public Domain Dedication. Copied 28.12.2026.
- [python-chess](https://github.com/niklasf/python-chess), GPL-3.0-or-later (dependency)
- [Textual](https://github.com/Textualize/textual) and [textual-serve](https://github.com/Textualize/textual-serve), MIT (dependencies)
- Chess figures in `src/bkx/data/web.html`: from the SiCE website (Michael's own drawings, `website/src/pieces.py`)
- [jja](https://git.sr.ht/~alip/jja), GPL-3.0-or-later: optional, run as a separate program, not shipped with BookXP; builds for macOS at [silitho/jja](https://github.com/silitho/jja/releases)
- pywebview, BSD (optional dependency)
- [textual-image](https://github.com/lnqs/textual-image), LGPL-3.0-or-later, and [Pillow](https://python-pillow.org/), MIT-CMU (dependencies, Python 3.12 or newer)
- `src/bkx/data/pieces/*.png`: the same figures, made by `tools/make_pieces.py`

Website only (the program on the home page):

- [Pyodide](https://pyodide.org), MPL-2.0, and [Rich](https://github.com/Textualize/rich), MIT
- [xterm.js](https://xtermjs.org), MIT (`website/src/vendor/xterm.LICENSE`)
- `website/src/demo/sample.bin`: made from the [Lichess database](https://database.lichess.org), CC0
