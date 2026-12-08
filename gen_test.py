"""Generator for Nonogram test puzzles (planted random grids).

Usage:
    python3 gen_test.py            # write tests/*.in (and .out via reference)
    python3 gen_test.py --help
"""
import os
import random
import sys

sys.path.insert(0, ".")
from main import Solver, parse_puzzle  # noqa: E402


def clues_of(grid):
    n = len(grid)
    rows = []
    for r in range(n):
        runs = []
        c = 0
        for cell in grid[r]:
            if cell:
                c += 1
            elif c:
                runs.append(c)
                c = 0
        if c:
            runs.append(c)
        rows.append(tuple(runs))
    cols = []
    for c in range(n):
        runs = []
        r = 0
        for row in grid:
            if row[c]:
                r += 1
            elif r:
                runs.append(r)
                r = 0
        if r:
            runs.append(r)
        cols.append(tuple(runs))
    return rows, cols


def fmt_puzzle(n, rows, cols):
    lines = [str(n)]
    for cl in rows:
        lines.append(" ".join(map(str, cl)))
    for cl in cols:
        lines.append(" ".join(map(str, cl)))
    return "\n".join(lines) + "\n"


def grid_text(grid):
    return "\n".join("".join("#" if c else "." for c in row)
                     for row in grid) + "\n"


def random_grid(n, fill, rng):
    return [[1 if rng.random() < fill else 0 for _ in range(n)]
            for _ in range(n)]


def solve_counted(n, rows, cols):
    """Propagate-only; return (solved_bool, line_solve_count)."""
    from main import Line
    orig = Line.solve
    count = [0]

    def wrap(self, fill, empt):
        count[0] += 1
        return orig(self, fill, empt)

    Line.solve = wrap
    try:
        solver = Solver(n, rows, cols)
        ok = solver.propagate()
        return ok and solver.is_complete(), count[0], solver
    finally:
        Line.solve = orig


def gen_line_solvable(n, fill, rng, tries=400):
    """Draw random grids until one is line-solvable; return
    (grid, rows, cols, line_updates)."""
    for _ in range(tries):
        grid = random_grid(n, fill, rng)
        rows, cols = clues_of(grid)
        ok, updates, _ = solve_counted(n, rows, cols)
        if ok:
            return grid, rows, cols, updates
    return None


def gen_by_thinning(n, start_fill, target_fill, rng, empty_rows=0,
                    empty_cols=0):
    """Start from a line-solvable grid and switch filled cells off one by
    one, keeping line-solvability. Reaches fills (e.g. 0.46) where a fresh
    random draw is almost never line-solvable."""
    got = gen_line_solvable(n, start_fill, rng)
    assert got, "no line-solvable starting grid"
    grid, rows, cols, updates = got
    cells = [(r, c) for r in range(n) for c in range(n) if grid[r][c]]
    rng.shuffle(cells)
    for r, c in cells:
        filled_now = sum(sum(row) for row in grid)
        if filled_now <= target_fill * n * n:
            break
        grid[r][c] = 0
        rows2, cols2 = clues_of(grid)
        ok, updates2, _ = solve_counted(n, rows2, cols2)
        if ok:
            rows, cols, updates = rows2, cols2, updates2
        else:
            grid[r][c] = 1
    if empty_rows or empty_cols:
        for _ in range(200):
            g2 = [row[:] for row in grid]
            for r in rng.sample(range(n), empty_rows):
                g2[r] = [0] * n
            for c in rng.sample(range(n), empty_cols):
                for row in g2:
                    row[c] = 0
            r2, c2 = clues_of(g2)
            ok, u2, _ = solve_counted(n, r2, c2)
            if ok:
                return g2, r2, c2, u2
        return None
    return grid, rows, cols, updates


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="tests")
    ap.add_argument("--seed", type=int, default=20261208)
    args = ap.parse_args()
    os.makedirs(args.dir, exist_ok=True)
    rng = random.Random(args.seed)

    # 1) the kit's public examples are copied by hand into tests/ (see
    #    README); here we generate fresh puzzles.
    specs = [
        ("rand-26-a", 26, 0.52),
        ("rand-26-b", 26, 0.55),
        ("rand-26-d", 26, 0.59),
        ("rand-20-a", 20, 0.52),
        ("rand-15-a", 15, 0.50),
        ("rand-10-a", 10, 0.50),
    ]
    for name, n, fill in specs:
        got = gen_line_solvable(n, fill, rng)
        assert got, f"no line-solvable puzzle found for {name}"
        grid, rows, cols, updates = got
        open(os.path.join(args.dir, name + ".in"), "w").write(
            fmt_puzzle(n, rows, cols))
        open(os.path.join(args.dir, name + ".out"), "w").write(grid_text(grid))
        print(f"{name}: {n}x{n} fill={fill} line_updates={updates}")

    # 0.46 fill and the 2-empty-rows/cols variant: via thinning, since a
    # fresh random draw at 0.46 is almost never line-solvable (0/300).
    got = gen_by_thinning(26, 0.55, 0.46, rng)
    assert got, "thinning to 0.46 failed"
    grid, rows, cols, updates = got
    open(os.path.join(args.dir, "rand-26-c.in"), "w").write(
        fmt_puzzle(26, rows, cols))
    open(os.path.join(args.dir, "rand-26-c.out"), "w").write(grid_text(grid))
    print(f"rand-26-c: 26x26 fill=0.46 (thinned) line_updates={updates}")
    got = gen_by_thinning(26, 0.55, 0.46, rng, empty_rows=2, empty_cols=2)
    if got:
        grid, rows, cols, updates = got
        open(os.path.join(args.dir, "rand-26-empty.in"), "w").write(
            fmt_puzzle(26, rows, cols))
        open(os.path.join(args.dir, "rand-26-empty.out"), "w").write(
            grid_text(grid))
        print(f"rand-26-empty: 26x26 2 empty rows+cols line_updates={updates}")
    else:
        print("rand-26-empty: no solvable variant found in 200 tries")

    # 2) an ambiguous puzzle (more than one solution): 2x2, every clue (1).
    # Any valid grid counts for the brief; the solver must return one.
    open(os.path.join(args.dir, "ambig-2x2.in"), "w").write(
        "2\n1\n1\n1\n1\n")
    # 3) a bigger ambiguous one: 30x30 with a 2x2 ambiguous block pattern
    # planted (rows/cols otherwise forced). Built by hand below in verify.
    print("wrote tests to", args.dir)


if __name__ == "__main__":
    main()
