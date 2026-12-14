# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the exporter (build_html + manifest validation). No IngeTrazo, no Pillow needed."""
import base64
import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from visita_virtual.export import ManifestError, build_html, validate_manifest  # noqa: E402

# smallest valid JPEG (1x1) and PNG: enough, the exporter only reads the bytes
JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////"
    "////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


def manifest():
    return {
        "lang": "ca", "title": "Casa <prova> & \"co\"", "subtitle": "Sub", "info": "Info {{TOUR}} </script>",
        "map": {"image": True},
        "points": [
            {"id": "a", "name": "A", "text": "Text A", "map": [0.2, 0.3],
             "links": [{"to": "b", "yaw": 90, "pitch": 0, "dist": 5}], "tags": [{"yaw": 10, "pitch": 5, "text": "Tag", "icon": "material"}]},
            {"id": "b", "name": "B", "text": "", "map": [0.7, 0.6], "links": [{"to": "a", "yaw": -90}], "tags": []},
        ],
    }


@pytest.fixture
def assets(tmp_path):
    a = {}
    for k, data in (("a", JPEG), ("b", JPEG), ("__map", PNG)):
        f = tmp_path / f"{k}.img"
        f.write_bytes(data)
        a[k] = f
    return a


def codes(issues):
    return {i["code"] for i in issues}


def test_valid_manifest_has_no_issues(assets):
    assert validate_manifest(manifest(), assets) == []


@pytest.mark.parametrize("theme", ["clar", "fosc"])
def test_single_is_one_self_contained_file(tmp_path, assets, theme):
    out = build_html(manifest(), assets, tmp_path / "v.html", theme=theme)
    html = out.read_text(encoding="utf-8")
    assert out == tmp_path / "v.html"
    assert not (tmp_path / "panos").exists()
    assert "data:image/jpeg;base64," in html and html.count("data:image/") == 3
    assert re.search(r"\{\{[A-Z_]+\}\}", html.replace("{{TOUR}} <\\/script>", "")) is None   # no placeholder left
    assert html.count("</script>") == 2                      # user text could not close a <script>
    assert "&lt;prova&gt;" in html                           # title escaped in <title>
    assert '<html lang="ca">' in html
    assert len(html) < 200_000                               # tiny images -> viewer overhead only
    assert ("--bg:#16181c" in html) == (theme == "fosc")


def test_template_substitution_is_single_pass(tmp_path, assets):
    m = manifest()
    m["title"] = "{{JS}} {{CSS}}"
    html = build_html(m, assets, tmp_path / "v.html").read_text(encoding="utf-8")
    assert html.count("window.TOURVIEW = st") == 1                 # the viewer is inserted once only


def test_folder_mode(tmp_path, assets):
    out = build_html(manifest(), assets, tmp_path / "x" / "v.html", mode="folder")
    html = out.read_text(encoding="utf-8")
    files = sorted(p.name for p in (tmp_path / "x" / "panos").glob("*.js"))
    assert len(files) == 3                                    # two points + the map
    assert "base64," not in html                              # images are not in the html
    assert '"_src"' in html and "panos/000-a.js" in html
    js = (tmp_path / "x" / "panos" / "000-a.js").read_text(encoding="utf-8")
    assert js.startswith('window.__pano("a","data:image/jpeg;base64,')


def test_custom_css_is_appended(tmp_path, assets):
    css = tmp_path / "mi.css"
    css.write_text(":root{--accent:#123456}", encoding="utf-8")
    html = build_html(manifest(), assets, tmp_path / "v.html", theme="custom", css_extra=css).read_text(encoding="utf-8")
    assert html.rindex("--accent:#123456") > html.rindex("--accent:#b4521e")     # after the base theme, so it wins
    with pytest.raises(ValueError):
        build_html(manifest(), assets, tmp_path / "w.html", theme="custom")


def test_manifest_not_modified_and_map_optional(tmp_path, assets):
    m = manifest(); before = copy.deepcopy(m)
    build_html(m, assets, tmp_path / "v.html", mode="folder")
    assert m == before
    m.pop("map")
    for p in m["points"]:
        p.pop("map")
    del assets["__map"]
    html = build_html(m, assets, tmp_path / "w.html").read_text(encoding="utf-8")
    assert html.count("data:image/") == 2


