"""Correctness checks for the Nonogram solver.

- Kit public examples (ex1-brief, p1-practice) must match the reference
  outputs byte for byte, in both file mode and stdin mode.
- Random small planted puzzles: the solver's grid must satisfy every clue;
  where brute force says the solution is unique, it must equal the planted
  grid.
- Random 26x26 line-solvable puzzles: clues satisfied, deterministic
  across two runs.
- Ambiguous puzzles: the solver returns A valid grid (clues satisfied).
- Contradictory clues: no crash, deterministic output.
- 1x1 edge cases (empty and filled).
"""
import itertools
import os
import random
import subprocess
import sys

sys.path.insert(0, ".")
from main import Solver, parse_puzzle, solve_text  # noqa: E402
from gen_test import clues_of, fmt_puzzle, grid_text  # noqa: E402

KIT = os.path.expanduser(
    "~/workspace/garapan/submission/kits/nono/"
    "u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee-kit")


def check_grid(grid_lines, row_clues, col_clues):
    n = len(grid_lines)
    for r, line in enumerate(grid_lines):
        assert len(line) == n, f"row {r} length {len(line)} != {n}"
        assert set(line) <= set("#."), f"row {r} bad chars {line!r}"
        runs = []
        c = 0
        for ch in line:
            if ch == "#":
                c += 1
            elif c:
                runs.append(c)
                c = 0
        if c:
            runs.append(c)
        assert tuple(runs) == tuple(row_clues[r]), \
            f"row {r}: got runs {runs}, clue {row_clues[r]}"
    for c in range(n):
        runs = []
        r = 0
        for line in grid_lines:
            if line[c] == "#":
                r += 1
            elif r:
                runs.append(r)
                r = 0
        if r:
            runs.append(r)
        assert tuple(runs) == tuple(col_clues[c]), \
            f"col {c}: got runs {runs}, clue {col_clues[c]}"


def brute_solutions(n, rows, cols):
    sols = []
    for bits in itertools.product([0, 1], repeat=n * n):
        grid = [bits[i * n:(i + 1) * n] for i in range(n)]
        r2, c2 = clues_of(grid)
        if list(r2) == list(rows) and list(c2) == list(cols):
            sols.append(grid)
    return sols


