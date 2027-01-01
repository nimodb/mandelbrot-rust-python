"""Test for the Rust module mandel_rs"""

import numpy as np
import pytest

import mandel_np
import mandel_py
import mandel_rs


# z=0, c=1: one step gives z=0*0+1=1
def test_step_with_c_1():
    assert mandel_rs.step(0.0, 0.0, 1.0, 0.0) == (1.0, 0.0)


def test_step_i_times_i():
    # z=i, c=0: z*z=i*i=-1
    assert mandel_rs.step(0.0, 1.0, 0.0, 0.0) == (-1.0, 0.0)


@pytest.mark.parametrize(
    "cx, cy, expected",
    [
        (1.0, 0.0, 3),  # c = 1
        (2.0, 0.0, 2),  # c = 2
        (0.5, 0.0, 5),  # c = 0.5
        (-1.0, 0.0, 100),  # c = -1
        (0.0, 1.0, 100),  # c = i
    ],
)
def test_escape_count(cx, cy, expected):
    assert mandel_rs.escape_count(cx, cy, 100) == expected


# (zx, zy, cx, cy, expected)
JULIA_CASES = [
    (1.0, 0.0, 0.0, 1.0, 2),  # c = i: 1 -> 1+i -> 3i
    (3.0, 0.0, 0.0, 1.0, 0),  # c = i: z = 3 is already larger than 2
    (0.0, 1.0, 1.0, 0.0, 4),  # c = 1: i -> 0 -> 1 -> 2 -> 5
    (2.0, 0.0, 0.0, 0.0, 1),  # c = 0: 2 -> 4
    (0.5, 0.0, 0.0, 0.0, 100),  # c = 0: z gets smaller with each step
    (0.0, 0.0, -1.0, 0.0, 100),  # c = -1: 0 -> -1 -> 0 -> ...
]


@pytest.mark.parametrize("zx, zy, cx, cy, expected", JULIA_CASES)
def test_julia_count(zx, zy, cx, cy, expected):
    assert mandel_rs.julia_count(zx, zy, cx, cy, 100) == expected


# c = i; the pixel centers are -1, 0, 1 (left to right) and 1, 0, -1 (top to bottom)
EXPECTED_JULIA_3X3 = [
    [100, 100, 1],
    [2, 100, 2],
    [1, 100, 100],
]


def test_image_julia_3x3():
    counts = mandel_rs.image_julia(0.0, 1.0, 3, 3, -1.5, 1.5, -1.5, 1.5, 100)
    assert np.array_equal(counts, EXPECTED_JULIA_3X3)
    assert counts.dtype == np.uint32


EXPECTED_4X3 = [
    [3, 3, 6, 5],
    [100, 100, 100, 100],
    [3, 3, 6, 5],
]


@pytest.mark.parametrize(
    "image_func",
    [
        mandel_rs.image_counts,
        mandel_rs.image_counts_array,
        mandel_rs.image_counts_parallel,
        mandel_rs.image_counts_fast,
    ],
    ids=["lists", "array", "parallel", "fast"],
)
def test_image_4x3(image_func):
    counts = image_func(4, 3, -2.0, 0.5, -1.2, 1.2, 100)
    assert np.array_equal(counts, EXPECTED_4X3)


EXPECTED_SMOOTH_4X3 = [
    [3.3040, 4.2478, 6.6335, 6.0901],
    [100.0, 100.0, 100.0, 100.0],
    [3.3040, 4.2478, 6.6335, 6.0901],
]


def test_image_smooth_4x3():
    smooths = mandel_rs.image_smooth(4, 3, -2.0, 0.5, -1.2, 1.2, 100)
    expected = np.array(EXPECTED_SMOOTH_4X3)

    assert smooths == pytest.approx(expected, abs=1e-4)
    # inside points must be exactly max_iter, because to_rgba finds them with ==
    assert np.all(smooths[1] == 100.0)


def test_image_smooth_shape_and_type():
    smooths = mandel_rs.image_smooth(4, 3, -2.0, 0.5, -1.2, 1.2, 100)
    assert smooths.shape == (3, 4)
    assert smooths.dtype == np.float64


@pytest.mark.parametrize(
    "image_func",
    [
        mandel_rs.image_counts_array,
        mandel_rs.image_counts_parallel,
        mandel_rs.image_counts_fast,
    ],
    ids=["array", "parallel", "fast"],
)
def test_array_shape_and_type(image_func):
    counts = image_func(4, 3, -2.0, 0.5, -1.2, 1.2, 100)
    assert counts.shape == (3, 4)
    assert counts.dtype == np.uint32


# All version are compared with image_counts_array
VERSIONS = {
    "rust_lists": mandel_rs.image_counts,
    "rust_parallel": mandel_rs.image_counts_parallel,
    "rust_fast": mandel_rs.image_counts_fast,
    "pure_python": mandel_py.image_counts,
    "numpy": mandel_np.image_counts,
}