def test_webp_without_pillow_keeps_source(tmp_path, assets):
    try:
        import PIL  # noqa: F401
        pytest.skip("Pillow is installed: conversion is tested in test_export_pillow")
    except ImportError:
        pass
    with pytest.warns(UserWarning):
        html = build_html(manifest(), assets, tmp_path / "v.html", image_format="webp").read_text(encoding="utf-8")
    assert "data:image/jpeg;base64," in html


# ---- invalid manifests: clear messages, all at once ----

def test_duplicate_points(assets):
    m = manifest(); m["points"].append({"id": "a", "name": "again"})
    assert "point_duplicate" in codes(validate_manifest(m))


def test_link_to_missing_point(assets):
    m = manifest(); m["points"][0]["links"].append({"to": "zzz", "yaw": 0})
    issues = validate_manifest(m)
    assert "link_unknown" in codes(issues)
    assert "'zzz'" in next(i["message"] for i in issues if i["code"] == "link_unknown")


def test_missing_images(tmp_path, assets):
    del assets["b"]
    assets["__map"] = tmp_path / "nope.png"
    c = codes(validate_manifest(manifest(), assets))
    assert {"image_missing", "map_image_file"} <= c


def test_build_raises_with_all_issues(tmp_path, assets):
    m = manifest(); m["points"][1]["id"] = "a"; m["points"][0]["links"][0]["to"] = "nope"
    with pytest.raises(ManifestError) as e:
        build_html(m, assets, tmp_path / "v.html")
    assert {"point_duplicate", "link_unknown"} <= codes(e.value.issues)
    assert not (tmp_path / "v.html").exists()
    assert "Duplicate point id" in str(e.value) and "does not exist" in str(e.value)


@pytest.mark.parametrize("mutate,code", [
    (lambda m: m.pop("title"), "title_missing"),
    (lambda m: m.update(points=[]), "points_missing"),
    (lambda m: m.update(lang="fr"), "lang_unknown"),
    (lambda m: m.update(start="q"), "start_unknown"),
    (lambda m: m["points"][0].update(map=[2, 0.1]), "map_pos_range"),
    (lambda m: m["points"][0].update(map="x"), "map_pos_invalid"),
    (lambda m: m["points"][0]["links"][0].update(yaw="n"), "not_number"),
    (lambda m: m["points"][0]["links"][0].update(pitch=120), "pitch_range"),
    (lambda m: m["points"][0]["links"][0].update(to="a"), "link_self"),
    (lambda m: m["points"][0]["tags"][0].update(icon="rocket"), "tag_icon"),
    (lambda m: m["points"][0]["tags"][0].pop("yaw"), "tag_angles"),
])
def test_invalid_fields(mutate, code):
    m = manifest(); mutate(m)
    assert code in codes(validate_manifest(m))


def test_not_an_object():
    assert codes(validate_manifest([])) == {"manifest_not_object"}


def test_bad_arguments(tmp_path, assets):
    with pytest.raises(ValueError):
        build_html(manifest(), assets, tmp_path / "v.html", mode="zip")
    with pytest.raises(ValueError):
        build_html(manifest(), assets, tmp_path / "v.html", theme="rosa")
    with pytest.raises(ValueError):
        build_html(manifest(), assets, tmp_path / "v.html", image_format="gif")


def test_not_an_image(tmp_path, assets):
    assets["a"].write_bytes(b"hello")
    with pytest.raises(ManifestError):
        build_html(manifest(), assets, tmp_path / "v.html")


def test_manifest_json_roundtrip_in_html(tmp_path, assets):
    html = build_html(manifest(), assets, tmp_path / "v.html").read_text(encoding="utf-8")
    m = re.search(r"window\.TOUR=(\{.*?\});window\.PANOS=", html, re.S)
    tour = json.loads(m.group(1).replace("<\\/", "</"))
    assert tour["points"][0]["links"][0]["to"] == "b" and tour["info"].endswith("</script>")
