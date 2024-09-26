from typing import NamedTuple, Optional

from .board import EMPTY, color_of, other, parse_sq, sq_name


class Move(NamedTuple):
    src: int
    dst: int
    promo: Optional[str] = None

    def __str__(self):
        return sq_name(self.src) + sq_name(self.dst) + (self.promo or "")


def parse_move(text):
    text = text.strip().lower()
    if len(text) not in (4, 5):
        raise ValueError(f"bad move {text}")
    promo = text[4] if len(text) == 5 else None
    if promo and promo not in "qrbn":
        raise ValueError(f"bad promotion {promo}")
    return Move(parse_sq(text[:2]), parse_sq(text[2:4]), promo)


STRAIGHT = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAGONAL = ((-1, -1), (-1, 1), (1, -1), (1, 1))
KNIGHT = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))


def _jumps(offsets):
    table = []
    for sq in range(64):
        r, c = divmod(sq, 8)
        table.append(
            [(r + dr) * 8 + c + dc for dr, dc in offsets if 0 <= r + dr < 8 and 0 <= c + dc < 8]
        )
    return table


def _rays(directions):
    table = []
    for sq in range(64):
        rays = []
        for dr, dc in directions:
            r, c = divmod(sq, 8)
            ray = []
            while 0 <= r + dr < 8 and 0 <= c + dc < 8:
                r, c = r + dr, c + dc
                ray.append(r * 8 + c)
            if ray:
                rays.append(ray)
        table.append(rays)
    return table


# precomputed so search stays quick
KNIGHT_TO = _jumps(KNIGHT)
KING_TO = _jumps(STRAIGHT + DIAGONAL)
ROOK_RAYS = _rays(STRAIGHT)
BISHOP_RAYS = _rays(DIAGONAL)
QUEEN_RAYS = _rays(STRAIGHT + DIAGONAL)
RAYS = {"r": ROOK_RAYS, "b": BISHOP_RAYS, "q": QUEEN_RAYS}
PAWN_HITS = {"w": _jumps(((-1, -1), (-1, 1))), "b": _jumps(((1, -1), (1, 1)))}


def attacked(board, sq, by):
    squares = board.squares
    white = by == "w"
    pawn, knight, king = ("P", "N", "K") if white else ("p", "n", "k")
    for src in PAWN_HITS[other(by)][sq]:
        if squares[src] == pawn:
            return True
    for src in KNIGHT_TO[sq]:
        if squares[src] == knight:
            return True
    for src in KING_TO[sq]:
        if squares[src] == king:
            return True
    for rays, hitters in (
        (ROOK_RAYS, "RQ" if white else "rq"),
        (BISHOP_RAYS, "BQ" if white else "bq"),
    ):
        for ray in rays[sq]:
            for src in ray:
                piece = squares[src]
                if piece != EMPTY:
                    if piece in hitters:
                        return True
                    break
    return False


def in_check(board, color=None):
    color = color or board.turn
    return attacked(board, board.kings[color], other(color))


def _castles(board):
    squares = board.squares
    white = board.turn == "w"
    home = 60 if white else 4
    short, long = (1, 2) if white else (4, 8)
    if not board.castling & (short | long) or in_check(board):
        return
    enemy = other(board.turn)
    if board.castling & short and squares[home + 1] == squares[home + 2] == EMPTY:
        if not attacked(board, home + 1, enemy):
            yield Move(home, home + 2)
    if board.castling & long and squares[home - 1] == squares[home - 2] == squares[home - 3] == EMPTY:
        if not attacked(board, home - 1, enemy):
            yield Move(home, home - 2)


def _pawn_moves(board, sq, captures_only):
    squares = board.squares
    color = board.turn
    step = -8 if color == "w" else 8
    start_row = 6 if color == "w" else 1
    last_row = 0 if color == "w" else 7

    targets = []
    for dst in PAWN_HITS[color][sq]:
        if dst == board.ep or color_of(squares[dst]) == other(color):
            targets.append(dst)
    ahead = sq + step
    if squares[ahead] == EMPTY:
        if not captures_only or ahead // 8 == last_row:
            targets.append(ahead)
        if not captures_only and sq // 8 == start_row and squares[ahead + step] == EMPTY:
            targets.append(ahead + step)

    for dst in targets:
        if dst // 8 == last_row:
            for promo in "qrbn":
                yield Move(sq, dst, promo)
        else:
            yield Move(sq, dst)


def pseudo_moves(board, captures_only=False):
    squares = board.squares
    white = board.turn == "w"
    for sq, piece in enumerate(squares):
        if piece == EMPTY or piece.isupper() != white:
            continue
        kind = piece.lower()
        if kind == "p":
            yield from _pawn_moves(board, sq, captures_only)
        elif kind in "nk":
            for dst in (KNIGHT_TO if kind == "n" else KING_TO)[sq]:
                target = squares[dst]
                if target == EMPTY:
                    if not captures_only:
                        yield Move(sq, dst)
                elif target.isupper() != white:
                    yield Move(sq, dst)
        else:
            for ray in RAYS[kind][sq]:
                for dst in ray:
                    target = squares[dst]
                    if target == EMPTY:
                        if not captures_only:
                            yield Move(sq, dst)
                        continue
                    if target.isupper() != white:
                        yield Move(sq, dst)
                    break
    if not captures_only:
        yield from _castles(board)


def legal_moves(board, captures_only=False):
    color = board.turn
    legal = []
    for move in list(pseudo_moves(board, captures_only)):
        board.push(move)
        if not in_check(board, color):
            legal.append(move)
        board.pop()
    return legal


def is_capture(board, move):
    if board.squares[move.dst] != EMPTY:
        return True
    return move.dst == board.ep and board.squares[move.src] in "Pp"


def outcome(board):
    if not legal_moves(board):
        if in_check(board):
            return ("0-1" if board.turn == "w" else "1-0"), "checkmate"
        return "1/2-1/2", "stalemate"
    if board.halfmove >= 100:
        return "1/2-1/2", "fifty move rule"
    if board.repetitions() >= 3:
        return "1/2-1/2", "threefold repetition"
    if board.bare_material():
        return "1/2-1/2", "not enough material"
    return None


def perft(board, depth):
    if depth == 0:
        return 1
    moves = legal_moves(board)
    if depth == 1:
        return len(moves)
    total = 0
    for move in moves:
        board.push(move)
        total += perft(board, depth - 1)
        board.pop()
    return total
