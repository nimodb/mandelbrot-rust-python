"""Shows the Mandelbrot set in a window"""

import math
import time
from concurrent.futures import ThreadPoolExecutor

import matplotlib.pyplot as plt
from matplotlib.backend_bases import KeyEvent, MouseEvent
from matplotlib.widgets import RectangleSelector

import coloring
import mandel_rs

# image size in pixels: window on the plane always keeps this shape
N_COLS = 800
N_ROWS = 768
# whole set: (x_min, x_max, y_min, y_max), 2.5 wide and 2.4 high like the image
START_WINDOW = (-2.0, 0.5, -1.2, 1.2)
START_MAX_ITER = 100
# height / width of the window on the plane, the same as of the image
ASPECT = N_ROWS / N_COLS
# f64 has about 16 significant digits: below this width, neighboring pixels
# get the same cx, and image turns into blocks
MIN_WIDTH = 1e-12


class ZoomViewer:
    """A matplotlib window that shows one part of the plane."""

    def __init__(self):
        self.fig, self.ax = plt.subplots(figsize=(8, 7.68))
        self.picture = None
        # for "back" key
        self.history = []
        # one background thread computes the images
        self.executor = ThreadPoolExecutor(max_workers=1)
        # self.pending is the computation that runs now, as (future, window, max_iter), or None
        self.pending = None
        # every 50 ms, check if the background thread has finished an image
        self.timer = self.fig.canvas.new_timer(interval=50)
        self.timer.add_callback(self.check_result)
        self.timer.start()
        self.request(START_WINDOW, START_MAX_ITER)
        # draw a rectangle with left mouse button to zoom into it
        self.selector = RectangleSelector(
            self.ax,
            self.on_select,
            button=[1],
            minspanx=5,
            minspany=5,
            spancoords="pixels",
            useblit=True,
        )
        # "b" goes back one view, "0" shows the whole set
        self.fig.canvas.mpl_connect("key_press_event", self.on_key)

    def request(self, window, max_iter):
        """Starts computing the image for window in the background thread."""
        future = self.executor.submit(compute_rgba, window, max_iter)
        self.pending = (future, window, max_iter)
        self.ax.set_title(f"computing ... (max_iter = {max_iter})")
        self.fig.canvas.draw_idle()

    def check_result(self):
        """Called by the timer every 50 ms, in the window's thread."""
        if self.pending is None or not self.pending[0].done():
            return
        future, window, max_iter = self.pending
        self.pending = None
        rgba, elapsed = future.result()
        self.display(rgba, window, max_iter, elapsed)

    def on_key(self, event: KeyEvent):
        """Called by Matplotlib for every key press in the window."""
        if self.pending is not None or not self.history:
            return
        if event.key == "b":
            self.display(*self.history.pop())
        elif event.key == "0" and self.window != START_WINDOW:
            self.remember_view()
            # the first view is always at the bottom of the history
            self.display(*self.history[0])

    def remember_view(self):
        """Saves the current view, so that key "b" can return to it."""
        self.history.append((self.rgba, self.window, self.max_iter, self.elapsed))

    def display(self, rgba, window, max_iter, elapsed):
        """Shows image rgba for window = (x_min, x_max, y_min, y_max)."""
        x_min, x_max, y_min, y_max = window
        if self.picture is None:
            # first image: create it; extent puts plane's numbers on the axes
            self.picture = self.ax.imshow(rgba, extent=(x_min, x_max, y_min, y_max))
        else:
            # later images: replace the pixels and the numbers of the old one
            self.picture.set_data(rgba)
            self.picture.set_extent((x_min, x_max, y_min, y_max))
        self.ax.set_xlim(x_min, x_max)
        self.ax.set_ylim(y_min, y_max)
        elapsed_ms = elapsed * 1000
        self.ax.set_title(
            f"x: {x_min:.6g} .. {x_max:.6g}   y: {y_min:.6g} .. {y_max:.6g}"
            f"   max_iter = {max_iter}, {elapsed_ms:.0f} ms"
        )
        self.window = window
        self.max_iter = max_iter
        self.rgba = rgba
        self.elapsed = elapsed
        # ask matplotlib to redraw window when it has time
        self.fig.canvas.draw_idle()

    def on_select(self, press: MouseEvent, release: MouseEvent):
        """called by the RectangleSelector when mouse button is released"""
        # one computation at a time: ignore new rectangles until the image is shown
        if self.pending is not None:
            return
        if None in (press.xdata, press.ydata, release.xdata, release.ydata):
            return
        # rectangle can be drawn in any direction, so sort the corners
        x_min, x_max = sorted((press.xdata, release.xdata))
        y_min, y_max = sorted((press.ydata, release.ydata))
        # keep the center of the rectangle, and make it wider or higher (never smaller)
        # until it has the shape of the image, so pixels stay square
        center_x = (x_min + x_max) / 2
        center_y = (y_min + y_max) / 2
        width = max(x_max - x_min, (y_max - y_min) / ASPECT)
        height = width * ASPECT
        if width < MIN_WIDTH:
            print(
                f"can't zoom deeper: the window would be {width:.3g} wide, below f64 precision"
            )
            return
        window = (
            center_x - width / 2,
            center_x + width / 2,
            center_y - height / 2,
            center_y + height / 2,
        )
        # deeper zoom needs more steps: 100 more for each zoom factor of 10
        zoom = (START_WINDOW[1] - START_WINDOW[0]) / width
        max_iter = round(START_MAX_ITER * (1 + math.log10(zoom)))
        # remember current view, then show the new one
        self.remember_view()
        self.request(window, max_iter)


def compute_rgba(window, max_iter):
    """Computes the colored image for window = (x_min, x_max, y_min, y_max)."""
    start = time.perf_counter()
    x_min, x_max, y_min, y_max = window
    counts = mandel_rs.image_counts_fast(
        N_COLS, N_ROWS, x_min, x_max, y_min, y_max, max_iter
    )
    rgba = coloring.to_rgba(counts, max_iter)
    return rgba, time.perf_counter() - start


if __name__ == "__main__":
    viewer = ZoomViewer()
    plt.show()
