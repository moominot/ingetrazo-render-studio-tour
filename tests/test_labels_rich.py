"""Labels with several lines and a little HTML: the white list, the manifest fields, the editor (form and popover), the undo steps,
and that putting a label on a big model does not make anyone wait."""
import json
import re
import time

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QVector3D as V

import house_model as H
from fakes import FakeApp, label_rows, make_deps

H.qapp()
from visita_virtual import flow, labels as L, links, points as P, rich_text as R  # noqa: E402
from visita_virtual.export import validate_manifest  # noqa: E402
from visita_virtual.panel import VisitPanel  # noqa: E402


# ---- the clean-up --------------------------------------------------------------------------------

HOSTILE = [
    '<script>alert(1)</script>', '<img src=x onerror=alert(1)>', '<a href="javascript:alert(1)">x</a>',
    '<a href="JaVaScRiPt:alert(1)">x</a>', '<a href="java\tscript:alert(1)">x</a>', '<a href="&#106;avascript:alert(1)">x</a>',
    '<a href="data:text/html;base64,AAAA">x</a>', '<a href="vbscript:x">x</a>', '<b onclick="alert(1)">x</b>',
    '<p style="background:url(javascript:x)">x</p>', '<iframe src="http://e"></iframe>', '<svg onload=alert(1)>',
    '<b><script>alert(1)</script></b>', '<!-- <script>alert(1)</script> -->', '<b a=">"><script>x</script>',
    '<style>*{x:y}</style><b>k</b>', '<object data=x></object><b>k</b>', '<<script>script>alert(1)<</script>/script>',
    '<b>&#x3c;script&#x3e;alert(1)&#x3c;/script&#x3e;</b>', '<a href="http://x" onmouseover="alert(1)">x</a>',
    '<img src="x"><b>k</b>', '<b onerror="x"', '<scr<script>ipt>alert(1)</scr</script>ipt>', '<a href=java&#115;cript:alert(1)>x</a>',
    '<a href="&#x6A;avascript&colon;alert(1)">x</a>', '<b/onclick=alert(1)>x</b>', '< script >alert(1)</ script >', '<!--[if IE]><script>x</script><![endif]-->', '<b>&amp</b> &#; &#xZZ; &bogus; &lt', '<a href=\'http://x" onclick="y\'>x</a>',
]


@pytest.mark.parametrize("src", HOSTILE)
def test_hostile_input_never_makes_a_live_tag(src):
    out = R.clean_html(src)
    import re
    tags = re.findall(r"<\s*/?\s*([a-zA-Z0-9]+)([^>]*)>", out)
    for name, rest in tags:
        assert name.lower() in R.ALLOWED, (src, out)
        if name.lower() != "a":
            assert rest.strip() in ("", "/"), (src, out)
    # no attribute at all but a safe href on a link
    for m in re.finditer(r"<a ([^>]*)>", out):
        assert re.fullmatch(r'href="(https?|mailto):[^"<>]*"', m.group(1)), (src, out)
    assert "<script" not in out.lower()


def test_what_passes_and_what_is_escaped():
    assert R.clean_html("<b>a</b> <i>b</i> <u>c</u> <em>d</em> <strong>e</strong>") == "<b>a</b> <i>b</i> <u>c</u> <em>d</em> <strong>e</strong>"
    assert R.clean_html("<h3>T</h3><p>x</p><ul><li>a</li><li>b</li></ul>") == "<h3>T</h3><p>x</p><ul><li>a</li><li>b</li></ul>"
    assert R.clean_html('<a href="https://ex.org/a?b=1&c=2">go</a>') == '<a href="https://ex.org/a?b=1&amp;c=2">go</a>'
    assert R.clean_html('<a href="mailto:me@ex.org">m</a>') == '<a href="mailto:me@ex.org">m</a>'
    assert R.clean_html('<a href="/relative">r</a>') == "r"                       # no safe address: only its text
    assert R.clean_html('<b onclick="x" style="y">a</b>') == "<b>a</b>"            # attributes go
    assert R.clean_html("<b>a<br/>b</b>") == "<b>a<br>b</b>"
    assert R.clean_html("<div>x</div><b>y</b>") == "&lt;div&gt;x&lt;/div&gt;<b>y</b>"        # not on the list: shown as text
    assert R.clean_html("<b>never closed") == "<b>never closed</b>"
    assert R.clean_html("<b>x</i></b></p>") == "<b>x</b>"                          # stray closers are dropped
    assert R.clean_html("<a href=\"http://a\"><a href=\"http://b\">n</a></a>") == '<a href="http://a">n</a>'   # no link in a link


def test_a_list_on_its_own_line_does_not_leave_a_blank_one():
    assert R.clean_html("Intro\n<ul>\n<li>a</li>\n<li>b</li>\n</ul>\nend") == "Intro<ul><li>a</li><li>b</li></ul>end"
    assert R.clean_html("a<br>b") == "a<br>b"


def test_plain_text_is_escaped_and_lines_become_br():
    assert R.clean_html("Oak & pine\nsecond < line") == "Oak &amp; pine<br>second &lt; line"
    assert R.clean_html("") == "" and R.clean_html("  \n ") == ""
    assert R.clean_html("a &amp; b") == "a &amp;amp; b"                             # plain text means plain: nothing is decoded
    assert not R.looks_like_html("5 < 6 and <div>") and R.looks_like_html("x <b>y</b>")


def test_plain_version_and_export_fields():
    assert R.to_plain("<p>Hi</p><ul><li>one</li><li>two</li></ul>") == "Hi\n\n• one\n• two"
    assert R.to_plain("a<br>b &amp; c") == "a\nb & c"
    assert R.to_plain("a\r\nb") == "a\nb"
    assert R.export_fields("Oak") == {"text": "Oak"}                              # one plain line: no html field
    assert R.export_fields("a\nb") == {"text": "a\nb", "html": "a<br>b"}
    f = R.export_fields("<b>Oak</b>\nsecond")
    assert f["text"] == "Oak\nsecond" and f["html"] == "<b>Oak</b><br>second"
    assert R.export_fields("<script>x</script>") == {"text": "<script>x</script>"}  # plain text that looks like code stays text
    assert R.first_line("<b>Oak</b>\nsecond") == "Oak" and len(R.first_line("x" * 200)) <= 60
    assert len(R._norm("x" * 10000)) == R.MAX_SOURCE


