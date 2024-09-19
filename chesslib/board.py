import random

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
EMPTY = "."
PIECES = "PNBRQKpnbrqk"

RIGHTS = {"K": 1, "Q": 2, "k": 4, "q": 8}

# moving from or to these squares kills rights
RIGHTS_MASK = [15] * 64
RIGHTS_MASK[60] = 15 & ~3
RIGHTS_MASK[63] = 15 & ~1
RIGHTS_MASK[56] = 15 & ~2
RIGHTS_MASK[4] = 15 & ~12
RIGHTS_MASK[7] = 15 & ~4
RIGHTS_MASK[0] = 15 & ~8

ROOK_HOPS = {62: (63, 61), 58: (56, 59), 6: (7, 5), 2: (0, 3)}

# fixed seed so hashes stay same
_rng = random.Random(2024)
PIECE_KEYS = {p: [_rng.getrandbits(64) for _ in range(64)] for p in PIECES}
CASTLE_KEYS = [_rng.getrandbits(64) for _ in range(16)]
EP_KEYS = [_rng.getrandbits(64) for _ in range(8)]
TURN_KEY = _rng.getrandbits(64)


def color_of(piece):
    if piece == EMPTY:
        return None
    return "w" if piece.isupper() else "b"


def other(color):
    return "b" if color == "w" else "w"


