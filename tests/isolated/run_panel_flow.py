# Runs INSIDE an isolated IngeTrazo (launch.py): the whole flow through the real panel, without fakes: 3 points, map scene, Generate -> one HTML.
import os, sys, time, json
from pathlib import Path
repo = Path(os.environ["VISITA_REPO"])
sys.path[:0] = [str(repo), str(repo / "tests")]
out = Path(os.environ["VISITA_PROBE_SUMMARY"]).parent / "visita_out"
out.mkdir(parents=True, exist_ok=True)
import house_model as H
from PySide6.QtGui import QVector3D as V
from visita_virtual import points as P, flow, model
from visita_virtual.panel import VisitPanel
from visita_virtual.blender import jobs
lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))
rs = jobs.find_render_studio()
say("render studio:", getattr(rs, "__name__", None), getattr(rs, "__version__", None))
scene = app.scene
H.build_house(scene); scene.version += 1
panel = VisitPanel(app)
panel.deferred = False
cam = app.viewport.camera
for pid, eye in H.EYES.items():
    base = (eye[0], eye[1], eye[2] - 1.6)
    view = P.add_point(panel.history, scene, cam, base, None, alt=1.6, name=H.NAMES[pid])
    say("add_point", H.NAMES[pid], "->", getattr(view, "name", None), "folder", getattr(view, "folder", None))
panel.refresh() if hasattr(panel, "refresh") else None
mv = P.make_map(panel.history, scene, cam, alt=1.6)
say("map scene:", getattr(mv, "name", None))
say("folders:", list(scene.scene_folders), "| scenes:", [(v.name, v.folder) for v in scene.saved_views])
P.set_visit(panel.history, scene, title="Casa de prova", subtitle="E2E aillat", size=1024, theme="clar", file_name="visita.html")
panel.settings.out_dir = str(out); panel.settings.quality = 85
t0 = time.monotonic()
panel.generate_clicked()
say(f"generate_clicked: {time.monotonic()-t0:.1f} s")
say("message:", panel.message.text())
html = panel._last_html
say("html:", html, (Path(html).stat().st_size/1e6 if html else None), "MB")
RESULT = "\n".join(lines)
