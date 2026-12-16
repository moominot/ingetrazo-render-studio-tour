# SPDX-License-Identifier: GPL-3.0-or-later
"""What a document brings (point ids, zone colours) neither leaves the working folder nor gets into the page as markup."""
from pathlib import Path

import pytest

from visita_virtual import panos, points as P

JS = (Path(__file__).resolve().parents[1] / "visita_virtual" / "export" / "templates" / "visor.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("pid", ["../../x", "a/b", "..\\x", "/etc/x", "..", "", "C:x", "Sala 1/2", "a\nb"])
def test_an_id_never_leaves_the_folder(tmp_path, pid):
    stem = panos.file_stem(pid)
    assert stem and not set(stem) & set("/\\:.\n")
    assert (tmp_path / f"{stem}.jpg").resolve().parent == tmp_path.resolve()
    assert panos._meta_path(tmp_path, pid).resolve().parent == (tmp_path / panos.CACHE_DIR).resolve()


def test_plain_ids_keep_their_file_and_two_ids_never_share_one():
    assert panos.file_stem("sala_a") == "sala_a" and panos.file_stem("p1") == "p1"
    assert len({panos.file_stem(x) for x in ("a/b", "a b", "a:b", "a_b")}) == 4


@pytest.mark.parametrize("raw, want", [("#12aBef", "#12aBef"), ("red'><img src=x onerror=alert(1)>", P.FLOOR_COLORS[1]),
                                       ("#12345", P.FLOOR_COLORS[1]), ("#123456\n", P.FLOOR_COLORS[1]), (None, P.FLOOR_COLORS[1])])
def test_only_a_plain_colour_is_taken(raw, want):
    assert P._floor_color_at(raw, 1) == want


def test_the_viewer_does_not_write_the_colour_as_markup():
    assert "style='background:\" + c" not in JS