def sq_name(sq):
    return "abcdefgh"[sq % 8] + str(8 - sq // 8)


def parse_sq(text):
    if len(text) != 2 or text[0] not in "abcdefgh" or text[1] not in "12345678":
        raise ValueError(f"bad square {text}")
    return (8 - int(text[1])) * 8 + "abcdefgh".index(text[0])


class Board:
    def __init__(self, fen=START_FEN):
        self.set_fen(fen)

    def set_fen(self, fen):
        parts = fen.split()
        if len(parts) < 4:
            raise ValueError("fen needs at least 4 parts")
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError("fen needs 8 rows")

        squares = []
        for row in rows:
            line = []
            for ch in row:
                if ch.isdigit():
                    line.extend(EMPTY * int(ch))
                elif ch in PIECES:
                    line.append(ch)
                else:
                    raise ValueError(f"bad piece {ch}")
            if len(line) != 8:
                raise ValueError(f"bad row {row}")
            squares.extend(line)
        if squares.count("K") != 1 or squares.count("k") != 1:
            raise ValueError("each side needs one king")
        if parts[1] not in ("w", "b"):
            raise ValueError("turn must be w or b")

        self.squares = squares
        self.turn = parts[1]
        self.kings = {"w": squares.index("K"), "b": squares.index("k")}
        self.castling = sum(RIGHTS[ch] for ch in parts[2] if ch in RIGHTS)
        self.ep = None if parts[3] == "-" else parse_sq(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1
        self.stack = []
        self.key = self._full_key()

    def fen(self):
        rows = []
        for r in range(8):
            row, gap = "", 0
            for piece in self.squares[r * 8 : r * 8 + 8]:
                if piece == EMPTY:
                    gap += 1
                    continue
                if gap:
                    row += str(gap)
                    gap = 0
                row += piece
            rows.append(row + (str(gap) if gap else ""))
        rights = "".join(ch for ch, bit in RIGHTS.items() if self.castling & bit) or "-"
        ep = "-" if self.ep is None else sq_name(self.ep)
        return f"{'/'.join(rows)} {self.turn} {rights} {ep} {self.halfmove} {self.fullmove}"

    def _full_key(self):
        key = CASTLE_KEYS[self.castling]
        for sq, piece in enumerate(self.squares):
            if piece != EMPTY:
                key ^= PIECE_KEYS[piece][sq]
        if self.ep is not None:
            key ^= EP_KEYS[self.ep % 8]
        if self.turn == "b":
            key ^= TURN_KEY
        return key

    def _ep_after(self, src, dst, color):
        # only keep it if capturable
        enemy = "p" if color == "w" else "P"
        for side in (-1, 1):
            if 0 <= dst % 8 + side < 8 and self.squares[dst + side] == enemy:
                return (src + dst) // 2
        return None

    def push(self, move):
        src, dst, promo = move
        squares = self.squares
        piece = squares[src]
        color = self.turn
        kind = piece.lower()

        cap_sq = dst
        if kind == "p" and dst == self.ep:
            cap_sq = dst + (8 if color == "w" else -8)
        captured = squares[cap_sq]
        self.stack.append(
            (move, piece, captured, cap_sq, self.castling, self.ep, self.halfmove, self.key)
        )

        key = self.key ^ CASTLE_KEYS[self.castling] ^ PIECE_KEYS[piece][src]
        if self.ep is not None:
            key ^= EP_KEYS[self.ep % 8]
        if captured != EMPTY:
            key ^= PIECE_KEYS[captured][cap_sq]
            squares[cap_sq] = EMPTY

        placed = piece
        if promo:
            placed = promo.upper() if color == "w" else promo
        squares[src] = EMPTY
        squares[dst] = placed
        key ^= PIECE_KEYS[placed][dst]

        if kind == "k":
            self.kings[color] = dst
            if abs(dst - src) == 2:
                rook_src, rook_dst = ROOK_HOPS[dst]
                rook = squares[rook_src]
                squares[rook_src] = EMPTY
                squares[rook_dst] = rook
                key ^= PIECE_KEYS[rook][rook_src] ^ PIECE_KEYS[rook][rook_dst]

        self.castling &= RIGHTS_MASK[src] & RIGHTS_MASK[dst]
        key ^= CASTLE_KEYS[self.castling]

        self.ep = None
        if kind == "p" and abs(dst - src) == 16:
            self.ep = self._ep_after(src, dst, color)
            if self.ep is not None:
                key ^= EP_KEYS[self.ep % 8]

        self.halfmove = 0 if kind == "p" or captured != EMPTY else self.halfmove + 1
        if color == "b":
            self.fullmove += 1
        self.turn = other(color)
        self.key = key ^ TURN_KEY

    def pop(self):
        move, piece, captured, cap_sq, castling, ep, halfmove, key = self.stack.pop()
        src, dst, _ = move
        squares = self.squares
        self.turn = other(self.turn)
        squares[dst] = EMPTY
        squares[src] = piece
        if captured != EMPTY:
            squares[cap_sq] = captured
        if piece in "Kk":
            self.kings[self.turn] = src
            if abs(dst - src) == 2:
                rook_src, rook_dst = ROOK_HOPS[dst]
                squares[rook_src] = squares[rook_dst]
                squares[rook_dst] = EMPTY
        if self.turn == "b":
            self.fullmove -= 1
        self.castling, self.ep, self.halfmove, self.key = castling, ep, halfmove, key
        return move

    def repetitions(self):
        # pawn moves and captures reset it
        recent = self.stack[-self.halfmove :] if self.halfmove else []
        return 1 + sum(1 for entry in recent if entry[7] == self.key)

    def bare_material(self):
        minors = []
        for sq, piece in enumerate(self.squares):
            kind = piece.lower()
            if kind in "pqr":
                return False
            if kind in "nb":
                minors.append((kind, (sq // 8 + sq % 8) % 2))
        if len(minors) <= 1:
            return True
        return all(kind == "b" for kind, _ in minors) and len({shade for _, shade in minors}) == 1

    def render(self, flip=False):
        rows = range(7, -1, -1) if flip else range(8)
        cols = range(7, -1, -1) if flip else range(8)
        header = "  " + " ".join("abcdefgh"[c] for c in cols)
        lines = [header]
        for r in rows:
            cells = " ".join(self.squares[r * 8 + c] for c in cols)
            lines.append(f"{8 - r} {cells} {8 - r}")
        lines.append(header)
        return "\n".join(lines)
