"""Turns escape counts into colors. Used by draw.py and zoom.py."""

import matplotlib
import numpy as np
from matplotlib.colors import Normalize


def to_rgba(counts, max_iter, cmap_name="magma"):
    """Colors for an array of escape counts, as RGBA bytes (n_rows x n_cols x 4).

    Points inside the set (count == max_iter) are black. For other points color comes from log(count).
    The color scale starts at -1, below log(1) = 0, so count 1 is dark purple and not black.
    """
    inside = counts == max_iter
    # hide inside points; colormap gives hidden points its "bad" color
    # smooth counts can be below 1 far away from set; there log(1) = 0 is used
    colored = np.ma.masked_where(inside, np.log(np.maximum(counts, 1.0)))
    cmap = matplotlib.colormaps[cmap_name].with_extremes(bad="black")
    # vmax is not given, so it is largest value outside the set, as before
    norm = Normalize(vmin=-1.0)
    return cmap(norm(colored), bytes=True)