def run_file_mode(in_path):
    """Run main.py the way the grader does: /input/<id>.in -> /output/<id>.out"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "input")
        outp = os.path.join(td, "output")
        os.makedirs(inp)
        os.makedirs(outp)
        name = os.path.basename(in_path)
        with open(in_path, "rb") as f:
            data = f.read()
        open(os.path.join(inp, name), "wb").write(data)
        env = dict(os.environ, MAKEFUN_INPUT_DIR=inp,
                   MAKEFUN_OUTPUT_DIR=outp)
        p = subprocess.run([sys.executable, "main.py"], env=env,
                           capture_output=True, stdin=subprocess.DEVNULL)
        assert p.returncode == 0, f"rc={p.returncode} stderr={p.stderr!r}"
        out_name = name[:-3] + ".out"
        with open(os.path.join(outp, out_name)) as f:
            return f.read()


def main():
    # --- kit public examples ---
    for case in ("ex1-brief", "p1-practice"):
        inp = os.path.join(KIT, "examples/input", case + ".in")
        ref = open(os.path.join(KIT, "examples/reference", case + ".out")).read()
        got_file = run_file_mode(inp)
        assert got_file == ref, f"{case} file mode differs from reference"
        got_stdin = subprocess.run(
            [sys.executable, "main.py"], stdin=open(inp, "rb"),
            capture_output=True).stdout.decode()
        assert got_stdin == ref, f"{case} stdin mode differs from reference"
        print(f"kit {case}: matches reference (file + stdin mode)")

    # --- 1x1 edge cases ---
    assert solve_text("1\n\n\n") == ".\n", "1x1 empty"
    assert solve_text("1\n1\n1\n") == "#\n", "1x1 filled"
    print("1x1 edge cases OK")

    # --- empty clue LINES (the hidden 26x26 has 2 empty rows + 2 cols) ---
    # 5x5: row 2 and col 2 empty; the rest a plus sign.
    empty_lines = "5\n1\n1\n\n1\n1\n1\n1\n\n1\n1\n"
    got = solve_text(empty_lines).splitlines()
    assert got[2] == ".....", got  # the empty row stays empty
    assert all(row[2] == "." for row in got), got  # the empty col too
    check_grid(got, [(1,), (1,), (), (1,), (1,)], [(1,), (1,), (), (1,), (1,)])
    print("empty clue lines OK")

    # --- random small puzzles vs brute force (n<=4 only: 2^16 max) ---
    rng = random.Random(99)
    n_unique = n_multi = 0
    for trial in range(60):
        n = rng.randint(2, 4)
        fill = rng.choice([0.3, 0.5, 0.7])
        grid = [[1 if rng.random() < fill else 0 for _ in range(n)]
                for _ in range(n)]
        rows, cols = clues_of(grid)
        text = fmt_puzzle(n, rows, cols)
        got = solve_text(text).splitlines()
        check_grid(got, rows, cols)
        sols = brute_solutions(n, rows, cols)
        assert sols, "planted puzzle must have >=1 solution"
        if len(sols) == 1:
            assert got == grid_text(grid).splitlines(), \
                f"unique puzzle solved differently (trial {trial})"
            n_unique += 1
        else:
            n_multi += 1
    # n=5..6: only check the returned grid satisfies the clues (no brute
    # force: 2^25+ enumerations are far too slow for a test).
    for trial in range(20):
        n = rng.randint(5, 6)
        fill = rng.choice([0.3, 0.5, 0.7])
        grid = [[1 if rng.random() < fill else 0 for _ in range(n)]
                for _ in range(n)]
        rows, cols = clues_of(grid)
        got = solve_text(fmt_puzzle(n, rows, cols)).splitlines()
        check_grid(got, rows, cols)
    print(f"random small puzzles OK (unique {n_unique}, ambiguous {n_multi})")

    # --- generated 26x26 / 20x20 / 15x15 / 10x10 line-solvable puzzles ---
    for name in ("rand-26-a", "rand-26-b", "rand-26-c", "rand-26-d",
                 "rand-20-a", "rand-15-a", "rand-10-a"):
        p = os.path.join("tests", name + ".in")
        text = open(p).read()
        n, rows, cols = parse_puzzle(text)
        got = solve_text(text).splitlines()
        check_grid(got, rows, cols)
        assert got == open(os.path.join("tests", name + ".out")).read().splitlines(), \
            f"{name}: differs from planted grid"
        # determinism: run twice, byte-identical
        assert solve_text(text) == solve_text(text)
        print(f"{name}: OK ({n}x{n}, unique planted grid reproduced)")

    # --- ambiguous puzzles: any valid grid counts ---
    got = solve_text(open("tests/ambig-2x2.in").read()).splitlines()
    check_grid(got, [(1,), (1,)], [(1,), (1,)])
    print(f"ambig-2x2: OK, solver returned {got}")

    # 30x30 line-solvable puzzle (bigger than any hidden test): lower
    # triangle + upper triangle, every line a single run.
    n = 30
    grid = [[1 if (c < r + 1 if r < 15 else c >= r - 15) else 0
             for c in range(n)] for r in range(n)]
    rows, cols = clues_of(grid)
    text = fmt_puzzle(n, rows, cols)
    got = solve_text(text).splitlines()
    check_grid(got, rows, cols)
    assert got == grid_text(grid).splitlines(), \
        "30x30 triangle puzzle: solver returned a different valid grid"
    print("30x30 triangle puzzle: OK (unique planted grid reproduced)")

    # --- contradictory clues: no crash, deterministic ---
    bad = "2\n2\n0\n2\n0\n"  # row0 wants ##, row1 wants .., col0 wants ##, col1 wants ..
    out1 = solve_text(bad)
    out2 = solve_text(bad)
    assert out1 == out2 and out1.count("\n") == 2
    print("contradictory clues: no crash, deterministic")

    print("ALL NONOGRAM CHECKS PASSED")


if __name__ == "__main__":
    main()
