#!/usr/bin/env python3
"""Make the sample book of the terminal on the home page: .venv/bin/python website/demo_book.py GAMES.pgn.zst

GAMES is a file from https://database.lichess.org (CC0); the book in src/demo/sample.bin comes from
lichess_db_standard_rated_2013-01.pgn.zst. Needs Python 3.14 (compression.zstd) and python-chess.

"""
import re, struct, sys
from compression import zstd
from pathlib import Path
import chess
import chess.polyglot

HERE = Path(__file__).resolve().parent
PLIES, RATING, ENOUGH, SHARE = 10, 1600, 40, 0.005


def lines(path):
    """The first moves of each game between two players of at least RATING."""
    elo, text = {}, []
    with zstd.open(path, 'rt', encoding='utf-8') as games:
        for line in games:
            if line.startswith('['):
                if line.startswith(('[WhiteElo ', '[BlackElo ')):
                    value = line.split('"')[1]
                    elo[line[1:6]] = int(value) if value.isdigit() else 0
                elif line.startswith('[FEN '):
                    elo['fen'] = 0
            elif line.strip():
                text.append(line)
            elif text:
                if min(elo.get('White', 0), elo.get('Black', 0)) >= RATING and 'fen' not in elo:
                    moves = re.sub(r'\{[^}]*\}|\d+\.+|[?!]+', ' ', ' '.join(text)).split()
                    yield [m for m in moves if m not in ('1-0', '0-1', '1/2-1/2', '*')][:PLIES]
                elo, text = {}, []


def main(path):
    tree, games = {}, 0
    for moves in lines(path):
        games += 1
        node = tree
        for move in moves:
            entry = node.setdefault(move, [0, {}])
            entry[0] += 1
            node = entry[1]

    # one Polyglot entry per position and move; transpositions add up
    book = {}

    def walk(node, board):
        for san, (count, below) in node.items():
            move = board.parse_san(san)
            entry = (chess.polyglot.zobrist_hash(board), encode(board, move))
            book[entry] = book.get(entry, 0) + count
            if count >= ENOUGH:
                board.push(move)
                walk(below, board)
                board.pop()

    walk(tree, chess.Board())

    # moves that are too rare in their position stay out
    total = {}
    for (key, _), count in book.items():
        total[key] = total.get(key, 0) + count
    entries = sorted((key, -count, move) for (key, move), count in book.items()
                     if count >= max(3, SHARE * total[key]))
    out = HERE / 'src' / 'demo' / 'sample.bin'
    out.write_bytes(b''.join(struct.pack('>QHHI', key, move, min(-count, 65535), 0) for key, count, move in entries))
    print(games, 'games,', len(total), 'positions,', len(entries), 'moves,', out.stat().st_size, 'bytes')


def encode(board, move):
    """A move as Polyglot writes it: castling is the king taking its own rook."""
    to = move.to_square
    if board.is_castling(move):
        to = chess.square(7 if chess.square_file(to) == 6 else 0, chess.square_rank(to))
    promotion = move.promotion - 1 if move.promotion else 0
    return to | move.from_square << 6 | promotion << 12


main(sys.argv[1])
