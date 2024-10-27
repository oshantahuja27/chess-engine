import subprocess
import sys
import unittest
from pathlib import Path

from chesslib.board import Board
from chesslib.book import Book
from chesslib.evaluate import evaluate
from chesslib.movegen import legal_moves, outcome
from chesslib.notation import from_pgn, read_move, to_pgn, to_san
from chesslib.search import MATE, Searcher

ROOT = Path(__file__).resolve().parent.parent


class SearchTest(unittest.TestCase):
    def test_mate_in_one(self):
        board = Board("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
        result = Searcher().think(board, 3)
        self.assertEqual(str(result.move), "a1a8")
        self.assertEqual(result.score, MATE - 1)

    def test_mate_in_two(self):
        board = Board("7k/8/8/8/8/8/R7/1R4K1 w - - 0 1")
        searcher = Searcher()
        for _ in range(3):
            board.push(searcher.think(board, 5).move)
        self.assertEqual(outcome(board), ("1-0", "checkmate"))

    def test_takes_free_queen(self):
        board = Board("4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1")
        self.assertEqual(str(Searcher().think(board, 3).move), "e4d5")

    def test_time_limit_leaves_board_alone(self):
        board = Board()
        before = board.fen()
        result = Searcher().think(board, 30, 0.3)
        self.assertLess(result.seconds, 1.5)
        self.assertEqual(board.fen(), before)
        self.assertIn(result.move, legal_moves(board))

    def test_eval_is_symmetric(self):
        self.assertEqual(evaluate(Board()), 0)
        white = Board("4k3/8/8/8/3P4/8/8/R3K3 w - - 0 1")
        black = Board("r3k3/8/8/3p4/8/8/8/4K3 b - - 0 1")
        self.assertEqual(evaluate(white), evaluate(black))


class NotationTest(unittest.TestCase):
    def test_san_hints(self):
        board = Board("4k3/8/8/8/8/8/8/R4RK1 w - - 0 1")
        self.assertEqual(to_san(board, read_move(board, "a1d1")), "Rad1")

    def test_castle_and_promotion(self):
        board = Board("4k3/P7/8/8/8/8/8/4K2R w K - 0 1")
        self.assertEqual(to_san(board, read_move(board, "O-O")), "O-O")
        self.assertEqual(to_san(board, read_move(board, "a8=Q")), "a8=Q+")

    def test_pgn_round_trip(self):
        board = Board()
        for san in "e4 e5 Nf3 Nc6 Bb5 a6 Bxc6 dxc6 O-O".split():
            board.push(read_move(board, san))
        self.assertEqual(from_pgn(to_pgn(board)).fen(), board.fen())

    def test_pgn_from_custom_start(self):
        board = Board("4k3/8/8/8/8/8/8/R3K3 b Q - 3 20")
        for san in ("Kd7", "O-O-O"):
            board.push(read_move(board, san))
        self.assertEqual(from_pgn(to_pgn(board)).fen(), board.fen())


class BookTest(unittest.TestCase):
    def test_names_and_moves(self):
        board, book = Board(), Book()
        self.assertIn(book.pick(board), legal_moves(board))
        for san in ("e4", "c6"):
            board.push(read_move(board, san))
        self.assertEqual(book.name(board), "caro kann")


class UciTest(unittest.TestCase):
    def test_session(self):
        script = "uci\nisready\nposition startpos moves e2e4 e7e5\ngo depth 2\nquit\n"
        out = subprocess.run(
            [sys.executable, "uci.py"], input=script, capture_output=True, text=True, cwd=ROOT, timeout=30
        ).stdout
        self.assertIn("uciok", out)
        self.assertIn("readyok", out)
        self.assertIn("bestmove ", out)


if __name__ == "__main__":
    unittest.main()
