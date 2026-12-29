# BookXP: Help

`bkx FILE` opens a book (`.bin`), games (`.pgn`) or positions (`.epd`).
The header shows the version next to the name. Website: <https://silitho.github.io/BookXP/> · Wiki: <https://github.com/silitho/BookXP/wiki>

| Key | Effect |
|---|---|
| `↑` `↓` | choose a move, position or node |
| `Enter`, `→` | play the move |
| `←` | one move back |
| `Home` | start position, the tree closes |
| `Tab` | switch between the panels |
| `f` | flip the board (view from Black) |
| `/` | search |
| `v` | compare with a second book |
| `l` | gaps against a PGN |
| `i` | statistics |
| `w` | versions: where `new` scores strikingly (PGN) |
| `p` | check |
| `c` | write a cleaned copy |
| `e` | export the tree from the shown position |
| `g` | the engine rates the moves of the position |
| `u` | practise from here |
| `?` | help with all keys |
| `s` | settings (board colour, language) |
| `Esc` | close a dialog |
| `q` | quit |

On a Mac without a `Home` key: `Fn` + `←`.

**Pictures:** In iTerm2, Ghostty and kitty the figures are pictures (Python 3.12 or newer, and always in `build/bkx`). Apple's Terminal cannot show pictures and draws them with characters.

**Board size:** The board grows with the window. Enlarge the window (or make the font smaller, `Cmd` + `-`) for large drawn pieces with outline and shading; from about 160 × 50 characters they are at their largest.

**Search:** FEN, ECO code (`C65`), line of moves (`e4 e5 Nf3` or `1.e4 e5 2.Sf3`) or parts of the English or German name (`ruy berlin`, `spanische berliner`). In the result list `Enter` jumps to the position. “in file” means that there are moves for the position (EPD: the position is in the file).

**Language:** English is the default. German: in the settings (`s`, saved) or with `--lang de` for one run. Piece letters and opening names follow the language; `--names de|en` changes the names only.

**EPD:** The list is above the tree. The tree only grows where the positions in between are in the file.

**Settings** are kept in `~/.config/bkx/config.json`.

**Compare:** A difference is a move only one book has, or a share that differs by at least 10 points. The move table then has the column “B %”.

**Gaps:** moves from the games (at least 5, `--min-games`) that the book lacks. “book ends”: it has no move there at all.

**Own start position:** Games that do not begin in the initial position (for example from SPRT runs) are walked from their own start position for gaps and statistics. A note gives their number.

**Versions (`--versus`, `w`):** `bkx games.pgn --versus` shows the positions from which `new` took at most 25 % or at least 75 % of the points; `Enter` jumps there. Other names: `--versus NAME`. With two games per position there is a lot of chance in it; several runs in one file say more.

**Book against book (BenchLab):** `bkx old.bin --sprt new.bin --engine path/to/sice` checks both books and shows the SPRT command; `--start` runs it. If BenchLab is not in `~/benchlab`: `--benchlab FOLDER`. It needs `fastchess` (see BenchLab).

**Check and clean:** `.bin`: sorting, duplicate entries, weight 0. EPD: duplicate, mirrored, finished, illegal, lopsided. PGN is only checked. Below the findings are the **transpositions** (positions reached by different move orders); they are no fault.

**Engine:** `--engine PATH`, else `sice` on the search path. `?` marks moves rated at least 0.50 worse than the best. With little thinking time the values jump; `--movetime 1` or more is steadier.

**Practise:** You type moves (`Nf3`, `Sf3` or `g1f3`), the book answers. An empty input shows the book moves.

**Tune (`--tune`):** changes weights only, by the results of the games. Missing positions are not added. Whether the book then plays stronger has to be shown by an SPRT match.

**Graphical:** `bkx book.bin --gui` shows the book in the browser with board coordinates, clickable moves and search (stop with Ctrl+C). Below the board you go to the start, back or forward, flip the board, type a move (`Nf3`, Enter), see the engine’s best book move and the known variations. Next to the board is the tree: `▸` opens the book moves below a move, a click on a move shows the position. “Start” also closes the tree. “No connection to BookXP” means that it was stopped: start it again and reload the page. If port 8000 is taken, choose another one with `--port`. The `EN`/`DE` button changes and saves the language. “Help” (key `?`) explains the page. The colour button changes the board colour (keyboard: `Enter`, `↑` `↓`, `Esc`). “Flip” shows the position from Black's side. “Engine” rates the moves of the shown position one after another (`--engine`; 0.2 s per move, other with `--movetime`); “Practise” hides the book moves and lets you play the line, “End practice” returns. Check is only in the terminal interface.

**Graphical compare:** `bkx a.bin --gui --compare b.bin` shows both shares, arrows in two colours (orange A, green B) and the list under “Differences”; a click jumps to the position. With large books the list takes a few seconds.

**Without Python:** `build/bkx FILE` is the single file with all functions (built with `tools/build_app.sh`). The first start takes a few seconds.

**CTG, ABK, OBK:** need jja ([builds for macOS](https://github.com/silitho/jja/releases)). If it is not on the search path, put `"jja": "/path/to/jja"` into `~/.config/bkx/config.json`. A `.ctg` comes with the files `.cto` and `.ctb` next to it. Shares and weights are those jja computes. For CTG they do not match the number of games and include moves the book marks with `?!` or gives weight 0 (share 0 %). Reading CTG needs a [jja](https://github.com/silitho/jja) newer than 0.10.0.