# ---- the manifest ----------------------------------------------------------------------------------

@pytest.fixture()
def app(qapp):
    return FakeApp()


def test_projection_carries_text_and_html(app):
    sc = H.build_house()
    points = H.add_point_scenes(sc)
    anchors = [{"id": "e1", "pos": [4.0, 0.4, 0.75], "normal": [0, 0, 1], "text": "<b>Table</b>\nOak, 3 cm", "icon": "material"},
               {"id": "e2", "pos": [7.5, 1.0, 0.5], "normal": [0, 0, 1], "text": "Chest", "icon": "star"}]
    tags, _seen = L.project(points, anchors, links.Geometry(tris=links.scene_triangles(sc)))
    t = {x["text"]: x for x in tags["sala_a"]}
    assert t["Table\nOak, 3 cm"]["html"] == "<b>Table</b><br>Oak, 3 cm"
    assert "html" not in t["Chest"]
    manifest = {"title": "x", "points": [{"id": "sala_a", "name": "A", "links": [], "tags": tags["sala_a"]}]}
    assert [i for i in validate_manifest(manifest) if i["code"].startswith("tag")] == []
    json.dumps(manifest)


def test_generate_writes_html_to_the_manifest_and_it_is_clean(app, tmp_path):
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), 'Wall<script>alert(1)</script>\n<a href="javascript:x">bad</a> <i>ok</i>', "info")
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    manifest = next(c for c in calls.log if c[0] == "html")[1]
    (tag,) = manifest["points"][0]["tags"]
    assert tag["html"] == "Wall&lt;script&gt;alert(1)&lt;/script&gt;<br>bad <i>ok</i>"
    assert tag["text"] == "Wall<script>alert(1)</script>\nbad ok"
    assert [i for i in validate_manifest(manifest) if i["code"].startswith("tag")] == []


def test_the_warning_names_the_label_by_its_first_line():
    lost = [{"id": "o", "pos": [30.0, 30.0, 1.0], "normal": None, "text": "<b>Far</b>\nmore", "icon": "info"}]
    assert L.warnings_for(lost, {"o": []})[0][1] == {"name": "Far"}


# ---- the editor ------------------------------------------------------------------------------------

@pytest.fixture()
def made(qapp, tmp_path):
    app = FakeApp()
    deps, _calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    panel.resize(260, 900)
    return panel, app


def click(panel, app, world=(1.0, 2.0, 0.0), face=None):
    from tools.base import ToolContext
    face = face or app.scene.groups[0].mesh.faces[1]
    app.viewport.pick_face_any = lambda x, y: (face, None)
    panel.labels.start_tool()
    panel.labels.tool.on_click(ToolContext(app.viewport, V(*world), QPointF(10, 10), Qt.NoModifier, None))








# ---- not making anyone wait --------------------------------------------------------------------------

def _big_scene(app, quads=60_000):
    from core.group import Group
    from core.mesh import Mesh
    n = int(quads ** 0.5)
    m = Mesh()
    for i in range(n):
        for j in range(n):
            x, y = i * 0.1, j * 0.1
            m.add_face([V(x, y, 0.3), V(x + .1, y, 0.3), V(x + .1, y + .1, 0.3), V(x, y + .1, 0.3)])
    app.scene.groups.append(Group(m, name="Big"))
    return m


def test_a_label_on_a_big_model_is_instant_and_the_count_runs_in_slices(made):
    panel, app = made
    mesh = _big_scene(app)                                # 120,000 triangles
    for k in range(4):
        P.add_point(app.history, app.scene, app.viewport.camera, (1 + k, 3, 0.3), None, alt=1.6)
    panel.refresh()
    lc = panel.labels
    idx = lc.index
    face = mesh.faces[10]
    lc.start_tool()                                       # the triangles are collected now, in slices
    t_end = time.perf_counter() + 60
    from PySide6.QtWidgets import QApplication
    while not idx.ready and time.perf_counter() < t_end:
        QApplication.processEvents()
        time.sleep(0.001)
    assert idx.ready and idx.tris is not None and len(idx.tris) >= 119_000 and idx.stats["builds"] == 1
    from tools.base import ToolContext
    app.viewport.pick_face_any = lambda x, y: (face, app.scene.groups[-1])
    for k in range(3):
        t = time.perf_counter()
        lc.tool.on_click(ToolContext(app.viewport, V(1 + k, 2, 0.3), QPointF(10, 10), Qt.NoModifier, None))
        assert time.perf_counter() - t < 0.1               # the label is there at once
        assert L.get(app.scene, f"e{k + 1}") is not None
        while not idx.ready and time.perf_counter() < t_end:
            QApplication.processEvents()
            time.sleep(0.001)
        assert idx.stats["builds"] == 1                    # our own edits did not make it collect the model again
    assert len(idx.seen) == 3 and all(len(v) == 4 for v in idx.seen.values())


def test_slices_are_short_and_a_model_edit_starts_again(made):
    panel, app = made
    _big_scene(app, 40_000)
    pts = [P.add_point(app.history, app.scene, app.viewport.camera, (1, 3, 0.3), None, alt=1.6)]
    L.add_label(app.history, app.scene, (2.0, 2.0, 0.3), None, "x", "info")
    idx = L.SeenIndex()
    idx.want(app.scene, L.labels(app.scene), P.points(app.scene))
    worst, steps = 0.0, 0
    while True:
        t = time.perf_counter()
        more = idx.step(0.01)
        worst, steps = max(worst, time.perf_counter() - t), steps + 1
        if not more:
            break
    assert steps > 5 and worst < 0.15 and idx.ready
    first = idx.tris
    v = app.scene.version
    app.scene.version += 1                                 # the model changed (not by us)
    idx.want(app.scene, L.labels(app.scene), P.points(app.scene))
    assert idx.tris is None
    while idx.step(0.01):
        pass
    assert idx.ready and idx.tris is not first and idx.stats["builds"] == 2
    app.scene.version += 1
    idx.adopt(app.scene, v + 1)                            # ... and an edit of ours that left the model alone
    idx.want(app.scene, L.labels(app.scene), P.points(app.scene))
    assert idx.tris is not None


