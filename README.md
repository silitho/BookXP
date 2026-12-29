# BookXP (Book Explorer)

A small terminal tool to browse chess opening books: Polyglot `.bin`, PGN and EPD. It never changes a file it opened; anything written goes to a new file.

Website: <https://silitho.github.io/BookXP/> · Wiki: <https://github.com/silitho/BookXP/wiki>

## Terminal mode

![BookXP in the terminal: large board with drawn pieces, tree of the book moves and table of the moves](docs/img/terminal-en.png)

## Web mode

![BookXP in the browser: board with arrows, tree, table of the moves and the engine’s rating](docs/img/web-en.png)

## Install

On a Mac with Apple Silicon and macOS 27 or newer you can take the ready-made file from the [latest release](https://github.com/silitho/BookXP/releases/latest); it needs no Python ([how to start it](https://silitho.github.io/BookXP/download.html)).

Otherwise: Python 3.9 or newer.

```sh
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e ".[web,test]"
```

## Use

```sh
.venv/bin/bkx path/to/book.bin        # or .pgn / .epd
.venv/bin/bkx book.bin --web          # in the browser at http://127.0.0.1:8000
```

`--lang en|de` (default English; the settings dialog `s` saves the language), `--theme blue|wood|green|gray`, `--names en|de` (opening names only), `--ply N` (PGN depth, default 40), `--port N` (default 8000; a port in use is reported). BookXP speaks English and German. See [help.md](help.md) (German: [help_de.md](help_de.md)) for the keys.

The core (`bkx.core`) can be imported without the user interface.

The version number is shown in the header next to the name, and by `bkx --version`.

In the terminal interface the board grows with the window: large windows get drawn pixel pieces with shading and outline (largest from about 160 × 50 characters). iTerm2, Ghostty and kitty show the figures as pictures.

## Graphical view

`bkx book.bin --gui` serves a page at http://127.0.0.1:8000 with drawn pieces, board coordinates and an expandable tree of the book moves; “Flip” (key `f` in the terminal interface) shows it from Black's side. Below the board you go to the start, back or forward, type a move and see the engine’s best book move and the known variations. Buttons pick the language (`EN`, `DE`) and the board colour; “Help” (or `?`, also in the terminal) explains the controls. The page says when it cannot reach BookXP. `--window` shows it in its own window (`pip install -e ".[window]"`). There, too, an engine rates the moves (“Engine”, with `--engine path/to/sice`) and you can practise lines (“Practise”).

## CTG, ABK, OBK

With [jja](https://github.com/silitho/jja/releases) installed, BookXP opens these books too; `--export new.bin` converts them for good. For CTG, shares and weights are those jja computes, not game counts; moves of weight 0 are listed with 0 %. jja 0.10.0 misreads CTG books, so use the [newer build](https://github.com/silitho/jja/releases).

## Analyse and write

```sh
bkx a.bin --compare b.bin            # differences
bkx a.bin --gaps games.pgn           # frequent moves the book lacks
bkx a.bin --gui --compare b.bin      # both books on one board, with arrows
bkx a.bin --stats
bkx a.bin --check                    # also lists transpositions; and --clean new.bin
bkx games.pgn --export book.bin --depth 24 --min-share 2
bkx a.bin --merge b.bin --export merged.bin
bkx games.pgn --versus               # openings where "new" scores strikingly
bkx old.bin --sprt new.bin --engine path/to/sice   # BenchLab match; --start runs it
bkx a.bin --tune games.pgn --export tuned.bin
bkx a.bin --eval --engine path/to/sice --movetime 1
```

`--stats` and `--gaps` walk games with their own start position from there and report their number.

Add `--print` to get the result as text instead of the interface.

## Single file

`tools/build_app.sh` builds `build/bkx` (about 25 MB, runs without an installed Python, including `--web`, `--gui` and `--window`).

## Test

```sh
.venv/bin/pytest
```

## License

GPL-3.0-or-later (it builds on python-chess, which is GPL-3). Third-party data: [THIRD_PARTY.md](THIRD_PARTY.md).
