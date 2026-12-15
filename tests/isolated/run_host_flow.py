import importlib, os, sys, time
from pathlib import Path
repo = Path(os.environ["VISITA_REPO"])
sys.path[:0] = [str(repo / "tests")]
import house_model as H
PK = "ingetrazo_plugin_visita_virtual"
P = importlib.import_module(PK + ".points")
VisitPanel = importlib.import_module(PK + ".panel").VisitPanel
assert "visita_virtual" not in sys.modules
lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))
scene = app.scene
H.build_house(scene); scene.version += 1
panel = VisitPanel(app); panel.deferred = False; panel.resize(240, 900)
eyes = list(H.EYES.items())
for pid, eye in eyes[:2]:
    panel._tool_add(app.viewport, (eye[0], eye[1], eye[2] - 1.6), None)
ids = [P.data_of(v)["id"] for v in P.point_views(scene)]
rs = panel._studio_panel()
say("RS panel:", type(rs).__module__, "host_api_version:", getattr(rs, "host_api_version", None))
panel.tree.select_node("point", ids[0])
view = P.point_views(scene)[0]
state = dict(view.camera_state())
n = len(panel.history.undo_stack)
try:
    panel.preview_btn.click()
except Exception as e:
    say("click raised:", repr(e))
s = panel._session
say("session:", type(s).__name__ if s else None, "alive:", getattr(s, "alive", None), "message:", panel.message.text()[:120])
if s is not None:
    say("window host buttons:", [a.label for a in s.spec.actions], "navigation:", s.navigation, "dirty:", s.dirty)
    ctx = s.context()
    ha = importlib.import_module("ingetrazo_plugin_render_studio.host_api")
    say("sig opened:", ha.camera_signature(s.opened_camera))
    say("sig now   :", ha.camera_signature(s.panel.render_camera()))
    live = s.panel._live
    say("follow:", getattr(live, "follow_camera", None), "frozen:", getattr(live, "frozen_camera", None) is not None, "visible:", s.window.isVisible())
    say("ctx camera_changed:", ctx.camera_changed, "settings keys:", sorted(ctx.settings())[:6])
    ok = s.save()
    say("save ->", ok, "alive:", s.alive, "undo steps:", len(panel.history.undo_stack) - n,
        "eye kept:", view.camera_state() == state, "state diff:", {k:(state[k],view.camera_state()[k]) for k in state if state[k]!=view.camera_state()[k]}, "360:", (view.extras.get("render_studio") or {}).get("output", {}).get("projection"))
    say("session cleared:", panel._session is None)
    # reopen, then change point: no changes -> closes silently
    panel.preview_btn.click()
    s2 = panel._session
    panel.tree.select_node("point", ids[1])
    say("moved to another point: closed", s2 is not None and not s2.alive, "selected:", panel.current_id() == ids[1])
RESULT = "\n".join(lines)