def test_a_model_over_the_limit_is_not_counted_live(made):
    panel, app = made
    _big_scene(app, 3_000)
    P.add_point(app.history, app.scene, app.viewport.camera, (1, 3, 0.3), None, alt=1.6)
    L.add_label(app.history, app.scene, (2.0, 2.0, 0.3), None, "x", "info")
    idx = L.SeenIndex(max_tris=1000)
    idx.want(app.scene, L.labels(app.scene), P.points(app.scene))
    while idx.step(0.01):
        pass
    assert idx.too_big and not idx.ready


def test_the_package_does_not_need_modules_the_program_leaves_out():
    """The program's bundled Python has no ``html.parser`` (found in the isolated run): the clean-up is hand-made."""
    from pathlib import Path
    import re
    for f in Path(R.__file__).parent.glob("*.py"):
        code = re.sub(r'""".*?"""|#.*', "", f.read_text(encoding="utf-8"), flags=re.S)
        assert "html.parser" not in code and "HTMLParser" not in code, f.name


# ---- pictures --------------------------------------------------------------------------------------

def _jpeg(w=64, h=48, noisy=False):
    import base64
    import random
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QColor, QImage
    img = QImage(w, h, QImage.Format_RGB32)
    img.fill(QColor(200, 120, 60))
    if noisy:
        rnd = random.Random(1)
        for y in range(h):
            for x in range(w):
                img.setPixel(x, y, rnd.getrandbits(24) | 0xFF000000)
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "JPEG", 80)
    return "data:image/jpeg;base64," + base64.b64encode(bytes(data)).decode()


GOOD = None


def good():
    global GOOD
    GOOD = GOOD or _jpeg()
    return GOOD


def test_a_real_data_picture_passes_and_is_rebuilt_from_scratch():
    out = R.clean_html(f'<img src="{good()}" alt="A &quot;wall&quot;" width="64" height="48" onerror="x" style="y">')
    assert out == f'<img src="{good()}" alt="A &quot;wall&quot;" width="64" height="48">'
    assert R.clean_html(f'<img src="{good()}" width="64">') == f'<img src="{good()}" alt="">'      # both sizes or none
    assert "<img src=" in R.clean_html(f"<IMG SRC='{good()}' />x") and R.clean_html(f"<IMG SRC='{good()}' />x").endswith("x")


@pytest.mark.parametrize("src", [
    "http://example.org/a.jpg", "https://example.org/a.png", "//example.org/a.jpg", "a.jpg", "C:\\x\\a.jpg", "file:///a.jpg",
    "javascript:alert(1)", "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=", "data:image/gif;base64,R0lGODlhAQABAAAAACw=",
    "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==", "data:image/jpeg;base64,AAAA", "data:image/jpeg;base64,!!!!",
    "data:image/jpeg,%FF%D8%FF", "data:image/png;base64," + "A" * 100, "data:image/jpeg;charset=utf-8;base64,/9j/4AAQ",
    "DATA:image/jpeg;base64,/9j/4AAQ", " javascript:x", "",
])
def test_any_other_picture_source_is_dropped(src):
    out = R.clean_html(f'ok <img src="{src}" alt="x"> <img src="{src}"/> end')
    assert "<img" not in out and out.startswith("ok") and out.endswith("end"), out


def test_a_huge_picture_is_dropped_and_the_alt_is_safe():
    import base64
    big = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"0" * (R.MAX_IMAGE_BYTES + 10)).decode()
    assert R.safe_image_src(big) is None
    assert R.clean_html("[img 1]", [{"id": 1, "src": big, "alt": "", "w": 1, "h": 1}]) == ""
    out = R.clean_html(f'<img src="{good()}" alt=\'"><script>alert(1)</script>\'>')
    assert "<script" not in out and "&quot;&gt;&lt;script&gt;" in out
    assert len(R.clean_html(f'<img src="{good()}" alt="{"x" * 1000}">')) < len(good()) + 400      # alt cut at 300
    # the picture is not shown as text by the plain version
    assert R.to_plain(f'a <img src="{good()}" alt="wall"> b') == "a [wall] b"
    assert R.export_fields(f'<img src="{good()}">')["text"] == ""


def test_markers_are_expanded_for_the_page_only():
    imgs = [{"id": 1, "src": good(), "alt": "Wall", "w": 64, "h": 48}]
    f = R.export_fields("See\n[img 1]\n[img 2]", imgs)
    assert f["text"] == "See\n[Wall]\n[img 2]" and f["html"].count("<img ") == 1 and "[img 2]" in f["html"]
    assert R.clean_html("[img 1]") == "[img 1]"                                   # no picture given: just the text
    assert len(R.clean_html("x" * 10_000 + "[img 1]", imgs)) < 5000               # the source is cut, the picture is not


def test_the_cleaner_is_idempotent_with_pictures():
    imgs = [{"id": 1, "src": good(), "alt": "A <b>", "w": 64, "h": 48}]
    once = R.clean_html("<p>hi</p>[img 1]<ul><li>x</li></ul>", imgs)
    assert R.clean_html(once) == once


def test_encode_scales_and_stays_light(qapp):
    from PySide6.QtGui import QColor, QImage
    from visita_virtual import label_editor as E
    import base64
    big = QImage(1600, 1000, QImage.Format_RGB32)
    big.fill(QColor(10, 100, 200))
    uri, w, h = E.encode_image(big)
    assert (w, h) == (480, 300) and uri.startswith("data:image/jpeg;base64,") and R.safe_image_src(uri)
    small = QImage(100, 50, QImage.Format_ARGB32)
    small.fill(QColor(0, 0, 0, 0))
    uri2, w2, h2 = E.encode_image(small)
    assert (w2, h2) == (100, 50)                                                   # never enlarged; transparent put on white
    img = QImage.fromData(base64.b64decode(uri2.split(",")[1]))
    assert img.pixelColor(5, 5).red() > 240
    import random
    noisy = QImage(900, 900, QImage.Format_RGB32)
    rnd = random.Random(2)
    for y in range(0, 900):
        for x in range(0, 900):
            noisy.setPixel(x, y, rnd.getrandbits(24) | 0xFF000000)
    uri3, w3, h3 = E.encode_image(noisy, max_bytes=60_000)
    assert len(base64.b64decode(uri3.split(",")[1])) <= 60_000 and w3 <= 480
    assert E.encode_image(QImage()) is None


