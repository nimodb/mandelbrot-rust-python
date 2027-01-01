"""Saves an image of the Mandelbrot set as a PNG file."""

import argparse
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

import coloring
import mandel_rs

# Rust functions that compute the escape counts; all give the same counts
METHODS = {
    "lists": mandel_rs.image_counts,
    "array": mandel_rs.image_counts_array,
    "parallel": mandel_rs.image_counts_parallel,
    "fast": mandel_rs.image_counts_fast,
}

parser = argparse.ArgumentParser(
    description="Draw the Mandelbrot set or a Julia set as a PNG image.",
    # show the default value of each option in --help
    formatter_class=argparse.ArgumentDefaultsHelpFormatter,
)
parser.add_argument(
    "--max-iter",
    type=int,
    default=100,
    help="steps before a point counts as inside the set",
)
parser.add_argument("--n-cols", type=int, default=800, help="image width in pixels")
parser.add_argument("--x-min", type=float, default=-2.0, help="left edge of the window")
parser.add_argument("--x-max", type=float, default=0.5, help="right edge of the window")
parser.add_argument(
    "--y-min", type=float, default=-1.2, help="bottom edge of the window"
)
parser.add_argument("--y-max", type=float, default=1.2, help="top edge of the window")
parser.add_argument(
    "--output",
    type=Path,
    default=Path("output/mandelbrot.png"),
    help="PNG file to write",
)
parser.add_argument(
    "--cmap",
    default="magma",
    help="matplotlib colormap name, for example viridis or twilight",
)
parser.add_argument(
    "--method",
    choices=list(METHODS),
    default="fast",
    help="which Rust function computes the counts",
)
parser.add_argument(
    "--smooth",
    action="store_true",
    help="smooth colors without bands; --method is ignored",
)
parser.add_argument(
    "--julia",
    type=float,
    nargs=2,
    metavar=("CX", "CY"),
    help="draw the Julia set of c = CX + CY*i; --method is ignored",
)
args = parser.parse_args()
if args.julia:
    # a Julia set is symmetric around 0, so it needs another default window;
    # parse again, so that options given by the user still win
    parser.set_defaults(
        x_min=-2.0, x_max=2.0, y_min=-2.0, y_max=2.0, output=Path("output/julia.png")
    )
    args = parser.parse_args()

if args.x_min >= args.x_max or args.y_min >= args.y_max:
    parser.error("x-min must be smaller than x-max, and y-min smaller than y-max")
if args.n_cols < 1:
    parser.error("n-cols must be at least 1")
if args.max_iter < 1:
    parser.error("max-iter must be at least 1")
if args.julia and args.julia[0] ** 2 + args.julia[1] ** 2 > 4:
    # for a larger c, z can get larger than 2 and still not escape
    parser.error("julia: c must not be farther than 2 from 0")
if args.cmap not in matplotlib.colormaps:
    parser.error(
        f"unknown colormap {args.cmap!r}: not a matplotlib colormap "
        "(examples: magma, viridis, twilight)"
    )


# same scale left-right and up-down, so the picture is not stretched;
# at least 1 row, so a very flat window still gives an image
n_rows = max(
    1, round(args.n_cols * (args.y_max - args.y_min) / (args.x_max - args.x_min))
)

if args.julia:
    compute = mandel_rs.image_julia_smooth if args.smooth else mandel_rs.image_julia
    image = compute(
        *args.julia,
        args.n_cols,
        n_rows,
        args.x_min,
        args.x_max,
        args.y_min,
        args.y_max,
        args.max_iter,
    )
elif args.smooth:
    # fractional counts (f64), for colors without bands
    image = mandel_rs.image_smooth(
        args.n_cols,
        n_rows,
        args.x_min,
        args.x_max,
        args.y_min,
        args.y_max,
        args.max_iter,
    )
else:
    compute = METHODS[args.method]
    # np.asarray: "lists" returns a list of lists, the other methods a NumPy array
    image = np.asarray(
        compute(
            args.n_cols,
            n_rows,
            args.x_min,
            args.x_max,
            args.y_min,
            args.y_max,
            args.max_iter,
        )
    )


print(image.shape, image.dtype, image.min(), image.max())

# create the folder output/ if it doesn't exist yet
args.output.parent.mkdir(parents=True, exist_ok=True)

rgba = coloring.to_rgba(image, args.max_iter, args.cmap)
plt.imsave(args.output, rgba)

print("saved", args.output)
