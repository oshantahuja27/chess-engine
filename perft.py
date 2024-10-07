import argparse
import time

from chesslib.board import START_FEN, Board
from chesslib.movegen import legal_moves, perft


def main():
    parser = argparse.ArgumentParser(description="count positions to check move generation")
    parser.add_argument("depth", type=int, nargs="?", default=3)
    parser.add_argument("--fen", default=START_FEN)
    parser.add_argument("--split", action="store_true", help="show count per first move")
    args = parser.parse_args()

    board = Board(args.fen)
    if args.split and args.depth > 0:
        for move in sorted(legal_moves(board), key=str):
            board.push(move)
            print(move, perft(board, args.depth - 1))
            board.pop()

    begin = time.perf_counter()
    for depth in range(1, args.depth + 1):
        count = perft(board, depth)
        print(f"depth {depth}  nodes {count}  {time.perf_counter() - begin:.2f}s")


if __name__ == "__main__":
    main()