def _photo(qapp):
    from PySide6.QtGui import QColor, QImage
    img = QImage(900, 600, QImage.Format_RGB32)
    img.fill(QColor(180, 90, 40))
    return img








def test_picture_goes_to_the_manifest_and_is_clean_and_heavy_labels_warn(made, qapp, tmp_path, monkeypatch):
    panel, app = made
    lc = panel.labels
    for x in (2, 6):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "x", "info")
    lc.start_tool()
    lc.popover.open_for("e1", "Wall", "info", None)
    lc.popover.form.add_image(_photo(qapp), "A <wall>")
    lc.popover.finish()
    deps, calls = make_deps()
    res = flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    manifest = next(c for c in calls.log if c[0] == "html")[1]
    tags = [t for p in manifest["points"] for t in p["tags"]]
    assert len(tags) == 2
    assert len(manifest["images"]) == 1                                           # ONE copy of the picture, however many panoramas see it
    ref = next(iter(manifest["images"]))
    for t in tags:
        assert t["html"].count("<img ") == 1 and 'alt="A &lt;wall&gt;"' in t["html"] and t["text"] == "[A <wall>]Wall"
        assert f'data-img="{ref}"' in t["html"] and "base64" not in t["html"]      # named, not carried
        assert R._clean_text(t["html"]) == t["html"]                                # what the viewer gets is already clean
        assert 'width="480" height="320"' in t["html"]
    assert validate_manifest(manifest) == []
    assert [i for i in validate_manifest(manifest) if i["code"].startswith("tag")] == []
    assert not any("MB" in w[0] for w in res.warnings)
    monkeypatch.setattr(L, "WEIGHT_WARN", 1000)
    res = flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    assert any("weigh" in w[0] for w in res.warnings)




# ---- pictures kept once (manifest ``images``) -----------------------------------------------------

import base64 as _b64  # noqa: E402


def _uri(kind="png", payload=b"x" * 40):
    magic = {"png": b"\x89PNG\r\n\x1a\n", "jpeg": b"\xff\xd8\xff\xe0", "webp": b"RIFF\x00\x00\x00\x00WEBP"}[kind]
    return f"data:image/{kind};base64," + _b64.b64encode(magic + payload).decode()


def _man(images, html='<img data-img="a1" alt="x">'):
    return {"title": "T", "points": [{"id": "p", "tags": [{"yaw": 0, "pitch": 0, "text": "t", "html": html}]}], **({"images": images} if images is not None else {})}


def _codes(m):
    return sorted({i["code"] for i in validate_manifest(m)})


def test_images_dictionary_is_validated_with_stable_codes():
    assert _codes(_man({"a1": _uri()})) == []
    assert _codes(_man({"a1": _uri("jpeg")})) == [] and _codes(_man({"a1": _uri("webp")})) == []
    assert _codes(_man({})) == ["image_unknown"]                                   # named but not there
    assert _codes(_man({"b": _uri()})) == ["image_unknown"]
    assert _codes(_man(["a1"])) == ["image_unknown", "images_invalid"] or _codes(_man(["a1"])) == ["images_invalid"]
    assert "images_invalid" in _codes(_man("x"))
    assert "image_name_invalid" in _codes(_man({"__proto__": _uri()}))
    assert "image_name_invalid" in _codes(_man({"a b": _uri()}))
    for bad in ("http://evil.example/x.png", "data:image/svg+xml;base64,PHN2Zy8+", "data:image/png;base64,@@@@", _uri("png")[:-3],
                "data:image/jpeg;base64," + _b64.b64encode(b"not a jpeg").decode(), 5, None):
        assert "image_data_invalid" in _codes(_man({"a1": bad})), bad
    assert "image_too_big" in _codes(_man({"a1": _uri("jpeg", b"x" * 300_001)}))
    assert _codes(_man({"a1": _uri("jpeg", b"x" * 290_000)})) == []
    assert "images_invalid" in _codes(_man({f"k{i}": _uri() for i in range(201)}, html=""))


def test_img_with_a_name_is_cleaned_and_a_bad_name_is_dropped():
    assert R.clean_html('<img data-img="abc_1-2" alt="a&b" width="10" height="5">') == '<img data-img="abc_1-2" alt="a&amp;b" width="10" height="5">'
    for bad in ('data-img="__proto__"', 'data-img="a b"', 'data-img="a&quot; onerror=&quot;x"', 'data-img="../x"', "data-img=\"\" src=http://e/x"):
        assert R.clean_html(f"<img {bad}>") == "", bad
    assert R.clean_html('<img data-img="ok" src="http://evil/x.png" onerror="x">') == '<img data-img="ok" alt="">'     # only the name counts
    assert R.image_refs('<b>x</b><img data-img="a1"><img data-img="a1"><img data-img="b2" alt="y">') == ["a1", "b2"]


