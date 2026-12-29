# Changelog

## 0.10.29 (29.12.2026)

Terminal interface: the pieces drawn with characters are new. They have clearer shapes, a shaded right side and, on the two larger boards, a dark outline. Pictures (iTerm2, Ghostty, kitty) and the graphical view are unchanged.

## 0.10.28 (29.12.2026)

Documentation only: help, README, website and specification name the buttons “Start” and “Flip” as the graphical view does; the README points to the ready-made Mac file; the file size is given as about 25 MB; the jja link of the website leads to the current builds; third-party software of the website is listed. No change to the program.

## 0.10.27 (28.12.2026)

CTG books: moves the book gives weight 0 are kept and listed with 0 %. Before, they were dropped, and many positions showed no move at all. Use a current build of jja: release 0.10.0 misreads CTG books.

## 0.10.26 (28.12.2026)

Website only: the started program on the home page stays when you visit the other pages and come back.

## 0.10.25 (28.12.2026)

Website only: changed files get a new address, so that browsers do not show a new page with an old stylesheet after an update.

## 0.10.23 (28.12.2026)

Website only: the home page can start BookXP itself in the browser (Pyodide and xterm.js), with a small sample book from lichess.org games. The features page shows that BookXP runs in the terminal and in the browser.

## 0.10.20 (28.12.2026)

The graphical view uses the space below the board: buttons for start, back, forward and flip, a field for typing moves, the engine’s best book move and the known variations of the opening.

## 0.10.19 (28.12.2026)

In the graphical view board, tree and moves stand in three frames of the same height; tree and move table scroll inside their frame.

## 0.10.18 (28.12.2026)

The key bar of the terminal interface shows only Back, Help, Search and Quit; all other keys work as before and are listed in the help (`?`).

## 0.10.17 (28.12.2026)

The key bar of the terminal interface also shows `s` Settings.

## 0.10.16 (28.12.2026)

In iTerm2, Ghostty and kitty the terminal interface shows the board as a picture with the figures of the graphical view. Apple’s Terminal keeps the figures drawn with characters.

Website: the “Features” page has a section “In the terminal or in the browser”.

## 0.10.15 (28.12.2026)

In the graphical view tree and move table share the width about equally. “Start position” (terminal: `Home`) also closes the tree down to the first moves.

## 0.10.14 (28.12.2026)

The board of the terminal interface grows with the window, up to squares of 11×5 characters with drawn pieces.

## 0.10.13 (28.12.2026)

The graphical view (`--gui`, `--window`) has the expandable tree of the book moves, between board and move table.

## 0.10.12 (28.12.2026)

Website: the “Features” page has screenshots (search, comparison, practice, engine rating, terminal), the logo is a little lighter, and the introduction of the “About” page is one paragraph.

## 0.10.11 (28.12.2026)

Website: the “About” page starts with the introduction of the earlier text, and the letters “BX” in the logo are black.

## 0.10.10 (28.12.2026)

The “About” page of the website has a new layout: three steps from book to answer, what BookXP does and does not do, SiCE and BenchLab, and what it is built on.

## 0.10.9 (28.12.2026)

The footer of the website looks like the one of BenchLab: one row with the GitHub symbol, licence and third-party software.

## 0.10.8 (28.12.2026)

The help is also in the GitHub wiki, in English and German; `website/wiki.py` builds it from `help.md` and `help_de.md`.

## 0.10.7 (28.12.2026)

BookXP has a website in English and German, built from `website/` (screenshots, features, download, documentation).

## 0.10.6 (28.12.2026)

The engine button of the graphical view shows each rating as soon as it is there and thinks 0.2 s per move by default (`--movetime` changes it). Leaving the position stops the engine.

## 0.10.5 (28.12.2026)

In the graphical view “End practice” is now in the top bar, in place of “Practise”.

## 0.10.4 (28.12.2026)

The graphical view says in plain words when it cannot reach BookXP or a request fails, instead of the browser's “Load failed”.

## 0.10.3 (28.12.2026)

The graphical view has a button for the language (`EN`, `DE`). The page changes at once and the choice is saved, as in the settings of the terminal interface.

## 0.10.2 (28.12.2026)

Help in the application: the graphical view has a button “Help” (also key `?`). In the terminal interface “? Help” comes first in the key line, also lists `?` and `Ctrl+P` and scrolls on small windows.

## 0.10.1 (28.12.2026)

In the graphical view the board colour is chosen with a button like the others, with a colour square and the name; it works with the keyboard.

## 0.10.0 (28.12.2026)

