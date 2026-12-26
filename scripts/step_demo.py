"""Shows the first four steps of the Mandelbrot iteration for c = 1 and c = i."""

import mandel_rs

for c in [(1.0, 0.0), (0.0, 1.0)]:
    z = (0.0, 0.0)
    print(f"c= {c}, z= {z}")
    for i in range(4):
        z = mandel_rs.step(z[0], z[1], c[0], c[1])
        print(f"  {i + 1}: {z}")
