"""Uses image_counts to print counts for a 4 by 3 image, then draw the set as text."""

import mandel_rs

MAX_ITER = 100
N_COLS = 80
N_ROWS = 40
X_MIN, X_MAX = -2.0, 0.5
Y_MIN, Y_MAX = -1.2, 1.2

small = mandel_rs.image_counts(4, 3, X_MIN, X_MAX, Y_MIN, Y_MAX, MAX_ITER)
for row in small:
    print(row)


rows = mandel_rs.image_counts(N_COLS, N_ROWS, X_MIN, X_MAX, Y_MIN, Y_MAX, MAX_ITER)
for row in rows:
    line = "".join("+" if n == MAX_ITER else "." for n in row)
    print(line)
