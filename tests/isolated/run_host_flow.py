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
    shown = []
    from PySide6.QtWidgets import QDockWidget as _QD
    _dock = _QD(); _dock.setWidget(panel)             # (as the program holds it)
    _orig = app.show_panel
    app.show_panel = lambda d, *a, **k: (shown.append(d), _orig(d, *a, **k))[1]
    ok = s.save()
    from PySide6.QtWidgets import QApplication as _QA
    for _ in range(10): _QA.processEvents()
    say("Visita panel shown after saving:", len(shown) == 1 and shown[0] is _dock)
    say("save ->", ok, "alive:", s.alive, "undo steps:", len(panel.history.undo_stack) - n,
        "eye kept:", view.camera_state() == state, "state diff:", {k:(state[k],view.camera_state()[k]) for k in state if state[k]!=view.camera_state()[k]}, "360:", (view.extras.get("render_studio") or {}).get("output", {}).get("projection"))
    say("session cleared:", panel._session is None)
    # reopen, then change point: no changes -> closes silently
    panel.preview_btn.click()
    s2 = panel._session
    panel.tree.select_node("point", ids[1])
    say("moved to another point: closed", s2 is not None and not s2.alive, "selected:", panel.current_id() == ids[1])
# the button follows the selection: a point or a zone with a map; nothing else
panel.tree.setCurrentItem(None); panel._enable()
say("button with nothing selected enabled:", panel.preview_btn.isEnabled())
P.make_map(panel.history, scene, app.viewport.camera)
panel.refresh()
zid = next((z for k, z in [panel._sel()] if k == "zone"), None)
zone_items = [it for it in panel.tree.findItems("", __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.MatchContains | __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.MatchRecursive) if panel.tree.kind_of(it) == "zone"]
say("zones:", len(zone_items), "maps:", len(P.map_views(scene)))
if zone_items:
    panel.tree.setCurrentItem(zone_items[0]); panel._enable()
    zid = panel.tree.id_of(zone_items[0])
    mv = P.map_view(scene, zid or "")
    say("zone selected, has map:", mv is not None, "button enabled:", panel.preview_btn.isEnabled())
    if mv is not None:
        before_cam = dict(mv.camera_state()); n2 = len(panel.history.undo_stack)
        panel.preview_btn.click()
        s3 = panel._session
        say("map session:", s3 is not None and s3.alive, "title:", s3.spec.title if s3 else None, "button:", [a.label for a in s3.spec.actions] if s3 else None)
        if s3 is not None:
            ok3 = s3.save()
            say("map save ->", ok3, "alive:", s3.alive, "undo steps:", len(panel.history.undo_stack) - n2,
                "camera kept:", mv.camera_state() == before_cam, "still parallel:", mv.perspective is False, "not 360:", (mv.extras.get("render_studio") or {}).get("output", {}).get("projection") != "360")
RESULT = "\n".join(lines)