def test_a_label_seen_from_four_points_weighs_one_copy(made, qapp, tmp_path):
    panel, app = made
    lc = panel.labels
    for x in (2, 4, 6, 8):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (5.0, 0.0, 1.5), (0, 1, 0), "x", "info")
    lc.start_tool()
    lc.popover.open_for("e1", "Wall", "info", None)
    import random
    img = _photo(qapp)
    from PySide6.QtGui import QColor
    rnd = random.Random(1)
    for _ in range(600):                                     # noise: a photograph does not compress to nothing
        img.setPixelColor(rnd.randrange(900), rnd.randrange(600), QColor(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
    lc.popover.form.add_image(img, "pic")
    lc.popover.finish()
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    manifest = next(c for c in calls.log if c[0] == "html")[1]
    tags = [t for p in manifest["points"] for t in p["tags"]]
    assert len(tags) >= 2
    (uri,) = manifest["images"].values()
    blob = json.dumps(manifest)
    assert blob.count(uri) == 1                              # the data is written ONCE, whatever the number of panoramas
    assert len(blob) < len(uri) * 1.2 + 20000
    from visita_virtual.export import build_html
    from fakes import make_deps as _md  # noqa: F401
    assert L.tags_weight({p["id"]: p["tags"] for p in manifest["points"]}, manifest["images"]) < len(uri) * 1.2 + 5000


def test_only_used_pictures_are_exported(made, qapp, tmp_path):
    panel, app = made
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "x", "info")
    L.add_media(app.scene, _uri())                           # a picture nobody uses
    lc = panel.labels
    lc.start_tool()
    lc.popover.open_for("e1", "Wall", "info", None)
    lc.popover.form.add_image(_photo(qapp), "pic")
    lc.popover.finish()
    assert len(L.media(app.scene)) == 2
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    manifest = next(c for c in calls.log if c[0] == "html")[1]
    assert len(manifest["images"]) == 1


def test_orphan_pictures_are_pruned_without_losing_undo(made, qapp):
    panel, app = made
    sc, h = app.scene, app.history
    L.add_label(h, sc, (4.0, 0.0, 1.5), (0, 1, 0), "x", "info")
    lc = panel.labels
    lc.start_tool()
    lc.popover.open_for("e1", "Wall", "info", None)
    lc.popover.form.add_image(_photo(qapp), "pic")
    lc.popover.finish()
    (ref,) = L.media(sc)
    assert L.prune_media(h, sc) == 0                         # in use: nothing to do, no undo step
    L.remove_label(h, sc, "e1")
    n = len(h._undo) if hasattr(h, "_undo") else None
    assert L.prune_media(h, sc) == 1 and L.media(sc) == {}
    h.undo()                                                 # the picture is back...
    assert ref in L.media(sc) and L.get(sc, "e1") is None
    h.undo()                                                 # ...so undoing the label's removal finds it
    assert L.get(sc, "e1")["images"][0]["ref"] == ref and L.resolved_images(sc, L.get(sc, "e1"))
    h.redo()
    h.redo()
    assert L.media(sc) == {} and L.get(sc, "e1") is None
    h.undo(); h.undo()
    assert L.resolved_images(sc, L.get(sc, "e1"))
    assert n is None or n >= 1


def test_closing_the_tool_prunes_the_unused_pictures(made, qapp):
    panel, app = made
    lc = panel.labels
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "x", "info")
    lc.start_tool()
    lc.popover.open_for("e1", "Wall", "info", None)
    lc.popover.form.add_image(_photo(qapp), "pic")
    lc.popover.finish()
    L.remove_label(app.history, app.scene, "e1")
    assert len(L.media(app.scene)) == 1
    lc._tool_state(False)
    assert L.media(app.scene) == {}
    app.history.undo()
    app.history.undo()
    assert L.resolved_images(app.scene, L.get(app.scene, "e1"))


# ---- the one edit window: WYSIWYG, buttons, pasted HTML, pictures, videos ---------------------------------------------------

def _select_all(form):
    form.text.selectAll()


def test_a_click_opens_the_window_and_writing_there_is_one_undo_step_each(made):
    panel, app = made
    lc = panel.labels
    click(panel, app)
    assert lc.popover.isVisible() and lc.popover.label_id == "e1"
    n = len(app.history.undo_stack)
    form = lc.popover.form
    form.set_values("", "info")
    form.text.setPlainText("Lime plaster\nthree coats")
    _select_all(form)
    form.buttons["bold"].click()
    lc.popover.finish()
    assert not lc.popover.isVisible()
    a = L.get(app.scene, "e1")
    assert a["text"] == "<b>Lime plaster</b>\n<b>three coats</b>" and len(app.history.undo_stack) == n + 1
    lc.count()
    assert [t for k, _i, t in label_rows(panel) if k == "label"] == ["Lime plaster"]                  # the tree follows
    click(panel, app)
    lc.popover.form.icon_box.setCurrentIndex(lc.popover.form.icon_box.findData("door"))
    lc.popover.form.icon_box.activated.emit(lc.popover.form.icon_box.currentIndex())
    assert L.get(app.scene, "e2")["icon"] == "info"                 # nothing is stored until OK
    lc.popover.accept()
    assert L.get(app.scene, "e2")["icon"] == "door"
    app.history.undo()
    assert L.get(app.scene, "e2")["icon"] == "info"
    app.history.undo()                                   # the second label's own creation
    app.history.undo()                                   # the text of the first
    assert L.get(app.scene, "e1")["text"] == ""


def test_the_edit_window_is_the_one_that_opens_on_the_click(made):
    """Making a label and editing one open the SAME window: one object, one look, a window that moves and resizes."""
    panel, app = made
    lc = panel.labels
    click(panel, app)
    first = lc.popover
    win = first
    assert win.isVisible()
    flags = win.windowFlags()
    assert flags & Qt.WindowType_Mask == Qt.Dialog and win.isWindow()                          # a dialog like the extension's others
    assert not flags & Qt.FramelessWindowHint and not flags & Qt.WindowStaysOnTopHint and flags & Qt.WindowCloseButtonHint
    assert win.isModal() and win.parent() is not None                                           # modal, hanging from the program's window
    from PySide6.QtWidgets import QDialogButtonBox, QPushButton, QToolButton
    assert isinstance(win.ok_button, QPushButton) and win.findChild(QDialogButtonBox) is not None
    assert win.isSizeGripEnabled() and win.minimumSize() != win.maximumSize()                   # and resized
    win.form.set_values("", "info")
    win.form.text.setPlainText("one\ntwo")
    win.form.icon_box.setCurrentIndex(win.form.icon_box.findData("plant"))
    win.form.icon_box.activated.emit(win.form.icon_box.currentIndex())
    n = len(app.history.undo_stack)
    win.finish()
    assert len(app.history.undo_stack) == n + 1
    assert (L.get(app.scene, "e1")["text"], L.get(app.scene, "e1")["icon"]) == ("one\ntwo", "plant")
    lc.edit_label("e1")
    assert lc.popover is first and first.isVisible() and first.label_id == "e1"                 # editing: the same window
    assert first.form.source() == "one\ntwo" and first.form.icon_box.currentData() == "plant"
    assert first.windowTitle()


