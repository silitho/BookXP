"""Command line."""
from __future__ import annotations

import argparse
import os
import shlex
import sys

from . import __version__, analysis, core, engine, match, tools, web


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bkx", description="Eröffnungsbücher im Terminal ansehen.")
    parser.add_argument("file", help="Buch oder Stellungen: .bin, .pgn, .epd (mit jja: .ctg, .abk, .obk)")
    parser.add_argument("--theme", choices=core.THEMES, help="Brettfarbe für diesen Lauf")
    parser.add_argument("--names", choices=core.NAME_LANGUAGES, help="Sprache der Eröffnungsnamen für diesen Lauf")
    parser.add_argument("--ply", type=int, default=40, help="Tiefe beim Lesen von PGN (Standard 40)")
    parser.add_argument("--compare", metavar="BUCH", help="mit einem zweiten Buch vergleichen")
    parser.add_argument("--gaps", metavar="PGN", help="Lücken gegenüber Partien suchen")
    parser.add_argument("--stats", action="store_true", help="Statistik")
    parser.add_argument("--depth", type=int, default=analysis.DEPTH, help="Tiefe der Auswertung in Halbzügen")
    parser.add_argument("--min-games", type=int, help="Mindestzahl Partien für eine Lücke (5) oder --versus (2)")
    parser.add_argument("--versus", nargs="?", const="new", metavar="NAME",
                        help="Eröffnungen, bei denen diese Engine (Standard: new) auffällig abschneidet")
    parser.add_argument("--sprt", metavar="NEU.bin", help="SPRT in BenchLab: NEU.bin gegen das geöffnete Buch")
    parser.add_argument("--benchlab", metavar="ORDNER", help="Ordner von BenchLab (sonst Einstellung, ~/benchlab)")
    parser.add_argument("--start", action="store_true", dest="run_sprt", help="den SPRT auch starten")
    parser.add_argument("--check", action="store_true", help="auf Fehler prüfen")
    parser.add_argument("--clean", metavar="NEU", help="gesäuberte Kopie schreiben")
    parser.add_argument("--export", metavar="NEU", help="Baum als .bin, .pgn oder .epd schreiben")
    parser.add_argument("--from", metavar="ZÜGE|FEN", dest="start_from", help="Export ab dieser Stellung")
    parser.add_argument("--min-share", type=float, default=0, help="Züge unter diesem Anteil (%%) nicht exportieren")
    parser.add_argument("--merge", metavar="BUCH", help="zweites .bin-Buch für --export dazurechnen")
    parser.add_argument("--engine", metavar="PFAD", help="UCI-Engine zum Bewerten")
    parser.add_argument("--movetime", type=float, default=0.5, help="Bedenkzeit je Zug in Sekunden")
    parser.add_argument("--eval", action="store_true", dest="evaluate", help="schwache Buchzüge suchen")
    parser.add_argument("--positions", type=int, default=100, help="Stellungen für --eval")
    parser.add_argument("--tune", metavar="PGN", help="Gewichte nach Partien anpassen, mit --export")
    parser.add_argument("--print", action="store_true", dest="plain", help="als Text ausgeben")
    parser.add_argument("--web", action="store_true", help="im Browser zeigen (textual-serve)")
    parser.add_argument("--gui", action="store_true", help="grafische Ansicht im Browser")
    parser.add_argument("--window", action="store_true", help="grafische Ansicht im eigenen Fenster")
    parser.add_argument("--port", type=int, default=8000, help="Port für --web und --gui")
    parser.add_argument("--version", action="version", version=f"BookXP {__version__}")
    args = parser.parse_args(argv)
    if args.plain and not (args.compare or args.gaps or args.stats or args.check or args.evaluate or args.versus):
        parser.error("--print braucht --compare, --gaps, --stats, --versus, --check oder --eval")
    if (args.run_sprt or args.benchlab) and not args.sprt:
        parser.error("--start und --benchlab brauchen --sprt")
    if (args.merge or args.tune) and not args.export:
        parser.error("--merge und --tune brauchen --export")
    core.use_names(args.names)
    try:
        if args.web:
            return serve(args, argv if argv is not None else sys.argv[1:])
        source = core.open_source(args.file, max_ply=args.ply, progress=progress)
        if args.sprt:
            other = core.open_source(args.sprt)
            return match.sprt(source, other, args.engine, args.benchlab, args.run_sprt)
        if args.clean:
            print(tools.clean(source, args.clean))
            return 0
        if args.export:
            if args.tune:
                games = core.open_source(args.tune, max_ply=args.ply, progress=progress)
                print(tools.tune(source, games, args.export))
            elif args.merge:
                print(tools.merge(source, core.open_source(args.merge), args.export))
            else:
                start = core.parse_start(args.start_from) if args.start_from else None
                print(tools.export(source, args.export, start, args.depth, args.min_share))
            return 0
        if args.gui or args.window:
            other = core.open_source(args.compare, max_ply=args.ply) if args.compare else None
            web.serve(source, args.port, args.theme, args.window, other, args.depth)
            return 0
        other = core.open_source(args.compare, max_ply=args.ply) if args.compare else None
        report = None
        if args.gaps:
            games = core.open_source(args.gaps, max_ply=max(args.ply, args.depth), progress=progress)
            report = analysis.gaps_report(source, games, args.min_games or 5, args.depth)
        elif other:
            report = analysis.compare_report(source, other, args.depth)
        elif args.versus:
            report = analysis.versus_report(source, args.versus, args.min_games or analysis.VERSUS_GAMES)
        elif args.stats:
            report = analysis.stats_report(source, args.depth)
        elif args.check:
            report = tools.check_report(source)
        elif args.evaluate:
            report = engine.eval_report(source, engine.command(args.engine), args.movetime, args.positions)
    except core.BookError as error:
        print(f"bkx: {error}", file=sys.stderr)
        return 2
    if sys.stderr.isatty():
        print("\r\033[K", end="", file=sys.stderr)
    if args.plain:
        try:
            print(report.title)
            for row in [report.columns, *report.rows]:
                print("\t".join(row))
            sys.stdout.flush()
        except BrokenPipeError:  # e.g. piped into head
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    from .app import BkxApp

    BkxApp(source, args.theme, other=other, report=report, movetime=args.movetime,
           engine_command=[args.engine] if args.engine else None).run()
    return 0


def progress(games: int) -> None:
    if sys.stderr.isatty():
        print(f"\r{games} Partien gelesen …", end="", file=sys.stderr, flush=True)


def serve(args, argv) -> int:
    core.open_source(args.file, max_ply=1)  # report bad files before starting
    web.check_port(args.port)
    try:
        from textual_serve.server import Server
    except ImportError:
        print('bkx: für --web fehlt textual-serve: pip install "bkx[web]"', file=sys.stderr)
        return 2
    rest, skip = [], False
    for arg in argv:  # pass everything on except the web options
        if skip or arg == "--web" or arg.startswith("--port="):
            skip = False
        elif arg == "--port":
            skip = True
        else:
            rest.append(arg)
    module = [] if getattr(sys, "frozen", False) else ["-m", "bkx"]
    command = [sys.executable, *module, *rest]
    Server(shlex.join(command), host="127.0.0.1", port=args.port, title="BookXP").serve()
    return 0
