"""Tests for the command line checks of scripts/draw.py."""

import subprocess
import sys
from pathlib import Path

import pytest

DRAW = Path(__file__).parent.parent / "scripts" / "draw.py"


def run_draw(tmp_path, *options):
    """Run draw.py with the options and return the finished process."""
    return subprocess.run(
        [sys.executable, str(DRAW), "--output", str(tmp_path / "x.png"), *options],
        check=False,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    "options, message",
    [
        (["--n-cols", "0"], "n-cols must be at least 1"),
        (["--n-cols", "-5"], "n-cols must be at least 1"),
        (["--max-iter", "0"], "max-iter must be at least 1"),
        (["--max-iter", "-1"], "max-iter must be at least 1"),
    ],
)
def test_invalid_size_or_max_iter(tmp_path, options, message):
    """Stop with a short error message, not a Python traceback."""
    result = run_draw(tmp_path, *options)
    assert result.returncode == 2
    assert message in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "options, message",
    [
        (["--julia", "-6", "0"], "c must not be farther than 2 from 0"),
        (["--julia", "1.5", "1.5"], "c must not be farther than 2 from 0"),
    ],
)
def test_invalid_julia(tmp_path, options, message):
    """Stop with a clear message when the Julia image would be wrong."""
    result = run_draw(tmp_path, *options)
    assert result.returncode == 2
    assert message in result.stderr


def test_julia_draws(tmp_path):
    """c = -2 is exactly at the limit, so it is still allowed."""
    result = run_draw(tmp_path, "--julia", "-2", "0", "--n-cols", "20")
    assert result.returncode == 0, result.stderr
    # 20 x 20: the default window of --julia is square
    assert "(20, 20)" in result.stdout
    assert (tmp_path / "x.png").exists()


def test_julia_smooth_draws(tmp_path):
    """--julia and --smooth work together: the counts are fractional numbers."""
    result = run_draw(tmp_path, "--julia", "0", "1", "--smooth", "--n-cols", "20")
    assert result.returncode == 0, result.stderr
    assert "float64" in result.stdout


def test_flat_window_still_draws(tmp_path):
    """A window that is too flat for one row still gives an image."""
    result = run_draw(tmp_path, "--y-min", "0", "--y-max", "0.001")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "x.png").exists()
