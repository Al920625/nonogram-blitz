"""Benchmark the Nonogram solver on the kit practice puzzle and on
generated 26x26 line-solvable puzzles (same shape as the hidden tests).

Reference points from the kit's competition.yaml:
  * make.fun's reference (line solver to a fixed point): 0.02-0.03 s on a
    fast laptop per 26x26, 0.09-0.19 s wall on the grader (Python start
    included), cap 0.8 s wall per test.
  * A solver that enumerates every arrangement of each line: 0.05-0.14 s
    on a laptop. A plain string-based one: 0.2-0.6 s (expected to fail).

This VM is slower than a fast laptop, so compare the solver's own time
against the same box's null-entry cost (python3 -c pass) and against the
reference's laptop band, not against grader numbers directly.

Usage: python3 bench.py
"""
import subprocess
import sys
import time

sys.path.insert(0, ".")
from main import solve_text  # noqa: E402

KIT = ("~/workspace/garapan/submission/kits/nono/"
       "u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee-kit")


def time_subprocess(path, reps=5):
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "main.py"],
                           stdin=open(path, "rb"), capture_output=True)
        t1 = time.perf_counter()
        assert p.returncode == 0, p.stderr.decode()[:300]
        best = min(best, t1 - t0)
    return best


def time_inproc(text, reps=9):
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        solve_text(text)
        t1 = time.perf_counter()
        best = min(best, t1 - t0)
    return best


def main():
    import os
    kit = os.path.expanduser(KIT)
    cases = [
        ("kit ex1-brief (5x5)",
         os.path.join(kit, "examples/input/ex1-brief.in")),
        ("kit p1-practice (26x26)",
         os.path.join(kit, "examples/input/p1-practice.in")),
    ]
    for name in ("rand-26-a", "rand-26-b", "rand-26-c", "rand-26-d",
                 "rand-20-a", "rand-15-a", "rand-10-a"):
        cases.append((f"generated {name}", os.path.join("tests", name + ".in")))
    print("== Nonogram benchmark (this VM: CPython 3.12, grader: 3.13, "
          "cap 0.8 s wall/test) ==")
    for name, path in cases:
        text = open(path).read()
        ti = time_inproc(text)
        ts = time_subprocess(path)
        print(f"{name:28s} solver {ti*1000:6.1f} ms   "
              f"subprocess {ts*1000:6.1f} ms (incl. interpreter start)")
    # null-entry cost on this box (interpreter start alone)
    best = 1e9
    for _ in range(5):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-c", "pass"], capture_output=True)
        best = min(best, time.perf_counter() - t0)
    print(f"{'null entry (python3 -c pass)':28s} subprocess {best*1000:6.1f} ms")
    print("Done.")


if __name__ == "__main__":
    main()
