"""Old book against new book in an SPRT match run by BenchLab (SPEC 17).

BookXP only prepares and starts the match; playing and judging is BenchLab's job.
The engine must know the UCI options OwnBook and MainBookFile (SiCE does).
"""
from __future__ import annotations

import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import chess

from . import core, tools

SERIOUS = ("nicht sortiert", "doppelt")  # the engine would not find or weigh moves as meant


def _script(folder: str | None) -> Path:
    folder = folder or core.load_setting("benchlab") or str(Path.home() / "benchlab")
    script = Path(folder).expanduser() / "sprt" / "sprt.py"
    if not script.is_file():
        raise core.BookError(f"BenchLab nicht gefunden ({script}). Mit --benchlab ORDNER angeben.")
    return script


def _openings(new: Path) -> Path:
    """The only start position: both books are used from the first move on."""
    path = new.with_name(new.stem + "-start.epd")
    text = chess.Board().epd() + "\n"
    if not path.exists():
        path.write_text(text, encoding="utf-8")
    elif path.read_text(encoding="utf-8") != text:
        raise core.BookError(f"Die Datei gibt es schon: {path}")
    return path


def command(old: Path, new: Path, engine: str, script: Path, openings: Path, python: str) -> list[str]:
    def options(side, book):
        return [f"--{side}-option", "OwnBook=true", f"--{side}-option", f"MainBookFile={book.resolve()}"]

    return [python, str(script), "start", "--new", engine, "--base", engine,
            *options("new", new), *options("base", old),
            "--openings", str(openings.resolve()), "--name", f"buch-{new.stem}",
            "--title", f"Buch {new.name} gegen {old.name}"]


def sprt(old: core.Source, new: core.Source, engine: str | None, benchlab: str | None, run: bool) -> int:
    """Checks both books, then prints the BenchLab command and, if asked, runs it."""
    for book in (old, new):
        if type(book) is not core.PolyglotSource or book.data_path != book.path:
            raise core.BookError("Ein SPRT geht nur mit zwei .bin-Büchern.")
        found = [f.kind for f in tools.check(book)]
        if any(kind in found for kind in SERIOUS):
            raise core.BookError(f"{book.path.name} ist fehlerhaft, erst säubern (--clean).")
        print(f"{book.path.name}: {book.entries} Einträge, {len(found)} Befunde")
    engine = engine or core.load_setting("engine") or shutil.which("sice")
    if not engine or not Path(engine).is_file():
        raise core.BookError("Keine Engine. Mit --engine PFAD angeben.")
    script = _script(benchlab)
    # the single file of BookXP has no Python that could run BenchLab
    python = shutil.which("python3") if getattr(sys, "frozen", False) else sys.executable
    if not python:
        raise core.BookError("Für BenchLab braucht es python3 im Suchpfad.")
    line = command(old.path, new.path, str(Path(engine).resolve()), script, _openings(new.path), python)
    print(shlex.join(line))
    if not run:
        print("Gestartet wird mit --start, aus dem Ordner, in dem BenchLab die Läufe ablegen soll.")
        return 0
    return subprocess.run(line).returncode
