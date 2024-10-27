import random
import unittest

from chesslib.board import START_FEN, Board
from chesslib.movegen import legal_moves, outcome, parse_move, perft

KIWIPETE = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
ROOK_END = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
PROMOS = "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1"


def play(board, *moves):
    for text in moves:
        move = parse_move(text)
        assert move in legal_moves(board), text
        board.push(move)
    return board


class PerftTest(unittest.TestCase):
    def test_known_counts(self):
        cases = [
            (START_FEN, [20, 400, 8902]),
            (KIWIPETE, [48, 2039, 97862]),
            (ROOK_END, [14, 191, 2812, 43238]),
            (PROMOS, [6, 264, 9467]),
        ]
        for fen, counts in cases:
            board = Board(fen)
            for depth, want in enumerate(counts, start=1):
                with self.subTest(fen=fen, depth=depth):
                    self.assertEqual(perft(board, depth), want)


class BoardTest(unittest.TestCase):
    def test_fen_round_trip(self):
        for fen in (START_FEN, KIWIPETE, ROOK_END, PROMOS):
            self.assertEqual(Board(fen).fen(), fen)

    def test_bad_fen(self):
        for fen in ("", "8/8 w - -", START_FEN.replace("K", "Q", 1), START_FEN.replace(" w ", " x ")):
            with self.assertRaises(ValueError):
                Board(fen)

    def test_push_pop_restores_everything(self):
        rng = random.Random(7)
        for fen in (START_FEN, KIWIPETE, PROMOS):
            board = Board(fen)
            seen = []
            for _ in range(80):
                moves = legal_moves(board)
                if not moves:
                    break
                seen.append((board.fen(), board.key))
                board.push(rng.choice(moves))
                self.assertEqual(board.key, board._full_key())
            while seen:
                board.pop()
                self.assertEqual((board.fen(), board.key), seen.pop())


class OutcomeTest(unittest.TestCase):
    def test_fools_mate(self):
        board = play(Board(), "f2f3", "e7e5", "g2g4", "d8h4")
        self.assertEqual(outcome(board), ("0-1", "checkmate"))

    def test_stalemate(self):
        self.assertEqual(outcome(Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"))[1], "stalemate")

    def test_repetition(self):
        board = play(Board(), *["g1f3", "g8f6", "f3g1", "f6g8"] * 2)
        self.assertEqual(outcome(board)[1], "threefold repetition")

    def test_bare_kings(self):
        self.assertEqual(outcome(Board("8/8/4k3/8/8/3KB3/8/8 w - - 0 1"))[1], "not enough material")
        self.assertIsNone(outcome(Board("8/8/4k3/8/8/3KR3/8/8 w - - 0 1")))


if __name__ == "__main__":
    unittest.main()