def test_cancel_and_escape_throw_the_changes_away_and_ok_keeps_them_as_one_step(made, qapp):
    panel, app = made
    lc = panel.labels
    click(panel, app)
    win = lc.popover
    n = len(app.history.undo_stack)
    win.form.set_values("", "info")
    win.form.text.setPlainText("lost")
    win.form._commit_text()
    win.reject()
    assert not win.isVisible() and L.get(app.scene, "e1")["text"] == "" and len(app.history.undo_stack) == n
    lc.edit_label("e1")
    win.form.text.setPlainText("kept")
    win.form.icon_box.setCurrentIndex(win.form.icon_box.findData("star"))
    win.form.icon_box.activated.emit(win.form.icon_box.currentIndex())
    win.accept()
    assert (L.get(app.scene, "e1")["text"], L.get(app.scene, "e1")["icon"]) == ("kept", "star") and len(app.history.undo_stack) == n + 1


def test_the_window_remembers_its_size_and_place(made):
    from PySide6.QtCore import QPoint
    panel, app = made
    lc = panel.labels
    win = lc.popover
    win.open_for("e1", "x", "info", QPoint(100, 100))
    win.setGeometry(150, 120, 520, 430)
    win.finish()
    win.open_for("e1", "x", "info", QPoint(300, 300))               # another click: the window stays where the person left it
    assert win.geometry().getRect() == (150, 120, 520, 430)
    win.finish()
    from visita_virtual import label_editor
    assert label_editor.QSettings().value(label_editor._GEOMETRY_KEY) == "150,120,520,430"        # and for the next session


def test_the_window_is_not_a_second_kind_of_dialog():
    from visita_virtual import dialogs
    assert not hasattr(dialogs, "LabelDialog")


def test_there_is_no_html_to_write_and_the_buttons_are_the_usual_ones(made):
    from PySide6.QtWidgets import QPlainTextEdit
    panel, app = made
    form = panel.labels.popover.form
    assert not form.findChildren(QPlainTextEdit) and not hasattr(form, "preview")           # what you see is the final view
    assert list(form.buttons) == ["heading", "bold", "italic", "underline", "clear", "bullets", "numbers", "link", "view", "image", "video"]
    from PySide6.QtCore import QSize
    for key, b in form.buttons.items():                                                    # every button shows something (not just a name)
        assert not b.icon().isNull() and b.toolTip(), key
        img = b.icon().pixmap(QSize(18, 18)).toImage()
        assert any(img.pixelColor(x, y).alpha() > 0 for x in range(18) for y in range(18)), key


def test_formatting_buttons_work_on_what_you_see(made):
    panel, app = made
    form = panel.labels.popover.form
    form.set_values("hello world", "info")
    _select_all(form)
    for key, expect in (("bold", "<b>hello world</b>"), ("italic", "<i><b>hello world</b></i>"), ("underline", "<u><i><b>hello world</b></i></u>")):
        form.buttons[key].click()
        assert form.source() == expect, key
    assert all(form.buttons[k].isChecked() for k in ("bold", "italic", "underline"))
    form.buttons["clear"].click()
    assert form.source() == "hello world"                                                    # back to plain text
    form.buttons["heading"].click()
    assert form.source() == "<h3>hello world</h3>" and form.buttons["heading"].isChecked()
    form.buttons["heading"].click()
    assert form.source() == "hello world"
    form.buttons["bullets"].click()
    assert form.source() == "<ul><li>hello world</li></ul>" and form.buttons["bullets"].isChecked()
    form.buttons["numbers"].click()
    assert form.source() == "<ol><li>hello world</li></ol>"
    form.buttons["numbers"].click()                                                          # the same button again takes the list off
    assert form.source() == "hello world"
    assert R.clean_html(form.source()) == "hello world"


@pytest.mark.parametrize("source", ["plain\nlines", "a < b & c", "<b>Lime</b> plaster\nthree <i>coats</i> <u>u</u>", "",
                                    "<h3>Title</h3>para<ul><li>one</li><li>two <b>b</b></li></ul>after",
                                    '<ol><li>x</li></ol><a href="https://a.b/c?x=1&amp;y=2">link</a>', "<h4>small</h4>", "<p>&lt;b&gt; literal</p>",
                                    "see [video https://www.youtube.com/watch?v=dQw4w9WgXcQ] ok"])
def test_what_is_stored_comes_back_as_it_was_written(made, source):
    """The editor shows the label as the page will and writes it back the same: opening a label and leaving it changes nothing."""
    panel, app = made
    form = panel.labels.popover.form
    form.set_values(source, "info")
    assert form.source() == source
    seen = []
    form.changed.connect(lambda *a: seen.append(a))
    form._commit_text()
    assert seen == []                                                                       # no change, no undo step


def test_the_editor_shows_the_final_view(made):
    panel, app = made
    form = panel.labels.popover.form
    form.set_values("<h3>Plaster</h3><p>Lime <b>wall</b></p><ul><li>two coats</li></ul>", "info")
    assert form.text.toPlainText().split("\n")[:3] == ["Plaster", "Lime wall", "two coats"]       # no tags to read
    form.set_values("x <script>alert(1)</script> y", "info")
    assert "<script>" in form.text.toPlainText()                                             # shown as the text it is, as the page does


def test_a_link_is_made_from_the_selection_and_only_safe_ones(made):
    panel, app = made
    form = panel.labels.popover.form
    said = []
    form.failed.connect(said.append)
    form.set_values("see this", "info")
    _select_all(form)
    assert form.set_link("example.org/page")
    assert form.source() == '<a href="https://example.org/page">see this</a>'
    for bad in ("javascript:alert(1)", "data:text/html,x", "vbscript:x"):
        form.set_values("see this", "info")
        _select_all(form)
        assert not form.set_link(bad)
        assert form.source() == "see this"
    assert len(said) == 3
    form.set_values("mail me", "info")
    _select_all(form)
    assert form.set_link("me@example.org") and form.source() == '<a href="mailto:me@example.org">mail me</a>'
    _select_all(form)
    assert form.set_link("") and form.source() == "mail me"                                  # empty: the link is taken off


