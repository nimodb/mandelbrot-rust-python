"""Prints escape counts for three short rows, then draws the set as text row by row."""

import mandel_rs

MAX_ITER = 100
N_COLS = 80
N_ROWS = 40
X_MIN, X_MAX = -2.0, 0.5
Y_MIN, Y_MAX = -1.2, 1.2

# Three short rows of 4 pixels, to check the counts
for cy in [0.8, 0.0, -0.8]:
    counts = mandel_rs.row_counts(4, X_MIN, X_MAX, cy, MAX_ITER)
    print(f"cy = {cy}: {counts}")

# The Mandelbrot set as text
# height of one row on the plane
dy = (Y_MAX - Y_MIN) / N_ROWS
for row in range(N_ROWS):
    # start at the top (Y_MAX) and go down; + 0.5 = middle of the row
    cy = Y_MAX - (row + 0.5) * dy
    counts = mandel_rs.row_counts(N_COLS, X_MIN, X_MAX, cy, MAX_ITER)
    # "+" for points inside the set, "." for points outside
    line = "".join("+" if n == MAX_ITER else "." for n in counts)
    print(line)
