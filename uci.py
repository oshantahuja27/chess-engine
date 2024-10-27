import sys

from chesslib.board import START_FEN, Board
from chesslib.movegen import legal_moves, parse_move
from chesslib.search import Searcher


def say(text):
    print(text, flush=True)


def read_position(words):
    if not words:
        return Board()
    if words[0] == "startpos":
        fen = START_FEN
    else:
        end = words.index("moves") if "moves" in words else len(words)
        fen = " ".join(words[1:end])
    board = Board(fen)
    if "moves" in words:
        for text in words[words.index("moves") + 1 :]:
            move = parse_move(text)
            if move not in legal_moves(board):
                raise ValueError(f"illegal move {text}")
            board.push(move)
    return board


def read_limits(words, turn):
    opts = {}
    for name, value in zip(words, words[1:]):
        if value.lstrip("-").isdigit():
            opts[name] = int(value)
    if "depth" in opts:
        return opts["depth"], None
    if "movetime" in opts:
        return 64, max(opts["movetime"] / 1000 - 0.05, 0.05)
    clock = opts.get("wtime" if turn == "w" else "btime")
    if clock is not None:
        extra = opts.get("winc" if turn == "w" else "binc", 0)
        return 64, max((clock / 30 + extra * 0.8) / 1000, 0.05)
    return 5, None


def info(result):
    line = " ".join(str(move) for move in result.line)
    ms = int(result.seconds * 1000)
    say(f"info depth {result.depth} score {result.score_text()} nodes {result.nodes} time {ms} pv {line}")


def main():
    board = Board()
    searcher = Searcher()
    for raw in sys.stdin:
        words = raw.split()
        if not words:
            continue
        cmd, rest = words[0], words[1:]
        if cmd == "uci":
            say("id name chess-engine")
            say("uciok")
        elif cmd == "isready":
            say("readyok")
        elif cmd == "ucinewgame":
            searcher.reset()
            board = Board()
        elif cmd == "position":
            try:
                board = read_position(rest)
            except ValueError as err:
                say(f"info string {err}")
        elif cmd == "go":
            depth, seconds = read_limits(rest, board.turn)
            result = searcher.think(board, depth, seconds, info)
            say(f"bestmove {result.move or '0000'}")
        elif cmd == "quit":
            break


if __name__ == "__main__":
    main()