# (n_cols, n_rows, x_min, x_max, y_min, y_max, max_iter)
# The images are small, so the pure python cases take less that a second each.
WINDOWS = {
    "whole_set": (200, 192, -2.0, 0.5, -1.2, 1.2, 100),
    "seahorse": (100, 100, -0.8, -0.7, 0.05, 0.15, 500),
}


@pytest.mark.parametrize(
    "args",
    list(WINDOWS.values()),
    ids=list(WINDOWS),
)
@pytest.mark.parametrize(
    "image_func",
    list(VERSIONS.values()),
    ids=list(VERSIONS),
)
def test_same_counts_as_rust_array(image_func, args):
    expected = mandel_rs.image_counts_array(*args)
    assert np.array_equal(image_func(*args), expected)


# (cc, cy, inside cardioid or bulb)
BULB_CASES = [
    (0.0, 0.0, True),  # c = 0: center of cardioid
    (-1.0, 0.0, True),  # c = -1: center of bulb
    (-0.75, 0.0, True),  # c = -0.75: where cardioid and bulb touch
    (0.25, 0.0, True),  # c = 0.25: point of cardioid on right side
    (0.3, 0.0, False),  # c = 0.3: just right of it, outside set
    (1.0, 0.0, False),  # c = 1: outside set
    (0.0, 1.0, False),  # c = i: in set, but in neither shape
    (-1.75, 0.0, False),  # c = -1.75: small left copy: in set, neither shape
]


@pytest.mark.parametrize("cx, cy, expected", BULB_CASES)
def test_in_cardioid_or_bulb(cx, cy, expected):
    assert mandel_rs.in_cardioid_or_bulb(cx, cy) == expected


@pytest.mark.parametrize("cx, cy, expected", BULB_CASES)
def test_escape_count_fast(cx, cy, expected):
    assert mandel_rs.escape_count_fast(cx, cy, 100) == mandel_rs.escape_count(
        cx, cy, 100
    )


SMOOTH_CASES = [
    (1.0, 0.0, 3.2956),  # c = 1, escape_count 3
    (2.0, 0.0, 2.1367),  # c = 2, escape_count 2
    (0.5, 0.0, 5.7684),  # c = 0.5, escape_count 5
    (-0.4375, 0.8, 6.6335),  # c = -0.4375 + 0.8i, escape_count 6
    (-1.0, 0.0, 100.0),  # c = -1: inside the set
    (0.0, 1.0, 100.0),  # c = i: inside the set
]


@pytest.mark.parametrize("cx, cy, expected", SMOOTH_CASES)
def test_smooth_count(cx, cy, expected):
    assert mandel_rs.smooth_count(cx, cy, 100) == pytest.approx(expected, abs=1e-4)


# (zx, zy, cx, cy, expected)
JULIA_SMOOTH_CASES = [
    (2.0, 0.0, 0.0, 0.0, 1.5288),  # c = 0: 2 -> 4 -> 16 -> 256 -> 65536
    (4.0, 0.0, 0.0, 0.0, 0.5288),  # c = 0: one step later, so exactly 1 less
    (0.0, 1.0, 1.0, 0.0, 4.2956),  # c = 1: i -> 0, then like the Mandelbrot point c = 1
    (0.5, 0.0, 0.0, 0.0, 100.0),  # c = 0: z gets smaller with each step
]


@pytest.mark.parametrize("zx, zy, cx, cy, expected", JULIA_SMOOTH_CASES)
def test_julia_smooth(zx, zy, cx, cy, expected):
    assert mandel_rs.julia_smooth(zx, zy, cx, cy, 100) == pytest.approx(
        expected, abs=1e-4
    )


def test_image_julia_smooth_3x3():
    # same window as EXPECTED_JULIA_3X3, so the pixel centers are -1, 0 and 1
    smooths = mandel_rs.image_julia_smooth(0.0, 1.0, 3, 3, -1.5, 1.5, -1.5, 1.5, 100)
    expected = [
        [mandel_rs.julia_smooth(zx, zy, 0.0, 1.0, 100) for zx in (-1.0, 0.0, 1.0)]
        for zy in (1.0, 0.0, -1.0)
    ]
    assert np.array_equal(smooths, expected)
    assert smooths.dtype == np.float64


def test_image_smooth_not_below_counts():
    counts = mandel_rs.image_counts_fast(200, 192, -2.0, 0.5, -1.2, 1.2, 100)
    smooths = mandel_rs.image_smooth(200, 192, -2.0, 0.5, -1.2, 1.2, 100)
    assert counts.shape == smooths.shape == (192, 200)
    assert np.all(smooths >= counts)
