"""Labels with several lines and a little HTML: the white list, the manifest fields, the editor (form and popover), the undo steps,
and that putting a label on a big model does not make anyone wait."""
import json
import time

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QVector3D as V

import house_model as H
from fakes import FakeApp, make_deps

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


def test_a_click_opens_the_popover_and_writing_there_is_one_undo_step_each(made):
    panel, app = made
    lc = panel.labels
    click(panel, app)
    assert lc.popover.isVisible() and lc.popover.label_id == "e1"
    n = len(app.history.undo_stack)
    form = lc.popover.form
    form.text.setPlainText("<b>Lime</b> plaster\nthree coats")
    lc.popover.finish()
    assert not lc.popover.isVisible()
    a = L.get(app.scene, "e1")
    assert a["text"] == "<b>Lime</b> plaster\nthree coats" and len(app.history.undo_stack) == n + 1
    assert lc.text.toPlainText() == a["text"] and lc.list.item(0).text().startswith("Lime plaster")     # the card follows
    click(panel, app)
    lc.popover.form.icon_box.setCurrentIndex(lc.popover.form.icon_box.findData("door"))
    lc.popover.form.icon_box.activated.emit(lc.popover.form.icon_box.currentIndex())
    assert L.get(app.scene, "e2")["icon"] == "door"
    app.history.undo()
    assert L.get(app.scene, "e2")["icon"] == "info"
    app.history.undo()                                   # the second label's own creation
    app.history.undo()                                   # the text of the first
    assert L.get(app.scene, "e1")["text"] == ""


def test_the_list_changes_text_and_icon_any_time_with_undo(made):
    panel, app = made
    lc = panel.labels
    click(panel, app)
    lc.popover.finish()
    n = len(app.history.undo_stack)
    lc.text.setPlainText("one\ntwo")
    lc.text.committed.emit()
    lc.icon_box.setCurrentIndex(lc.icon_box.findData("plant"))
    lc.icon_box.activated.emit(lc.icon_box.currentIndex())
    assert len(app.history.undo_stack) == n + 2
    assert (L.get(app.scene, "e1")["text"], L.get(app.scene, "e1")["icon"]) == ("one\ntwo", "plant")
    assert lc.list.item(0).text() == "one"                # a row is one line
    app.history.undo()
    assert L.get(app.scene, "e1")["icon"] == "info" and L.get(app.scene, "e1")["text"] == "one\ntwo"
    lc.text.committed.emit()                              # nothing changed: no step
    assert len(app.history.undo_stack) == n + 1


def test_formatting_buttons_preview_and_the_icons_are_seen(made):
    panel, app = made
    form = panel.labels.form
    form.set_editable(True)                               # (no label is selected here)
    form.text.setPlainText("hello")
    c = form.text.textCursor()
    c.select(c.SelectionType.Document)
    form.text.setTextCursor(c)
    form.format_buttons[0].click()                        # bold
    assert form.text.toPlainText() == "<b>hello</b>"
    form.format_buttons[3].click()                        # list
    assert "<ul>" in form.text.toPlainText()
    form.text.setPlainText("x <b>y</b> <script>z</script>")
    assert not form.preview.isHidden()
    assert "&lt;script&gt;" in R.clean_html(form.text.toPlainText()) and "y" in form.preview.toPlainText()
    form.text.setPlainText("just one line")
    assert form.preview.isHidden()
    from PySide6.QtCore import QSize
    for i in range(form.icon_box.count()):                # every icon draws something (not just a name)
        img = form.icon_box.itemIcon(i).pixmap(QSize(20, 20)).toImage()
        assert any(img.pixelColor(x, y).alpha() > 0 for x in range(img.width()) for y in range(img.height())), i
    assert form.icon_box.iconSize().width() >= 20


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
