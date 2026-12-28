#!/usr/bin/env python3
"""A tiny UCI engine for tests: scores depend only on the move."""
import sys

import chess

SCORES = {"e2e4": 30, "d2d4": 25, "g2g4": -90, "f2f3": -40}
board = chess.Board()
for line in sys.stdin:
    words = line.split()
    if not words:
        continue
    if words[0] == "uci":
        print("id name fake\nuciok", flush=True)
    elif words[0] == "isready":
        print("readyok", flush=True)
    elif words[0] == "position":
        board = chess.Board() if words[1] == "startpos" else chess.Board(" ".join(words[2:8]))
        if "moves" in words:
            for uci in words[words.index("moves") + 1:]:
                board.push_uci(uci)
    elif words[0] == "go":
        if "searchmoves" in words:
            move = words[words.index("searchmoves") + 1]
        else:
            move = "e2e4" if chess.Move.from_uci("e2e4") in board.legal_moves else next(iter(board.legal_moves)).uci()
        print(f"info depth 1 score cp {SCORES.get(move, 0)} pv {move}\nbestmove {move}", flush=True)
    elif words[0] == "quit":
        break
