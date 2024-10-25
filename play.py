import argparse
from pathlib import Path

from chesslib.board import START_FEN, Board
from chesslib.book import Book
from chesslib.evaluate import evaluate
from chesslib.movegen import in_check, legal_moves, outcome
from chesslib.notation import from_pgn, read_move, san_history, to_pgn, to_san
from chesslib.search import Searcher

LEVELS = {"easy": (1, None), "medium": (3, None), "hard": (12, 3.0), "max": (20, 10.0)}

HELP = """moves like e2e4 or Nf3
moves    list legal moves
hint     ask engine for a move
eval     static score of the board
undo     take back your last move
flip     turn the board around
history  show moves so far
fen      print the position
save x   save game to a pgn file
quit     leave"""


class Game:
    def __init__(self, board, humans, level, use_book=True):
        self.board = board
        self.humans = humans
        self.depth, self.seconds = LEVELS[level]
        self.book = Book() if use_book else None
        self.searcher = Searcher()
        self.flip = humans == {"b"}
        self.opening = None

    def show(self):
        print()
        print(self.board.render(self.flip))
        if in_check(self.board):
            print("check")

    def engine_turn(self):
        move = self.book.pick(self.board) if self.book else None
        note = "book"
        if not move:
            result = self.searcher.think(self.board, self.depth, self.seconds)
            move = result.move
            note = f"depth {result.depth}, {result.score_text()}, {result.nodes} nodes"
        print(f"engine plays {to_san(self.board, move)} ({note})")
        self.board.push(move)

    def undo(self):
        steps = 2 if len(self.humans) == 1 else 1
        if len(self.board.stack) < steps:
            print("nothing to undo")
            return
        for _ in range(steps):
            self.board.pop()
        self.show()

    def command(self, raw):
        word, _, rest = raw.partition(" ")
        board = self.board
        if word == "help":
            print(HELP)
        elif word == "moves":
            print(" ".join(to_san(board, move) for move in legal_moves(board)))
        elif word == "hint":
            result = self.searcher.think(board, max(self.depth, 3), self.seconds or 3)
            print(f"try {to_san(board, result.move)} ({result.score_text()})")
        elif word == "eval":
            print(f"{evaluate(board) / 100:+.2f} for side to move")
        elif word == "undo":
            self.undo()
        elif word == "flip":
            self.flip = not self.flip
            self.show()
        elif word == "history":
            print(" ".join(san_history(board)) or "no moves yet")
        elif word == "fen":
            print(board.fen())
        elif word == "save":
            path = Path(rest or "game.pgn")
            path.write_text(to_pgn(board), encoding="utf-8")
            print(f"saved to {path}")
        else:
            return False
        return True

    def human_turn(self):
        while True:
            turn = self.board.turn
            raw = input("white: " if turn == "w" else "black: ").strip()
            if raw == "quit":
                return False
            if not raw:
                continue
            if self.command(raw):
                if raw == "undo":
                    return True
                continue
            try:
                self.board.push(read_move(self.board, raw))
                return True
            except ValueError as err:
                print(f"{err}, type help for commands")

    def run(self):
        self.show()
        while True:
            ended = outcome(self.board)
            if ended:
                print(f"{ended[1]}, {ended[0]}")
                return
            if self.board.turn in self.humans:
                if not self.human_turn():
                    return
            else:
                self.engine_turn()
            name = self.book.name(self.board) if self.book else None
            if name and name != self.opening:
                self.opening = name
                print(f"opening: {name}")
            self.show()


def main():
    parser = argparse.ArgumentParser(description="play chess in the terminal")
    parser.add_argument("--side", choices=["white", "black", "both", "none"], default="white")
    parser.add_argument("--level", choices=LEVELS, default="medium")
    parser.add_argument("--fen", default=START_FEN)
    parser.add_argument("--load", help="continue from a pgn file")
    parser.add_argument("--no-book", action="store_true")
    args = parser.parse_args()

    try:
        if args.load:
            board = from_pgn(Path(args.load).read_text(encoding="utf-8"))
        else:
            board = Board(args.fen)
    except (ValueError, OSError) as err:
        parser.error(str(err))

    humans = {"white": {"w"}, "black": {"b"}, "both": {"w", "b"}, "none": set()}[args.side]
    print("type help for commands")
    try:
        Game(board, humans, args.level, not args.no_book).run()
    except (KeyboardInterrupt, EOFError):
        print("\nbye")


if __name__ == "__main__":
    main()
