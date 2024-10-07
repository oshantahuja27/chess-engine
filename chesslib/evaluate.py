from .board import EMPTY

VALUES = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}
PHASE = {"p": 0, "n": 1, "b": 1, "r": 2, "q": 4, "k": 0}
FULL_PHASE = 24

# tables are from whites side
TABLES = {
    "p": [
        0, 0, 0, 0, 0, 0, 0, 0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0,
    ],
    "n": [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50,
    ],
    "b": [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20,
    ],
    "r": [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, 10, 10, 10, 10, 5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        0, 0, 0, 5, 5, 0, 0, 0,
    ],
    "q": [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -5, 0, 5, 5, 5, 5, 0, -5,
        0, 0, 5, 5, 5, 5, 0, -5,
        -10, 5, 5, 5, 5, 5, 0, -10,
        -10, 0, 5, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20,
    ],
}

KING_MID = [
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20,
    -10, -20, -20, -20, -20, -20, -20, -10,
    20, 20, 0, 0, 0, 0, 20, 20,
    20, 30, 10, 0, 0, 10, 30, 20,
]

KING_END = [
    -50, -40, -30, -20, -20, -30, -40, -50,
    -30, -20, -10, 0, 0, -10, -20, -30,
    -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,
    -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -30, 0, 0, 0, 0, -30, -30,
    -50, -30, -30, -30, -30, -30, -30, -50,
]

PASSED_BONUS = [0, 10, 15, 25, 45, 75, 120, 0]


def _pawn_score(mine, theirs):
    # ranks counted from own side
    score = 0
    files = [0] * 8
    for _, file in mine:
        files[file] += 1
    for rank, file in mine:
        if files[file] > 1:
            score -= 10
        left = files[file - 1] if file else 0
        right = files[file + 1] if file < 7 else 0
        if not left and not right:
            score -= 12
        blocked = any(abs(f - file) <= 1 and 7 - r > rank for r, f in theirs)
        if not blocked:
            score += PASSED_BONUS[rank]
    return score


def evaluate(board):
    score = {"w": 0, "b": 0}
    pawns = {"w": [], "b": []}
    bishops = {"w": 0, "b": 0}
    rooks = []
    phase = 0

    for sq, piece in enumerate(board.squares):
        if piece == EMPTY:
            continue
        white = piece.isupper()
        side = "w" if white else "b"
        kind = piece.lower()
        phase += PHASE[kind]
        if kind == "k":
            continue
        score[side] += VALUES[kind] + TABLES[kind][sq if white else sq ^ 56]
        if kind == "p":
            rank = 7 - sq // 8 if white else sq // 8
            pawns[side].append((rank, sq % 8))
        elif kind == "b":
            bishops[side] += 1
        elif kind == "r":
            rooks.append((side, sq % 8))

    pawn_files = {side: {file for _, file in found} for side, found in pawns.items()}
    for side, file in rooks:
        if file not in pawn_files[side]:
            score[side] += 10 if file in pawn_files["b" if side == "w" else "w"] else 20

    phase = min(phase, FULL_PHASE)
    for side, enemy in (("w", "b"), ("b", "w")):
        king = board.kings[side] if side == "w" else board.kings[side] ^ 56
        score[side] += (KING_MID[king] * phase + KING_END[king] * (FULL_PHASE - phase)) // FULL_PHASE
        score[side] += _pawn_score(pawns[side], pawns[enemy])
        if bishops[side] >= 2:
            score[side] += 30

    total = score["w"] - score["b"]
    return total if board.turn == "w" else -total
