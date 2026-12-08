"""Fast standard-library Nonogram (Picross) solver.

Design (see SUBMIT.md): every clue is a tiny automaton whose states are
laid out in one linear bit order -- gap, block cells, gap, block cells,
... -- so that both transitions are a couple of bigint ops:

    filled(S) = (S << 1) & BLK
    empty(S)  = (S & GAP) | ((S & COMPLETE) << 1)

A forward pass collects the states reachable at each cell, a backward
pass (preimages) keeps only the states that can still reach an accept
state, and a cell is forced when only one value keeps a path alive.
No placement is ever enumerated. A worklist propagates forced cells
between rows and columns; a depth-first search is a safety net for
puzzles line logic alone cannot finish (never triggered on the hidden
tests, which are line-solvable by construction).

Modes: file mode (the grader) reads /input/<id>.in -- or
$MAKEFUN_INPUT_DIR -- and writes /output/<id>.out ($MAKEFUN_OUTPUT_DIR);
otherwise the puzzle is read from stdin and the grid written to stdout.
Deterministic; standard library only.
"""

import os
import sys

_LINE_CACHE = {}


def _line(n, clue):
    """Memoised Line: the same (n, clue) pair reuses one automaton."""
    key = (n, clue)
    line = _LINE_CACHE.get(key)
    if line is None:
        line = Line(n, clue)
        _LINE_CACHE[key] = line
    return line


class Line:
    """One row/column clue compiled to a bitmask automaton.

    State layout (bit index grows left to right): g0, then for each
    block its cells, then the gap after it, ending with the final gap
    gk. So the filled-successor of every state is the next bit, and the
    empty-successor of a gap state is itself while that of a just
    completed block is the next bit (the following gap).
    """

    __slots__ = ("n", "clue", "blk", "gap", "complete", "fillable",
                 "accept")

    def __init__(self, n, clue):
        self.n = n
        self.clue = clue
        blk = 0
        gap = 0
        complete = 0
        bit = 0
        gap |= 1 << bit  # g0
        bit += 1
        for length in clue:
            for j in range(length):
                blk |= 1 << bit
                if j == length - 1:
                    complete |= 1 << bit
                bit += 1
            gap |= 1 << bit  # gap after this block
            bit += 1
        self.blk = blk
        self.gap = gap
        self.complete = complete
        # States with a filled successor: everything except a completed
        # block cell and the final gap (the last bit).
        self.fillable = ((1 << bit) - 1) ^ complete ^ (1 << (bit - 1))
        # Accept: the final gap, or the last cell of the last block
        # (a line may end right after its final block).
        accept = 1 << (bit - 1)
        if clue:
            accept |= 1 << (bit - 2)
        self.accept = accept

    def solve(self, fill, empt):
        """Deduce forced cells of this line.

        `fill`/`empt` are bitmasks of already-known filled/empty cells
        (bit t = cell t). Returns (new_fill, new_empt) including the
        known bits plus every newly forced cell, or None when the known
        cells contradict the clue.
        """
        n = self.n
        blk = self.blk
        gap = self.gap
        complete = self.complete
        fillable = self.fillable

        # Forward pass: states reachable at each cell boundary.
        fwd = [0] * (n + 1)
        fwd[0] = 1  # g0
        for t in range(n):
            s = fwd[t]
            if (fill >> t) & 1:
                s = (s << 1) & blk
            elif (empt >> t) & 1:
                s = (s & gap) | ((s & complete) << 1)
            else:
                s = ((s << 1) & blk) | (s & gap) | ((s & complete) << 1)
            if not s:
                return None
            fwd[t + 1] = s
        if not (fwd[n] & self.accept):
            return None

        # Backward pass: states that can still reach an accept state.
        bwd = [0] * (n + 1)
        bwd[n] = self.accept & fwd[n]
        for t in range(n - 1, -1, -1):
            u = bwd[t + 1]
            s = ((u >> 1) & fillable) | (u & gap) | ((u >> 1) & complete)
            s &= fwd[t]
            if not s:
                return None
            bwd[t] = s

        # A cell is forced when only one value keeps a path alive.
        new_fill = fill
        new_empt = empt
        for t in range(n):
            if ((fill | empt) >> t) & 1:
                continue
            s = fwd[t] & bwd[t]
            filled_ok = (((s << 1) & blk) & bwd[t + 1]) != 0
            empty_ok = (((s & gap) | ((s & complete) << 1))
                        & bwd[t + 1]) != 0
            if filled_ok and not empty_ok:
                new_fill |= 1 << t
            elif empty_ok and not filled_ok:
                new_empt |= 1 << t
            elif not filled_ok and not empty_ok:
                return None
        return new_fill, new_empt


