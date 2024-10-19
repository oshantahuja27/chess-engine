import time
from dataclasses import dataclass, field

from .board import EMPTY
from .evaluate import VALUES, evaluate
from .movegen import in_check, is_capture, legal_moves

INF = 10**9
MATE = 100_000
MATE_ZONE = MATE - 1000
EXACT, LOWER, UPPER = range(3)
TABLE_LIMIT = 500_000


class OutOfTime(Exception):
    pass


@dataclass
class Result:
    move: object = None
    score: int = 0
    depth: int = 0
    nodes: int = 0
    seconds: float = 0.0
    line: list = field(default_factory=list)

    def score_text(self):
        if abs(self.score) > MATE_ZONE:
            plies = MATE - abs(self.score)
            sign = "-" if self.score < 0 else ""
            return f"mate {sign}{(plies + 1) // 2}"
        return f"cp {self.score}"


class Searcher:
    def __init__(self):
        self.table = {}
        self.killers = {}
        self.history = {}
        self.nodes = 0
        self.deadline = None

    def reset(self):
        self.table.clear()

    def _tick(self):
        self.nodes += 1
        if self.deadline and self.nodes % 512 == 0 and time.perf_counter() > self.deadline:
            raise OutOfTime

    def _order(self, board, moves, first, ply):
        killers = self.killers.get(ply, ())

        def rank(move):
            if move == first:
                return 10**7
            if is_capture(board, move):
                victim = board.squares[move.dst]
                gain = VALUES[victim.lower()] if victim != EMPTY else 100
                return 10**6 + gain * 10 - VALUES[board.squares[move.src].lower()]
            if move.promo:
                return 10**6 + VALUES[move.promo]
            if move in killers:
                return 10**5
            return min(self.history.get((board.turn, move.src, move.dst), 0), 10**5 - 1)

        return sorted(moves, key=rank, reverse=True)

    def _quiet(self, board, alpha, beta, ply):
        # keep going until captures end
        self._tick()
        checked = in_check(board)
        moves = legal_moves(board, captures_only=not checked)
        if checked:
            if not moves:
                return -MATE + ply
        else:
            stand = evaluate(board)
            if stand >= beta:
                return stand
            alpha = max(alpha, stand)

        for move in self._order(board, moves, None, ply):
            board.push(move)
            try:
                score = -self._quiet(board, -beta, -alpha, ply + 1)
            finally:
                board.pop()
            if score >= beta:
                return score
            alpha = max(alpha, score)
        return alpha

    def _search(self, board, depth, alpha, beta, ply):
        if ply and (board.halfmove >= 100 or board.repetitions() >= 2 or board.bare_material()):
            moves_left = board.halfmove < 100 or not in_check(board) or legal_moves(board)
            if moves_left:
                return 0
        checked = in_check(board)
        if checked and ply < 40:
            depth += 1
        if depth <= 0:
            return self._quiet(board, alpha, beta, ply)
        self._tick()

        start_alpha = alpha
        first = None
        entry = self.table.get(board.key)
        if entry:
            old_depth, flag, score, first = entry
            if abs(score) > MATE_ZONE:
                score -= ply if score > 0 else -ply
            if ply and old_depth >= depth:
                if flag == EXACT:
                    return score
                if flag == LOWER and score >= beta:
                    return score
                if flag == UPPER and score <= alpha:
                    return score

        moves = legal_moves(board)
        if not moves:
            return -MATE + ply if checked else 0

        best, best_move = -INF, None
        for i, move in enumerate(self._order(board, moves, first, ply)):
            quiet = not move.promo and not is_capture(board, move)
            board.push(move)
            try:
                if i == 0:
                    score = -self._search(board, depth - 1, -beta, -alpha, ply + 1)
                else:
                    # late quiet moves get less depth
                    cut = 1 if i > 4 and depth >= 3 and quiet and not checked else 0
                    score = -self._search(board, depth - 1 - cut, -alpha - 1, -alpha, ply + 1)
                    if score > alpha and (cut or score < beta):
                        score = -self._search(board, depth - 1, -beta, -alpha, ply + 1)
            finally:
                board.pop()

            if score > best:
                best, best_move = score, move
            alpha = max(alpha, score)
            if alpha >= beta:
                if quiet:
                    self.killers[ply] = (move, *self.killers.get(ply, ())[:1])
                    slot = (board.turn, move.src, move.dst)
                    self.history[slot] = self.history.get(slot, 0) + depth * depth
                break

        flag = UPPER if best <= start_alpha else LOWER if best >= beta else EXACT
        stored = best
        if abs(best) > MATE_ZONE:
            stored += ply if best > 0 else -ply
        if len(self.table) >= TABLE_LIMIT:
            self.table.clear()
        self.table[board.key] = (depth, flag, stored, best_move)
        return best

    def _line(self, board, depth):
        line = []
        for _ in range(depth):
            entry = self.table.get(board.key)
            if not entry or entry[3] not in legal_moves(board):
                break
            line.append(entry[3])
            board.push(entry[3])
        for _ in line:
            board.pop()
        return line

    def think(self, board, depth=4, seconds=None, on_depth=None):
        begin = time.perf_counter()
        self.nodes = 0
        self.killers.clear()
        self.history.clear()
        self.deadline = begin + seconds if seconds else None

        moves = legal_moves(board)
        if not moves:
            return Result()
        result = Result(move=moves[0], line=[moves[0]])

        for level in range(1, depth + 1):
            try:
                score = self._search(board, level, -INF, INF, 0)
            except OutOfTime:
                break
            line = self._line(board, level)
            result = Result(line[0], score, level, line=line)
            result.nodes = self.nodes
            result.seconds = time.perf_counter() - begin
            if on_depth:
                on_depth(result)
            if abs(score) > MATE_ZONE and MATE - abs(score) <= level:
                break

        result.nodes = self.nodes
        result.seconds = time.perf_counter() - begin
        return result
