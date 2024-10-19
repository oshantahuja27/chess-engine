import re

from .board import START_FEN, Board, sq_name
from .movegen import in_check, is_capture, legal_moves, outcome, parse_move


def to_san(board, move):
    piece = board.squares[move.src]
    kind = piece.upper()
    if kind == "K" and abs(move.dst - move.src) == 2:
        text = "O-O" if move.dst > move.src else "O-O-O"
    else:
        takes = is_capture(board, move)
        if kind == "P":
            text = sq_name(move.src)[0] if takes else ""
        else:
            text = kind + _hint(board, move, piece)
        text += ("x" if takes else "") + sq_name(move.dst)
        if move.promo:
            text += "=" + move.promo.upper()

    board.push(move)
    if in_check(board):
        text += "+" if legal_moves(board) else "#"
    board.pop()
    return text


def _hint(board, move, piece):
    # two pieces can reach same square
    twins = [
        m
        for m in legal_moves(board)
        if m.dst == move.dst and m.src != move.src and board.squares[m.src] == piece
    ]
    if not twins:
        return ""
    name = sq_name(move.src)
    if all(m.src % 8 != move.src % 8 for m in twins):
        return name[0]
    if all(m.src // 8 != move.src // 8 for m in twins):
        return name[1]
    return name


def _clean(text):
    return re.sub(r"[+#!?]+$", "", text.strip()).replace("0", "O").replace("=", "")


def read_move(board, text):
    moves = legal_moves(board)
    try:
        move = parse_move(text)
        if move in moves:
            return move
    except ValueError:
        pass
    want = _clean(text)
    # typed ranks never include a zero
    for move in moves:
        if _clean(to_san(board, move)) == want:
            return move
    raise ValueError(f"illegal move {text}")


def san_history(board):
    replay = list(board.stack)
    for _ in replay:
        board.pop()
    sans = []
    for entry in replay:
        sans.append(to_san(board, entry[0]))
        board.push(entry[0])
    return sans


def to_pgn(board, white="white", black="black", result=None):
    moves = [entry[0] for entry in board.stack]
    for _ in moves:
        board.pop()
    start, turn, number = board.fen(), board.turn, board.fullmove
    for move in moves:
        board.push(move)

    if result is None:
        ended = outcome(board)
        result = ended[0] if ended else "*"
    tags = [f'[White "{white}"]', f'[Black "{black}"]', f'[Result "{result}"]']
    if start != START_FEN:
        tags += ['[SetUp "1"]', f'[FEN "{start}"]']

    words = []
    for i, san in enumerate(san_history(board)):
        if turn == "w":
            words.append(f"{number}.")
        elif i == 0:
            words.append(f"{number}...")
        words.append(san)
        if turn == "b":
            number += 1
        turn = "b" if turn == "w" else "w"
    words.append(result)
    return "\n".join(tags) + "\n\n" + " ".join(words) + "\n"


def from_pgn(text):
    fen = re.search(r'\[FEN "([^"]+)"\]', text)
    board = Board(fen.group(1)) if fen else Board()
    body = re.sub(r"^\[.*\]\s*$", "", text, flags=re.M)
    body = re.sub(r"\{[^}]*\}", " ", body)
    for word in re.sub(r"\d+\.+", " ", body).split():
        if word in ("1-0", "0-1", "1/2-1/2", "*"):
            break
        board.push(read_move(board, word))
    return board
