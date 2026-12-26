"""Keyboard navigation in the zoom viewer."""

from types import SimpleNamespace

import matplotlib.pyplot as plt

import zoom


def test_reset_and_back(monkeypatch):
    monkeypatch.setattr(zoom, "N_COLS", 50)
    monkeypatch.setattr(zoom, "N_ROWS", 48)
    viewer = zoom.ZoomViewer()
    reset = SimpleNamespace(key="0")
    back = SimpleNamespace(key="b")
    try:
        viewer.pending[0].result()
        viewer.check_result()
        first = viewer.rgba
        viewer.on_select(
            SimpleNamespace(xdata=-1, ydata=-0.5),
            SimpleNamespace(xdata=0, ydata=0.5),
        )
        viewer.on_key(reset)
        assert len(viewer.history) == 1
        viewer.pending[0].result()
        viewer.check_result()
        detail = viewer.rgba
        viewer.on_key(reset)
        assert viewer.rgba is first
        assert viewer.window == zoom.START_WINDOW
        assert viewer.max_iter == zoom.START_MAX_ITER
        viewer.on_key(reset)
        viewer.on_key(back)
        assert viewer.rgba is detail
        viewer.on_key(back)
        assert viewer.rgba is first
    finally:
        viewer.executor.shutdown()
        plt.close(viewer.fig)
