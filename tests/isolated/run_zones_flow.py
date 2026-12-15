import importlib
import os
import re
import sys
import time
from pathlib import Path

repo = Path(os.environ["VISITA_REPO"])
sys.path[:0] = [str(repo / "tests")]          # NOT the repo: the extension is loaded as IngeTrazo loads it
out = Path(os.environ["VISITA_PROBE_SUMMARY"]).parent / "zones_out"
out.mkdir(parents=True, exist_ok=True)
import house_model as H

PK = "ingetrazo_plugin_visita_virtual"
P = importlib.import_module(PK + ".points")
L = importlib.import_module(PK + ".labels")
flow = importlib.import_module(PK + ".flow")
VisitPanel = importlib.import_module(PK + ".panel").VisitPanel
dialogs = importlib.import_module(PK + ".dialogs")
assert "visita_virtual" not in sys.modules
lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))      # noqa: E731
scene = app.scene
H.build_house(scene)
scene.version += 1
panel = VisitPanel(app)
panel.deferred = False
panel.resize(240, 900)
cam = app.viewport.camera


def rows():
    t = panel.tree
    return [(t.kind_of(z), t.id_of(z), z.text(0), [c.text(0) for c in (z.child(k) for k in range(z.childCount()))])
            for z in t.zone_items()]


# two zones, the three points added with the tool in the zone that is selected
panel.add_floor()
a = panel._floor
panel.add_floor()
b = panel._floor
say("zones:", a, b, "->", [f.name for f in P.floors(scene)])
eyes = list(H.EYES.items())
for zone, (pid, eye) in ((a, eyes[0]), (a, eyes[1]), (b, eyes[2])):
    panel.tree.select_node("zone", zone)
    panel._tool_add(app.viewport, (eye[0], eye[1], eye[2] - 1.6), None)
    v = P.point_views(scene)[-1]
    panel.apply_point(v, dict(name=H.NAMES[pid]))
say("tree:", rows())
# drag: the third point to the first zone, between the two; then zone 2 (now empty) above zone 1
ids = [P.data_of(v)["id"] for v in P.point_views(scene)]
panel._dropped("point", ids[2], a, 1)
say("after dropping the 3rd point into zone 1 at place 1:", rows())
n = len(panel.history.undo_stack)
panel._dropped("zone", b, "", 0)
say("after dropping zone 2 above zone 1:", [f.name for f in P.floors(scene)], "undo steps:", len(panel.history.undo_stack) - n)
# and back: the third point to zone 2, zone 1 first again (so each zone has points and the maps differ)
panel._dropped("point", ids[2], b, -1)
panel._dropped("zone", a, "", 0)
say("restored:", rows())
# the map buttons: an isometric map for each zone, and the first one also shows the point of the other zone
panel.make_zone_map(a)
panel.make_zone_map(b)
panel.tree.select_node("zone", a)
panel.toggle_point_on_map(ids[2])
say("maps:", [(v.name, P.floor_of(v), P.map_point_ids(scene, v)) for v in P.map_views(scene)])
say("scenes:", [(v.name, v.folder) for v in scene.saved_views])
# labels: two in front of the first point, one far away; the tree hangs them under the points that see them
e0 = eyes[0][1]
for k, (text, dx) in enumerate((("Revoc de calc", 1.8), ("Finestra", -1.8), ("Lluny", 80.0))):
    L.add_label(panel.history, scene, (e0[0] + dx, e0[1], e0[2] - 0.5), None, text, "info")
panel._done()
panel.labels.count()
from fakes import label_rows
say("label rows:", [(i, t) for _k, i, t in label_rows(panel)])
say("unseen group:", [panel.tree.id_of(t) or t.text(0) for t in panel.tree.top_items() if panel.tree.kind_of(t) == "unseen"])
n = len(panel.history.undo_stack)
first = next((i for _k, i, t in label_rows(panel) if t == "Finestra"), None)
if first:
    panel._map_clicked(panel.tree.item_for("label", first), None)
    say("eye click ->", [(a["id"], L.is_visible(a)) for a in L.labels(scene)], "undo steps:", len(panel.history.undo_stack) - n)
# one edit window for a point, as one undo step
v = P.point_views(scene)[0]
dlg = dialogs.PointDialog(panel, v)
dlg.text_edit.setPlainText("Entrada de la casa")
dlg.eye_box.setValue(1.5)
panel.apply_point(v, dlg.values())
P.set_visit(panel.history, scene, title="Casa de prova", subtitle="Zones", size=1024, theme="clar", file_name="visita.html")
panel.settings.out_dir = str(out)
panel.settings.quality = 85
panel.grab().save(str(out / "panel.png"))
t0 = time.monotonic()
panel.generate_clicked()
say(f"generate_clicked: {time.monotonic() - t0:.1f} s")
say("message:", re.sub(r"<[^>]+>", "", panel.message.text()))
html = panel._last_html
say("html:", html, (Path(html).stat().st_size / 1e6 if html else None), "MB")
if html:
    txt = Path(html).read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'"floors":\s*\[(.*?)\]', txt)
    say("floors in the page:", m.group(1)[:300] if m else None)
    m = re.search(r'"maps":\s*\[(.*?)\]', txt)
    say("maps in the page:", m.group(1)[:300] if m else None)
RESULT = "\n".join(lines)