- Flip the board to see a book from Black's side: key `f` in the terminal interface, button “Flip board” in the graphical view. Coordinates, the marked last move and the arrows turn with it.
- With German chosen, the command palette (`Ctrl+P`) and the messages about wrong or missing options are German too. “Keys” in the palette opens BookXP's own key list.

## 0.8.6 (28.12.2026)

The graphical view (`--gui`, `--window`) can rate the book moves with an engine (button “Engine”) and practise lines (button “Practise”). It takes `--engine` and `--movetime`. Requests coming from other web pages are refused.

## 0.8.5 (28.12.2026)

In `docs/IDEEN.md` the section of open points lists only what is still open; the settled points moved to a new section. No change to the program.

## 0.8.4 (28.12.2026)

`docs/IDEEN.md` links every point to its Linear issue. No change to the program.

## 0.8.3 (28.12.2026)

The version number is shown next to the name: in the header of the terminal interface, in the header of the graphical view and in the title of the browser tab and window.

## 0.8.2 (28.12.2026)

BookXP now speaks English and German; English is the default.

- New: `--lang en|de` for one run; the setting `s` switches and saves the language.
- Command line, terminal interface, graphical view, result lists, piece letters and opening names follow the language. For German, use `--lang de` or choose it under `s`.
- The former setting for the opening names alone is gone; `--names` still overrides them for one run.
- `--theme` takes `blue|wood|green|gray`; the German names still work.
- BenchLab runs started with `--sprt` are now named `book-…`.

## 0.8.1 (28.12.2026)

CTG, ABK and OBK were tested with real books (jja 0.10.0). The help explains what the shares of a CTG book mean. No change to the program.

## 0.8.0 (28.12.2026)

- The graphical view shows the book moves as arrows. With `--gui --compare B` (or `--window`) it shows both books side by side: two columns, two arrow colours and a clickable list of differences.
- Check (`--check`, `p`) also lists transpositions: positions the book reaches by different move orders.

## 0.7.0 (28.12.2026)

- Statistics and gaps now also walk from the start positions of the games, for example games from SPRT matches.
- New: `--versus` (key `w`) lists the openings from which one engine version (default `new`) scored strikingly well or badly.
- New: `--sprt NEW.bin` checks both books and prepares a BenchLab SPRT match, new book against old; `--start` runs it.

## 0.6.0 (28.12.2026)

Opening names are shown in German. English stays available: setting `s`, or `--names en`. The search finds both languages.

## 0.5.8 (28.12.2026)

The project is now in a Git repository. The handover files and old archives stay local. No change to the program.

## 0.5.7 (28.12.2026)

The project folder is now `BookXP`. The ideas moved to `docs/`, the handover to `docs/uebergabe/`. No change to the program.

## 0.5.6 (28.12.2026)

The tool is now called BookXP (before: BkX), in window titles, headings, `--version` and the documentation. The command stays `bkx`, as do the file `build/bkx` and the paths for settings and cache.

## 0.5.5 (28.12.2026)

The graphical view (`--gui`, `--window`) shows the board coordinates, 1–8 on the left and a–h below. The terminal interface already had them.

## 0.5.4 (28.12.2026)

Fixed: on macOS `--gui`, `--window` and `--web` took over a port that another program was already using on all addresses. They now report it and stop.

## 0.5.3 (28.12.2026)

Statistics and gaps (`--stats`, `--gaps`, `i`, `l`) say how many games do not begin in the initial position, for example games from SPRT matches.

## 0.5.2 (28.12.2026)

`tools/build_app.sh` now puts the single file at `build/bkx` and includes `--window`. First run on macOS.

## 0.5.1 (28.12.2026)

Handover: conversation log and UI mockup in `docs/uebergabe/`. No change to the program.

## 0.5.0 (28.12.2026)

Graphical view in the browser (`--gui`) or in its own window (`--window`), CTG, ABK and OBK books through jja.

## 0.4.0 (28.12.2026)

Engine evaluation of book moves (`g`, `--eval`), practising lines (`u`), reweighting a book from games (`--tune`), single-file build (`tools/build_app.sh`), key overview (`?`).

## 0.3.0 (28.12.2026)

Checking and cleaning (`p`, `c`, `--check`, `--clean`), export of a subtree to .bin, PGN and EPD (`e`, `--export`), merging two books (`--merge`), much faster PGN reading with a cache.

## 0.2.0 (28.12.2026)

Comparing two books (`v`, `--compare`), gaps against games (`l`, `--gaps`), statistics (`i`, `--stats`), text output (`--print`).

## 0.1.0 (28.12.2026)

First version: browse Polyglot, PGN and EPD files as a tree, search by FEN, ECO code, moves or name, opening names, four board colours (blue by default), browser view via textual-serve.
