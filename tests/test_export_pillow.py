# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional conversion with Pillow (skipped when Pillow is not installed)."""
import sys
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image  # noqa: E402
from visita_virtual.export import build_html  # noqa: E402


def test_webp_conversion_and_recompress(tmp_path):
    for k in ("a", "b"):
        Image.new("RGB", (256, 128), (200, 50, 20)).save(tmp_path / f"{k}.jpg", quality=100)
    m = {"title": "T", "lang": "en", "points": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]}
    assets = {k: tmp_path / f"{k}.jpg" for k in ("a", "b")}
    html = build_html(m, assets, tmp_path / "w.html", image_format="webp").read_text(encoding="utf-8")
    assert "data:image/webp;base64," in html and "image/jpeg" not in html
    plain = build_html(m, assets, tmp_path / "p.html").stat().st_size
    small = build_html(m, assets, tmp_path / "q.html", quality=30, recompress=True).stat().st_size
    assert small <= plain