def test_pasted_html_is_detected_converted_and_cleaned(made):
    from PySide6.QtCore import QMimeData
    panel, app = made
    form = panel.labels.popover.form
    notes = []
    form.notice.connect(notes.append)
    form.set_values("", "info")
    page = ('<html><head><style>p{color:red}</style></head><body><!--StartFragment--><h1>Big</h1><p style="color:red">Hello '
            '<span style="font-weight:700">bold</span> <script>alert(1)</script><a href="javascript:x">bad</a> '
            '<a href="https://a.example/p" onclick="x()">good</a></p><img src="https://t.example/p.gif"><!--EndFragment--></body></html>')
    mime = QMimeData()
    mime.setHtml(page)
    mime.setText("Big Hello bold bad good")
    form.text.insertFromMimeData(mime)
    got = form.source()
    assert got == '<h3>Big</h3>Hello <b>bold</b> bad <a href="https://a.example/p">good</a>', got
    assert notes and "<script" not in got and "style" not in got and "t.example" not in got
    assert R.clean_html(got) == got                                                          # nothing is left for the cleaner to change
    form.set_values("", "info")                                                              # HTML written out as plain text: it is HTML all the same
    mime = QMimeData()
    mime.setText('<b>typed</b> and <script>x</script> <i onclick="y">it</i>')
    form.text.insertFromMimeData(mime)
    assert form.source() == "<b>typed</b> and <i>it</i>"
    form.set_values("", "info")
    mime = QMimeData()
    mime.setText("a < b and 3 > 2")                                                          # plain text with a stray «<» stays plain
    form.text.insertFromMimeData(mime)
    assert R.to_plain(form.source()) == "a < b and 3 > 2"        # (stored as a paragraph if the cleaner could take « < b and 3 >» for a tag)


def test_pasting_a_picture_from_the_clipboard(made, qapp):
    from PySide6.QtCore import QMimeData
    panel, app = made
    lc = panel.labels
    click(panel, app)
    mime = QMimeData()
    mime.setImageData(_photo(qapp))
    assert lc.popover.form.text.canInsertFromMimeData(mime)
    lc.popover.form.text.insertFromMimeData(mime)
    lc.popover.accept()
    assert L.get(app.scene, "e1")["images"] and "[img 1]" in L.get(app.scene, "e1")["text"]
    mime2 = QMimeData()
    mime2.setText("plain paste")
    lc.popover.form.text.insertFromMimeData(mime2)
    assert "plain paste" in lc.popover.form.text.toPlainText()


def test_adding_a_picture_is_one_undo_step_and_keeps_the_text_light(made, qapp):
    panel, app = made
    lc = panel.labels
    click(panel, app)
    form = lc.popover.form
    form.set_values("", "info")
    form.text.setPlainText("Wall")
    assert form.add_image(_photo(qapp), "Lime wall")
    n = len(app.history.undo_stack)
    lc.popover.accept()
    assert len(app.history.undo_stack) == n + 1                                    # text and picture together
    a = L.get(app.scene, "e1")
    assert a["text"] == "[img 1]Wall" and len(a["text"]) < 40                      # a marker, not base64
    (im,) = a["images"]
    assert im["alt"] == "Lime wall" and (im["w"], im["h"]) == (480, 320) and im["ref"] in L.media(app.scene)
    assert "base64" not in form.source() and "base64" not in str(P.visit_data(app.scene).get("labels"))   # the visit's data only names the picture
    app.history.undo()
    assert "images" not in L.get(app.scene, "e1") and L.get(app.scene, "e1")["text"] == ""
    app.history.redo()
    assert L.get(app.scene, "e1")["images"][0]["ref"] == im["ref"]                   # the picture is still in the document
    lc.edit_label("e1")
    assert any(f.charFormat().isImageFormat() for f in [lc.popover.form.text.document().begin().begin().fragment()])   # and it is seen in the text
    lc.popover.form.text.setPlainText("Wall")                                         # the picture taken out of the text by hand
    lc.popover.accept()
    assert "images" not in L.get(app.scene, "e1") and L.get(app.scene, "e1")["text"] == "Wall"


def test_the_window_edits_the_description_and_removes_the_picture(made, qapp):
    panel, app = made
    lc = panel.labels
    click(panel, app)
    lc.popover.accept()
    lc.edit_label("e1")
    form = lc.popover.form
    assert form.add_image(_photo(qapp))
    form._alt_changed(1, "Detail")
    lc.popover.accept()
    assert L.get(app.scene, "e1")["images"][0]["alt"] == "Detail"
    lc.edit_label("e1")
    form = lc.popover.form
    assert len(form._rows) == 1
    form._remove_image(1)
    lc.popover.accept()
    assert "images" not in L.get(app.scene, "e1") and L.get(app.scene, "e1")["text"] == ""


def test_a_video_is_a_link_on_a_line_of_its_own(made):
    panel, app = made
    form = panel.labels.popover.form
    said = []
    form.failed.connect(said.append)
    form.set_values("Watch this", "info")
    assert form.insert_video("https://youtu.be/dQw4w9WgXcQ")
    assert form.source() == "Watch this\n[video https://www.youtube.com/watch?v=dQw4w9WgXcQ]\n"[:-1]
    for bad in ("http://youtu.be/dQw4w9WgXcQ", "https://evil.example/watch?v=dQw4w9WgXcQ", "javascript:alert(1)", "https://x.example/page.html"):
        assert not form.insert_video(bad)
    assert len(said) == 4 and form.source().count("[video ") == 1
    assert "▶ YouTube" in form.text.toPlainText()
    for n in range(2, 6):
        form.insert_video(f"https://vimeo.com/{n}")
    assert form.source().count("[video ") == 4                                            # the limit
    fields = R.export_fields(form.source())
    assert fields["html"].count("data-video=") == 4 and "<script" not in fields["html"]


# ---- videos in the text, in the manifest, in the viewer -----------------------------------------------------

@pytest.mark.parametrize("url,kind,ident", [
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=3s", "youtube", "dQw4w9WgXcQ"), ("https://youtu.be/dQw4w9WgXcQ", "youtube", "dQw4w9WgXcQ"),
    ("https://m.youtube.com/embed/dQw4w9WgXcQ", "youtube", "dQw4w9WgXcQ"), ("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ", "youtube", "dQw4w9WgXcQ"),
    ("https://youtube.com/shorts/dQw4w9WgXcQ", "youtube", "dQw4w9WgXcQ"),
    ("https://vimeo.com/76979871", "vimeo", "76979871"), ("https://player.vimeo.com/video/76979871?h=abc", "vimeo", "76979871"),
    ("https://cdn.example.org/a/b.MP4", "file", ""), ("https://example.org/clip.webm?x=1", "file", "")])
