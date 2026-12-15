"""The edit window of a label inside a real (isolated) IngeTrazo: an ordinary top-level window, the buttons of the other dialogs."""
import importlib
import os
import sys
from pathlib import Path

repo = Path(os.environ["VISITA_REPO"])
sys.path[:0] = [str(repo / "tests")]
out = Path(os.environ["VISITA_PROBE_SUMMARY"]).parent / "label_out"
out.mkdir(parents=True, exist_ok=True)
import house_model as H
from PySide6.QtCore import Qt

PK = "ingetrazo_plugin_visita_virtual"
L = importlib.import_module(PK + ".labels")
VisitPanel = importlib.import_module(PK + ".panel").VisitPanel
dialogs = importlib.import_module(PK + ".dialogs")
lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))      # noqa: E731
scene = app.scene
H.build_house(scene)
scene.version += 1
panel = VisitPanel(app)
panel.deferred = False
lid = L.add_label(panel.history, scene, (1.0, 2.0, 1.0), (0, -1, 0), "<h3>Lime plaster</h3>Three <b>coats</b>\n[video https://youtu.be/dQw4w9WgXcQ]", "material")
win = panel.labels.popover
panel.labels.edit_label(lid)
win.resize(460, 420)
flags = win.windowFlags()
say("window type:", int(flags & Qt.WindowType_Mask), "== Qt.Dialog", int(Qt.Dialog), "isWindow", win.isWindow(), "modal", win.isModal())
say("close hint:", bool(flags & Qt.WindowCloseButtonHint), "same flags as PointDialog:", int(flags) == int(dialogs.ZoneDialog(panel, type("F", (), {"name": "z", "color": "#e8742a"})()).windowFlags()))
say("frameless/tool/popup/ontop:", [bool(flags & f) for f in (Qt.FramelessWindowHint, Qt.WindowStaysOnTopHint)], "tool" if (flags & Qt.WindowType_Mask) == Qt.Tool else "not tool")
say("done button:", type(win.ok_button).__name__, win.ok_button.text(), "icon", not win.ok_button.icon().isNull(), "same class as OK of PointDialog:",
    type(dialogs._buttons(win).button(dialogs.QDialogButtonBox.Ok)).__name__)
win.grab().save(str(out / "label-window.png"))
dlg = dialogs.ZoneDialog(panel, type("F", (), {"name": "Zone", "color": "#e8742a"})())
dlg.grab().save(str(out / "zone-dialog.png"))
RESULT = "\n".join(lines)
