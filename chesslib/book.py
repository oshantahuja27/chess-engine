import random

from .board import Board
from .notation import read_move

LINES = {
    "italian game": "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6",
    "ruy lopez": "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6",
    "scotch game": "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nxc6 bxc6",
    "petrov defence": "e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4 d4 d5",
    "sicilian najdorf": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6",
    "sicilian dragon": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7",
    "french defence": "e4 e6 d4 d5 Nc3 Nf6 Bg5 Be7 e5 Nfd7",
    "caro kann": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6",
    "scandinavian": "e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6 Nf3 c6",
    "queens gambit declined": "d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7 e3 O-O Nf3",
    "slav defence": "d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4 a4 Bf5",
    "london system": "d4 d5 Bf4 Nf6 e3 c5 c3 Nc6 Nd2 e6",
    "kings indian": "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5",
    "nimzo indian": "d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O Bd3 d5",
    "english opening": "c4 e5 Nc3 Nf6 Nf3 Nc6 g3 d5 cxd5 Nxd5",
}


class Book:
    def __init__(self, lines=LINES):
        self.moves = {}
        self.names = {}
        for name, line in lines.items():
            board = Board()
            for san in line.split():
                move = read_move(board, san)
                self.moves.setdefault(board.key, set()).add(move)
                board.push(move)
                self.names.setdefault(board.key, set()).add(name)

    def pick(self, board, rng=random):
        options = sorted(self.moves.get(board.key, ()), key=str)
        return rng.choice(options) if options else None

    def name(self, board):
        # only name it when certain
        found = self.names.get(board.key, set())
        return next(iter(found)) if len(found) == 1 else None
