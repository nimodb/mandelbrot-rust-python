"""Measures the time of the Rust, NumPy and pure Python versions."""

import argparse
import os
import time

import mandel_np
import mandel_py
import mandel_rs


def best_time(func, func_args, repeats):
    """Runs func(*func_args) `repeats` times and returns the shortest time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        func(*func_args)
        times.append(time.perf_counter() - start)
    return min(times)


parser = argparse.ArgumentParser(
    description="Measure the time of the Rust, NumPy and pure Python versions.",
    formatter_class=argparse.ArgumentDefaultsHelpFormatter,
)
parser.add_argument("--n-cols", type=int, default=800, help="image width in pixels")
parser.add_argument(
    "--max-iter",
    type=int,
    default=100,
    help="steps before a point counts as inside the set",
)
parser.add_argument(
    "--repeats",
    type=int,
    default=5,
    help="runs for Rust and NumPy; the shortest time counts",
)
parser.add_argument(
    "--markdown",
    action="store_true",
    help="print the table in Markdown, as in the README",
)
args = parser.parse_args()

# the whole set, as in draw.py
X_MIN, X_MAX = -2.0, 0.5
Y_MIN, Y_MAX = -1.2, 1.2
n_rows = round(args.n_cols * (Y_MAX - Y_MIN) / (X_MAX - X_MIN))
image_args = (args.n_cols, n_rows, X_MIN, X_MAX, Y_MIN, Y_MAX, args.max_iter)

print(f"image: {args.n_cols} x {n_rows} pixels, max_iter = {args.max_iter}")
print(f"CPU threads: {os.cpu_count()}")

t_rust = best_time(mandel_rs.image_counts, image_args, args.repeats)
t_rust_array = best_time(mandel_rs.image_counts_array, image_args, args.repeats)
t_rust_parallel = best_time(mandel_rs.image_counts_parallel, image_args, args.repeats)
t_rust_fast = best_time(mandel_rs.image_counts_fast, image_args, args.repeats)
t_numpy = best_time(mandel_np.image_counts, image_args, args.repeats)
# pure Python is slow, so it runs only once
t_python = best_time(mandel_py.image_counts, image_args, 1)

rows = [
    ("pure Python", "Pure Python", t_python),
    ("NumPy", "NumPy", t_numpy),
    ("Rust, Python lists", "Rust (1 core) -> Python lists", t_rust),
    ("Rust, NumPy array", "Rust (1 core) -> NumPy array", t_rust_array),
    ("Rust, all cores", "Rust (all cores) -> NumPy array", t_rust_parallel),
    (
        "Rust, all cores, shortcut",
        "Rust (all cores) + shortcut -> NumPy array",
        t_rust_fast,
    ),
]
print()
if args.markdown:
    print(f"| Version | `max_iter = {args.max_iter}` | Speedup |")
    print("| :--- | ---: | ---: |")
    for _, name, t in rows:
        print(f"| {name} | {t * 1000:.1f} ms | {t_python / t:.1f}x |")
else:
    print(f"{'version':<27}{'time (ms)':>11}{'vs Python':>12}")
    for name, _, t in rows:
        print(f"{name:<27}{t * 1000:>11.1f}{t_python / t:>11.1f}x")