def test_which_video_addresses_pass(url, kind, ident):
    from visita_virtual import videos
    info = videos.parse(url)
    assert info and info["kind"] == kind and info["id"] == ident


@pytest.mark.parametrize("url", [
    "http://youtu.be/dQw4w9WgXcQ", "https://youtu.be/short", "https://youtube.com.evil.example/watch?v=dQw4w9WgXcQ", "https://evil.example/watch?v=dQw4w9WgXcQ",
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ\"onload=x", "https://user:pw@youtu.be/dQw4w9WgXcQ", "https://youtu.be:8443/dQw4w9WgXcQ",
    "javascript:alert(1)", "data:video/mp4;base64,AAAA", "file:///c:/a.mp4", "//youtu.be/dQw4w9WgXcQ", "https://vimeo.com/abc", "https://vimeo.com/1/2",
    "https://example.org/page.html", "https://example.org/a.mp4.exe", "https://localhost/a.mp4", "", "https://youtu.be/dQw4w9WgXcQ<b>",
    "https://example.org/a b.mp4", "https://example.org/" + "a" * 700 + ".mp4"])
def test_which_video_addresses_do_not_pass(url):
    from visita_virtual import videos
    assert videos.parse(url) is None


def test_a_video_marker_becomes_a_link_that_says_what_it_is_and_nothing_else_does():
    f = R.export_fields("Look [video https://youtu.be/dQw4w9WgXcQ]")
    assert f["html"] == 'Look <a href="https://www.youtube.com/watch?v=dQw4w9WgXcQ" data-video="youtube">▶ YouTube</a>'
    assert f["text"] == "Look ▶ YouTube"
    assert R.clean_html(f["html"]) == f["html"]                                             # idempotent
    bad = R.export_fields("[video https://evil.example/x] [video javascript:alert(1)]")
    assert "data-video" not in bad.get("html", "") and "[video https://evil.example/x]" in bad["text"]
    # a hand-written link cannot claim to be a video it is not, or point where a video may not
    assert 'data-video' not in R.clean_html('<a href="https://evil.example/x" data-video="youtube">x</a>')
    assert 'data-video' not in R.clean_html('<a href="https://vimeo.com/123" data-video="youtube">x</a>')
    assert 'data-video="vimeo"' in R.clean_html('<a href="https://vimeo.com/123" data-video="vimeo" onclick="x">x</a>')
    assert 'onclick' not in R.clean_html('<a href="https://vimeo.com/123" data-video="vimeo" onclick="x">x</a>')


def _man_html(html):
    return {"title": "t", "lang": "en", "points": [{"id": "a", "tags": [{"yaw": 0, "pitch": 0, "text": "t", "html": html}]}]}


def test_the_manifest_checks_video_links_with_stable_codes():
    ok = '<a href="https://www.youtube.com/watch?v=dQw4w9WgXcQ" data-video="youtube">▶ YouTube</a>'
    assert validate_manifest(_man_html(ok)) == []
    assert validate_manifest(_man_html('<a href="https://cdn.example.org/a.mp4" data-video="file">v</a>')) == []
    for bad in ('<a href="https://evil.example/v" data-video="youtube">x</a>', '<a href="http://youtu.be/dQw4w9WgXcQ" data-video="youtube">x</a>',
                '<a href="https://vimeo.com/12" data-video="youtube">x</a>', '<a href="javascript:x" data-video="file">x</a>',
                '<a data-video="file">x</a>', '<a href="https://example.org/a.html" data-video="file">x</a>'):
        assert [i["code"] for i in validate_manifest(_man_html(bad))] == ["video_invalid"], bad
    many = ok * 5
    assert "video_too_many" in [i["code"] for i in validate_manifest(_man_html(many))]
    assert validate_manifest(_man_html('<a href="https://example.org/">a link, not a video</a>')) == []


def test_a_video_goes_from_the_label_to_the_manifest(made, tmp_path):
    panel, app = made
    for x in (2, 6):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "Tour [video https://youtu.be/dQw4w9WgXcQ]", "info")
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    manifest = next(c for c in calls.log if c[0] == "html")[1]
    tags = [t for p in manifest["points"] for t in p["tags"]]
    assert tags and all('data-video="youtube"' in t["html"] and "dQw4w9WgXcQ" in t["html"] for t in tags)
    assert validate_manifest(manifest) == []


def test_pasted_html_sanitiser():
    s = R.sanitize_pasted
    assert s("plain <1") == "plain <1" and s("") == ""
    assert s("<div>a</div><div>b</div>") == "a<br>b"
    assert s("<p>one</p><p>two</p>") == "<p>one</p><p>two</p>"
    assert s('<b style="font-weight:normal">not bold</b> <strong>bold</strong> <em>it</em>') == "not bold <b>bold</b> <i>it</i>"
    assert s("<h2>A</h2><h5>B</h5>") == "<h3>A</h3><h4>B</h4>"
    assert s('<span style="font-style: italic; text-decoration: underline">x</span>') == "<i><u>x</u></i>" or s(
        '<span style="font-style: italic; text-decoration: underline">x</span>') == "<u><i>x</i></u>"
    assert s("<script>alert(1)</script><style>b{}</style>text<iframe src=x>in</iframe>") == "text"
    assert s('<a href="javascript:x()">j</a><a href="https://ok.example">k</a>') == 'j<a href="https://ok.example">k</a>'
    assert s('<img src="data:image/png;base64,AAAA">t') == "t"
    for hostile in HOSTILE:
        cleaned = R.clean_html(s(hostile))
        for live in ("<script", "<iframe", "<svg", "<style", "<object", "javascript:"):
            assert live not in cleaned.lower(), (hostile, cleaned)
        assert not re.search(r"<[a-z][^>]*\son\w+\s*=", cleaned, re.I), (hostile, cleaned)


# ---- the viewer ----------------------------------------------------------------------------------------------
