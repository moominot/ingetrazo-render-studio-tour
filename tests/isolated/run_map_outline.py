import importlib, os, sys
from pathlib import Path
repo = Path(os.environ["VISITA_REPO"]); sys.path[:0] = [str(repo / "tests")]
import house_model as H
PK = "ingetrazo_plugin_visita_virtual"
P = importlib.import_module(PK + ".points"); M = importlib.import_module(PK + ".mapa")
lines = []; say = lambda *a: lines.append(" ".join(str(x) for x in a))
scene = app.scene; H.build_house(scene); scene.version += 1
VisitPanel = importlib.import_module(PK + ".panel").VisitPanel
panel = VisitPanel(app); panel.deferred = False
hist = panel.history
P.make_map(hist, scene, app.viewport.camera)
view = P.map_views(scene)[0]
out = Path(os.environ["MAP_OUT"]); out.mkdir(parents=True, exist_ok=True)
J = importlib.import_module(PK + ".blender.jobs"); _ol = J.outline_layer
for name, style in (("plain", {"mode": "none", "width": 0.0}), ("outline", {"mode": "none", "width": 2.0, "color": [0.0, 0.0, 0.0]}), ("nolines", {"mode": "none", "width": 2.0, "color": [0.0, 0.0, 0.0]})):
    def _keep(*a, **k):
        r = _ol(*a, **k)
        import shutil
        if r: shutil.copyfile(r, out / "lines.png")
        return r
    J.outline_layer = (lambda *a, **k: None) if name == "nolines" else _ol
    view.extras = dict(view.extras, render_studio={"version": 1, "look": "clear", "quality": 0, "style": style})
    M.render_map(app, view.name, [], out / f"{name}.jpg", width=900)
    say(name, (out / f"{name}.jpg").stat().st_size)
open(os.environ["VISITA_PROBE_SUMMARY"] + ".log", "w").write("\n".join(lines))
say("DONE")
