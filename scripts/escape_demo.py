"""Prints the escape counts for five points with a limit of 100 iterations."""

import mandel_rs

points = [
    (1.0, 0.0),  # c = 1
    (2.0, 0.0),  # c = 2
    (0.5, 0.0),  # c = 0.5
    (-1.0, 0.0),  # c = -1
    (0.0, 1.0),  # c = i
]

MAX_ITER = 100

for cx, cy in points:
    count = mandel_rs.escape_count(cx, cy, MAX_ITER)
    print(f"for point {(cx, cy)}: count = {count:_}")
