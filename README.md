# mandelbrot-rust-python

<p align="center">
  <a href="https://github.com/nimodb/mandelbrot-rust-python/actions/workflows/ci.yml"><img src="https://github.com/nimodb/mandelbrot-rust-python/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/rust-1.100-orange" alt="Rust 1.100">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
</p>

<p align="center">
  <img src="docs/mandelbrot_smooth.png" width="600" alt="The Mandelbrot set with smooth colors">
  <br>
  <sub>Drawn with <code>python scripts/draw.py --smooth</code></sub>
</p>

Draws the Mandelbrot set and Julia sets. Rust computes how many steps each pixel needs to escape, and Python turns these numbers into an image. The Rust code is a Python module, built with [PyO3](https://pyo3.rs) and [maturin](https://www.maturin.rs).

## Features

- **Fast.** Rust computes the default 800 × 768 image in about 3 ms on all CPU cores. Pure Python needs about 1.5 s for the same work. With a shortcut for the largest black shapes, Rust needs about 1 ms.
- **Interactive zoom.** Draw a rectangle with the mouse, and the window shows that part of the set in full detail, down to the limit of `f64` numbers.
- **Banded or smooth colors.** Any matplotlib colormap, with or without the color bands around the set.
- **Julia sets.** Choose a number `c` and draw its Julia set with `--julia`.
- **A fair speed comparison.** The same computation in pure Python, NumPy and Rust, with a benchmark script and the results below.
- **Tested.** Every pull request runs format and lint checks and the tests on GitHub.

## Contents

- [mandelbrot-rust-python](#mandelbrot-rust-python)
  - [Features](#features)
  - [Contents](#contents)
  - [Quick start](#quick-start)
  - [Usage](#usage)
    - [Draw an image](#draw-an-image)
    - [Draw a Julia set](#draw-a-julia-set)
    - [Interactive zoom](#interactive-zoom)
  - [How it works](#how-it-works)
    - [The rule](#the-rule)
    - [From pixels to points](#from-pixels-to-points)
    - [A shortcut for the two largest black shapes](#a-shortcut-for-the-two-largest-black-shapes)
    - [Julia sets](#julia-sets)
    - [Colors](#colors)
  - [Speed results](#speed-results)
  - [Development](#development)
    - [Tests](#tests)
  - [Contributing](#contributing)
  - [License](#license)

## Quick start

Requires Python 3.10 or newer. Tested on Ubuntu 26 with Python 3.14.4. The Rust version (1.100.1) is set in `rust-toolchain.toml`, and rustup installs it by itself.

**1. Install the tools**

```bash
sudo apt install -y build-essential curl git python3 python3-venv python3-tk
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source "$HOME/.cargo/env"
```

> [!NOTE]
> `python3-tk` is only needed for the window of `scripts/zoom.py`.

**2. Build**

```bash
git clone https://github.com/nimodb/mandelbrot-rust-python.git
cd mandelbrot-rust-python
python3 -m venv .venv
source .venv/bin/activate
pip install maturin
pip install --group dev
maturin develop --release
```

> [!IMPORTANT]
> Use `--release`. Without it, Rust builds in debug mode, and the computation is many times slower.

**3. Draw your first image**

```bash
python scripts/draw.py --smooth
```

This writes `output/mandelbrot.png`.

## Usage

### Draw an image

```bash
python scripts/draw.py
```

This writes `output/mandelbrot.png`, 800 × 768 pixels. The window is the part of the plane that the image shows. The number of rows follows from the window, so that one pixel covers the same distance left-right and up-down.

| Option               | Default                 | Description                                                                     |
| :------------------- | :---------------------- | :------------------------------------------------------------------------------ |
| `--max-iter`         | `100`                   | Steps before a point counts as inside the set                                   |
| `--n-cols`           | `800`                   | Image width in pixels                                                           |
| `--x-min`, `--x-max` | `-2.0`, `0.5`           | Left and right edge of the window                                               |
| `--y-min`, `--y-max` | `-1.2`, `1.2`           | Bottom and top edge of the window                                               |
| `--output`           | `output/mandelbrot.png` | PNG file to write                                                               |
| `--cmap`             | `magma`                 | Matplotlib colormap, for example `viridis` or `twilight`                        |
| `--method`           | `fast`                  | Rust function that computes the counts: `lists`, `array`, `parallel` or `fast`  |
| `--smooth`           | off                     | Colors without bands (see [Colors](#colors)); `--method` is ignored             |
| `--julia CX CY`      | off                     | Draws the Julia set of `c = CX + CY*i`; `--method` is ignored                   |

A zoom into "seahorse valley":

```bash
python scripts/draw.py --x-min -0.8 --x-max -0.7 --y-min 0.05 --y-max 0.15 --max-iter 500 --output output/seahorse.png
```

<p align="center">
  <img src="docs/seahorse.png" width="500" alt="Seahorse valley">
</p>

> [!TIP]
> When you zoom in, raise `--max-iter`. Near the edge of the set, points need more steps before they escape. With too few steps, they are drawn black, as if they were inside the set.

### Draw a Julia set

```bash
python scripts/draw.py --julia -0.8 0.156 --max-iter 500 --smooth --x-min -1.65 --x-max 1.65 --y-min -1.1 --y-max 1.1
```

<p align="center">
  <img src="docs/julia.png" width="500" alt="Julia set of c = -0.8 + 0.156i">
</p>

With `--julia`, the default window goes from -2 to 2 in both directions, and the default file is `output/julia.png`. `c` must not be farther than 2 from 0. Other values to try: `-0.4 0.6`, `0.285 0.01` and `-0.70176 -0.3842`.

### Interactive zoom

```bash
python scripts/zoom.py
```

It takes the same color options as `draw.py`: `--cmap` for any matplotlib colormap (default `magma`) and `--smooth` for colors without bands.

```bash
python scripts/zoom.py --cmap viridis --smooth
```

| Action | What happens |
| :--- | :--- |
| Drag with the left mouse button | Zooms into the rectangle. It grows to the shape of the image, so pixels stay square. |
| <kbd>b</kbd> | Goes back to the previous view. |
| <kbd>0</kbd> | Shows the whole set. Press <kbd>b</kbd> to return to your zoom. |

- `max_iter` starts at 100 and grows by 100 for each zoom factor of 10, so the edge of the set stays sharp in deep zooms.
- The title shows the window, `max_iter` and how long the view took to compute.
- Each view is computed in a background thread, so the window keeps reacting in the meantime.

> [!NOTE]
> At a window width of about 10⁻¹² the zoom stops with a message in the terminal. Below that, `f64` numbers don't have enough digits to give each pixel its own point.

## How it works

```mermaid
flowchart TB
    A["Python script<br>draw.py or zoom.py"] -- "window, size, max_iter" --> B["Rust module<br>mandel_rs"]
    B -- "escape counts<br>(NumPy array)" --> C["coloring.py<br>log scale, colormap"]
    C -- "RGBA pixels" --> D["PNG file or<br>matplotlib window"]
```

### The rule

Each pixel belongs to one point `c` on the plane: `c = cx + cy*i`, where `cx` is the horizontal and `cy` the vertical position. Starting with `z = 0`, the program applies the rule `z = z*z + c` again and again. If `z` gets larger than 2, the point is outside the Mandelbrot set. If it stays small, the point is inside.

Rust has no built-in complex number type, so `z` and `c` are each stored as two `f64` numbers. Because `i*i = -1`, one step is:

```text
new zx = zx*zx - zy*zy + cx
new zy = 2*zx*zy + cy
```

The program counts the steps until `z` gets larger than 2. This number is the escape count. Since `|z| > 2` is the same as `zx*zx + zy*zy > 4`, no square root is needed. If `z` is still small after `max_iter` steps, the point counts as inside the set, and the escape count is `max_iter`.

### From pixels to points

Each row of the image covers the plane from `x_min` to `x_max`. One pixel is `dx = (x_max - x_min) / n_cols` wide, and pixel number `col` uses the point in its middle: `cx = x_min + (col + 0.5) * dx`. All pixels in a row have the same `cy`.

The image has `n_rows` rows and covers the plane from `y_min` (bottom) to `y_max` (top). One row is `dy = (y_max - y_min) / n_rows` high. Row number `row` (0 is the top row) uses the height of its middle: `cy = y_max - (row + 0.5) * dy`.

### A shortcut for the two largest black shapes

Points inside the set need all `max_iter` steps, so they take the most time. Most of them lie in the two largest black shapes: the main cardioid (the large body on the right) and the period-2 bulb (the circle to its left, with center -1 and radius 1/4). For each shape there is a short test:

```text
cardioid: x = cx - 1/4, q = x*x + cy*cy, inside if q * (q + x) <= cy*cy / 4
bulb:     inside if (cx + 1)*(cx + 1) + cy*cy <= 1/16
```

`image_counts_fast` runs this test first and returns `max_iter` at once for points inside a shape. For all other points it runs the loop as before.

### Julia sets

A Julia set uses the same rule `z = z*z + c`, but `c` is the same for the whole image, and `z` starts at the point of the pixel. Each `c` gives a different picture. If `c` is inside the Mandelbrot set, its Julia set is one connected shape. If `c` is outside, the Julia set falls apart into separate points.

The limit `|z| > 2` is only correct if `c` is not farther than 2 from 0. For example, with `c = -6` the point `z = 3` stays at 3 forever, because `9 - 6 = 3`. So `draw.py` doesn't accept such a `c`.

### Colors

`scripts/draw.py` colors the image with the matplotlib colormap "magma" by default; `--cmap` chooses another one. Points inside the set are black. For the other points the color comes from `log(escape count)`: most points escape after only a few steps, and the log spreads these small counts over a larger part of the colormap.

With `--smooth`, the colors come from a fractional count instead of the escape count. Once `z` is large, each step squares it, so `log |z|` doubles and `log2(log |z|)` grows by 1 per step. So `smooth = n + 1 - log2(log |z|)` changes gradually from pixel to pixel, and the colors have no bands. For this count the loop stops at `|z| > 256` instead of 2, because "each step squares z" is only accurate when `|z|` is large. Points that don't escape get exactly `max_iter`, so they stay black.

| Escape count | `--smooth` |
| :---: | :---: |
| <img src="docs/mandelbrot.png" width="400" alt="The Mandelbrot set with color bands"> | <img src="docs/mandelbrot_smooth.png" width="400" alt="The Mandelbrot set with smooth colors"> |

The difference shows far from the set, where the counts are small: the purple rings on the left are bands of equal count. Close to the edge of the set, counts are large, and neighboring counts get almost the same color even without `--smooth`.

## Speed results

Measured with `scripts/benchmark.py` on an AMD Ryzen 7 260 (8 cores, 16 threads, laptop connected to power), Ubuntu 26, Python 3.14.4, Rust 1.100.1 and PyO3 0.30. Image: 800 × 768 pixels. Rust and NumPy: shortest of 5 runs; pure Python: one run.

| Version                                    | `max_iter = 100` | Speedup | `max_iter = 1000` | Speedup |
| :----------------------------------------- | ---------------: | ------: | ----------------: | ------: |
| Pure Python                                |        1499.7 ms |    1.0x |        12873.6 ms |    1.0x |
| NumPy                                      |         566.3 ms |    2.6x |         5072.5 ms |    2.5x |
| Rust (1 core) -> Python lists              |          38.2 ms |   39.3x |          306.5 ms |   42.0x |
| Rust (1 core) -> NumPy array               |          34.7 ms |   43.2x |          298.2 ms |   43.2x |
| Rust (all cores) -> NumPy array            |           3.2 ms |  473.4x |           24.9 ms |  517.7x |
| Rust (all cores) + shortcut -> NumPy array |           1.1 ms | 1378.5x |            3.3 ms | 3959.5x |

Run `python scripts/benchmark.py` for the first column and `python scripts/benchmark.py --max-iter 1000` for the second. Add `--markdown` to print a table in the format above. The times change a little from run to run, and more on other computers or on battery.

<details>
<summary>What the numbers mean</summary>

<br>

**NumPy** is slower than it could be: in each step it creates about ten temporary arrays as large as the image, and writing them to memory and reading them back takes most of its time.

**Python lists vs. NumPy array.** The two "1 core" Rust rows do the same computation. Returning a NumPy array saves the time for building 768 Python lists: about 3.5 ms with `max_iter = 100` and about 8 ms with `max_iter = 1000`. The difference grows because Python reuses ready-made objects for the numbers -5 to 256; with `max_iter = 1000`, larger counts need new objects.

**All cores.** On all cores, Rust is 11 to 12 times faster than on one core. The 16 threads run on 8 cores, so two threads share each core, and with all cores busy each core runs at a lower clock speed.

**The shortcut.** The last row uses the [shortcut for the two largest black shapes](#a-shortcut-for-the-two-largest-black-shapes): points inside them skip the loop. It is the only row that does less work than the others, so its speedup comes from a faster method, not from a faster language. On all cores, the shortcut makes Rust 2.9 times faster with `max_iter = 100` and 7.5 times faster with `max_iter = 1000`. The gain grows with `max_iter`, because each skipped point would need `max_iter` steps. The remaining time is mostly points of the set outside the two shapes, and points near the edge of the set, which need many steps before they escape.

</details>

## Development

### Tests

```bash
pytest
```

The tests in `tests/` check the Rust functions against values computed by hand, check that all six versions of the image computation (four Rust functions, pure Python and NumPy) give the same counts, and test the smooth counts and the coloring. They also check how `draw.py` handles invalid options, and the keys and failed computations in `zoom.py`.

GitHub Actions runs on every pull request and every push to `main`, on a fresh Ubuntu machine: it checks formatting and lint (`cargo fmt`, `cargo clippy`, `ruff`), builds the module and runs the tests (see `.github/workflows/ci.yml`).

<details>
<summary>Python functions in <code>mandel_rs</code></summary>

<br>

| Function | Returns |
| :--- | :--- |
| `step(zx, zy, cx, cy)` | One step of the rule: the new `z` as a tuple `(zx, zy)` |
| `escape_count(cx, cy, max_iter)` | The escape count for the point `c = cx + cy*i` |
| `in_cardioid_or_bulb(cx, cy)` | `True` if the point is inside the main cardioid or the period-2 bulb |
| `escape_count_fast(cx, cy, max_iter)` | The same count as `escape_count`, but `max_iter` at once for points inside the two shapes |
| `smooth_count(cx, cy, max_iter)` | The fractional count for one point (see [Colors](#colors)); `max_iter` for points that don't escape |
| `row_counts(n_cols, x_min, x_max, cy, max_iter)` | The escape counts for one row, from left to right, as a list |
| `image_counts(n_cols, n_rows, x_min, x_max, y_min, y_max, max_iter)` | The escape counts for the whole image, as a list of rows (top row first) |
| `image_counts_array(...)` | The same counts as a NumPy array of shape `(n_rows, n_cols)`, type `uint32` |
| `image_counts_parallel(...)` | The same array, with the rows computed in parallel on all CPU cores |
| `image_counts_fast(...)` | The same array, with `escape_count_fast` for each pixel; used by `draw.py` and `zoom.py` |
| `image_smooth(...)` | `smooth_count` for the whole image, as a NumPy array of `float64`, on all CPU cores |
| `julia_count(zx, zy, cx, cy, max_iter)` | The escape count for the starting point `z = zx + zy*i` with a fixed `c` |
| `julia_smooth(zx, zy, cx, cy, max_iter)` | The fractional count for the same point |
| `image_julia(cx, cy, ...)` | `julia_count` for the whole image, as a NumPy array of `uint32`, on all CPU cores |
| `image_julia_smooth(cx, cy, ...)` | `julia_smooth` for the whole image, as a NumPy array of `float64`, on all CPU cores |

`(...)` stands for the same seven arguments as `image_counts`. The seven image functions release Python's GIL while they compute, so other Python threads can run at the same time.

</details>

<details>
<summary>Scripts</summary>

<br>

Tools:

| Script | What it does |
| :--- | :--- |
| `draw.py` | Saves an image as PNG (see [Draw an image](#draw-an-image)) |
| `zoom.py` | Interactive zoom in a window (see [Interactive zoom](#interactive-zoom)) |
| `coloring.py` | Turns escape counts into colors; used by `draw.py` and `zoom.py` |
| `benchmark.py` | Measures the Rust, NumPy and pure Python versions and prints a table (`--n-cols`, `--max-iter`, `--repeats`, `--markdown`) |
| `mandel_py.py` | The computation in pure Python; run it directly to compare it with the Rust module |
| `mandel_np.py` | The computation with NumPy, each step on all pixels at once; run it directly to compare it with the Rust module |

Demos, in the order they were written:

| Script | What it does |
| :--- | :--- |
| `step_demo.py` | The first four steps of the rule for `c = 1` and `c = i` |
| `escape_demo.py` | The escape count for five points, with `max_iter = 100` |
| `row_demo.py` | The counts for three short rows, and the set as text in the terminal |
| `image_demo.py` | The counts for a 4 × 3 image, and the set as text, using `image_counts` |
| `image_array_demo.py` | The array from `image_counts_array`, checked against `image_counts` |
| `image_parallel_demo.py` | The array from `image_counts_parallel`, checked against `image_counts_array` |
| `gil_demo.py` | Two calls in two threads take about as long as one, because the Rust functions release the GIL |

</details>

<details>
<summary>Project layout</summary>

<br>

```text
src/lib.rs                Rust code of the Python module mandel_rs
scripts/                  tools and demos
tests/                    pytest tests
docs/                     images for this README
Cargo.toml                Rust package settings and dependencies
Cargo.lock                exact versions of the Rust dependencies
rust-toolchain.toml       the Rust version for this project
pyproject.toml            build settings, Python dependencies, pytest and ruff settings
.github/workflows/ci.yml  CI: format and lint checks, build and tests on GitHub
.github/dependabot.yml    weekly version updates by Dependabot
CONTRIBUTING.md           how to contribute
LICENSE                   MIT license text
```

</details>

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the setup, the checks and the pull request process. Issues labelled [`good first issue`](https://github.com/nimodb/mandelbrot-rust-python/labels/good%20first%20issue) are a good place to start.

## License

MIT, see [LICENSE](LICENSE).
