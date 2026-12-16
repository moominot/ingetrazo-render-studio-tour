# SPDX-License-Identifier: GPL-3.0-or-later
"""The lines of a map's style are laid over the picture Blender made (jobs.lay_lines)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
pytest.importorskip("PySide6")
from PySide6.QtGui import QColor, QGuiApplication, QImage  # noqa: E402

from visita_virtual.blender import jobs  # noqa: E402


def test_lines_go_over_the_picture_and_the_rest_is_untouched(tmp_path):
    QGuiApplication.instance() or QGuiApplication([])
    pic, layer = tmp_path / "map.jpg", tmp_path / jobs.LINES_NAME
    base = QImage(40, 30, QImage.Format_RGB32)
    base.fill(QColor(200, 200, 200))
    assert base.save(str(pic), quality=100)
    top = QImage(40, 30, QImage.Format_ARGB32)
    top.fill(QColor(0, 0, 0, 0))
    for x in range(40):
        top.setPixelColor(x, 10, QColor(0, 0, 0, 255))
    assert top.save(str(layer))
    assert jobs.lay_lines(pic, layer)
    out = QImage(str(pic))
    assert out.pixelColor(20, 10).red() < 40                  # the ink
    assert out.pixelColor(20, 20).red() > 180                 # the picture, as it was
    assert not jobs.lay_lines(pic, tmp_path / "none.png")     # no layer: nothing to do