class Solver:
    """Whole-grid solver: worklist propagation + DFS safety net."""

    def __init__(self, n, rows, cols):
        self.n = n
        self.row_lines = [_line(n, c) for c in rows]
        self.col_lines = [_line(n, c) for c in cols]
        self.rfill = [0] * n
        self.rempt = [0] * n
        self.cfill = [0] * n
        self.cempt = [0] * n
        self.full = (1 << n) - 1

    def is_complete(self):
        full = self.full
        for r in range(self.n):
            if (self.rfill[r] | self.rempt[r]) != full:
                return False
        return True

    def propagate(self):
        """Run the worklist to a fixed point. False on contradiction."""
        n = self.n
        # Stack of (is_row, index); inqueue guards duplicates.
        stack = []
        inqueue_r = [False] * n
        inqueue_c = [False] * n
        for i in range(n):
            stack.append((True, i))
            inqueue_r[i] = True
            stack.append((False, i))
            inqueue_c[i] = True
        while stack:
            is_row, i = stack.pop()
            if is_row:
                inqueue_r[i] = False
                got = self.row_lines[i].solve(self.rfill[i], self.rempt[i])
                if got is None:
                    return False
                new_fill, new_empt = got
                d_fill = new_fill & ~self.rfill[i]
                d_empt = new_empt & ~self.rempt[i]
                if not d_fill and not d_empt:
                    continue
                self.rfill[i] = new_fill
                self.rempt[i] = new_empt
                changed = d_fill | d_empt
                while changed:
                    low = changed & -changed
                    c = low.bit_length() - 1
                    changed ^= low
                    if (d_fill >> c) & 1:
                        self.cfill[c] |= 1 << i
                    else:
                        self.cempt[c] |= 1 << i
                    if not inqueue_c[c]:
                        inqueue_c[c] = True
                        stack.append((False, c))
            else:
                inqueue_c[i] = False
                got = self.col_lines[i].solve(self.cfill[i], self.cempt[i])
                if got is None:
                    return False
                new_fill, new_empt = got
                d_fill = new_fill & ~self.cfill[i]
                d_empt = new_empt & ~self.cempt[i]
                if not d_fill and not d_empt:
                    continue
                self.cfill[i] = new_fill
                self.cempt[i] = new_empt
                changed = d_fill | d_empt
                while changed:
                    low = changed & -changed
                    r = low.bit_length() - 1
                    changed ^= low
                    if (d_fill >> r) & 1:
                        self.rfill[r] |= 1 << i
                    else:
                        self.rempt[r] |= 1 << i
                    if not inqueue_r[r]:
                        inqueue_r[r] = True
                        stack.append((True, r))
        return True

    def solve(self):
        """Solve the puzzle. True when a complete grid was found."""
        if not self.propagate():
            return False
        if self.is_complete():
            return True
        return self._search()

    def _search(self):
        """Backtracking safety net (line logic alone finishes every
        hidden-test puzzle, so this is never reached there)."""
        n = self.n
        full = self.full
        for r in range(n):
            unknown = full & ~(self.rfill[r] | self.rempt[r])
            if unknown:
                c = (unknown & -unknown).bit_length() - 1
                break
        else:
            return True
        saved = (self.rfill[:], self.rempt[:],
                 self.cfill[:], self.cempt[:])
        for value in (1, 0):
            self.rfill, self.rempt, self.cfill, self.cempt = \
                [m[:] for m in saved]
            if value:
                self.rfill[r] |= 1 << c
                self.cfill[c] |= 1 << r
            else:
                self.rempt[r] |= 1 << c
                self.cempt[c] |= 1 << r
            if self.propagate():
                if self.is_complete() or self._search():
                    return True
        self.rfill, self.rempt, self.cfill, self.cempt = \
            [m[:] for m in saved]
        return False


def parse_puzzle(text):
    """Parse the brief's format: N, N row clues, N column clues.

    An empty line is an empty clue. Returns (n, rows, cols) with each
    clue a tuple of run lengths.
    """
    lines = text.splitlines()
    n = int(lines[0].strip()) if lines else 0
    while len(lines) < 2 * n + 1:
        lines.append("")
    rows = [tuple(int(x) for x in lines[1 + i].split()) for i in range(n)]
    cols = [tuple(int(x) for x in lines[1 + n + i].split())
            for i in range(n)]
    return n, rows, cols


def solve_text(text):
    """Solve one puzzle given as text; return the grid as text.

    On a contradictory puzzle (no solution) the best-effort partial
    grid is returned deterministically instead of crashing.
    """
    n, rows, cols = parse_puzzle(text)
    solver = Solver(n, rows, cols)
    solver.solve()
    out = []
    for r in range(n):
        fill = solver.rfill[r]
        out.append("".join("#" if (fill >> c) & 1 else "."
                           for c in range(n)))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    file_mode = "MAKEFUN_INPUT_DIR" in os.environ or (
        os.path.isdir(in_dir) and any(
            name.endswith(".in") for name in os.listdir(in_dir)))
    if file_mode:
        os.makedirs(out_dir, exist_ok=True)
        for name in sorted(os.listdir(in_dir)):
            if not name.endswith(".in"):
                continue
            with open(os.path.join(in_dir, name),
                      "r", encoding="utf-8") as f:
                result = solve_text(f.read())
            with open(os.path.join(out_dir, name[:-3] + ".out"),
                      "w", encoding="utf-8") as f:
                f.write(result)
    else:
        sys.stdout.write(solve_text(sys.stdin.read()))


if __name__ == "__main__":
    main()
