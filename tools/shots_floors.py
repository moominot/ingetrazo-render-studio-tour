# SPDX-License-Identifier: GPL-3.0-or-later
"""Pictures of the panel at the real tray width (240 px) with two floors, maps and links, light and dark, and of the progress
window. Off screen, against a bare application (no IngeTrazo window).

    INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python tools/shots_floors.py <folder>
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(ROOT), str(ROOT / "tests")]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
app.setStyle("Fusion")

from fakes import FakeApp, make_deps  # noqa: E402
from visita_virtual import panel as vv_panel, points as P, texts  # noqa: E402
from visita_virtual.progress import GenerateDialog  # noqa: E402


def palette(dark: bool) -> QPalette:
    p = QPalette()
    if dark:
        for role, c in ((QPalette.Window, "#2b2d30"), (QPalette.Base, "#232427"), (QPalette.WindowText, "#e6e6e6"),
                        (QPalette.Text, "#e6e6e6"), (QPalette.Button, "#3a3c40"), (QPalette.ButtonText, "#e6e6e6"),
                        (QPalette.Mid, "#8a8d91"), (QPalette.ToolTipBase, "#3a3c40"), (QPalette.ToolTipText, "#e6e6e6")):
            p.setColor(role, QColor(c))
    return p


def build(dark: bool):
    texts.LANGUAGE = lambda: "ca"
    app.setPalette(palette(dark))
    fa = FakeApp()
    deps, _ = make_deps()
    panel = vv_panel.VisitPanel(fa, deps=deps, deferred=False)
    panel.settings.save = lambda: None
    cam = fa.viewport.camera
    a, b = P.add_floor(fa.history, fa.scene, "Planta baixa"), P.add_floor(fa.history, fa.scene, "Primera planta")
    for n, (x, y, z, f) in enumerate([(1, 1, 0, a), (4, 2, 0, a), (7, 2, 0, a), (2, 5, 3, b), (6, 5, 3, b)]):
        P.add_point(fa.history, fa.scene, cam, (x, y, z), None, alt=1.6, name=["Entrada", "Menjador", "Cuina", "Dormitori", "Bany"][n], floor=f)
    m1 = P.make_map(fa.history, fa.scene, cam, floor=a)
    m2 = P.make_map(fa.history, fa.scene, cam, floor=b, name="Isomètrica translúcida")
    P.set_map_points(fa.history, fa.scene, m2, everyone=True)
    views = P.point_views(fa.scene)
    P.set_point(fa.history, fa.scene, views[0], links_manual=[P.data_of(views[1])["id"]], links_excluded=[P.data_of(views[4])["id"]])
    panel.refresh()
    panel._floor = a
    panel.list.setCurrentRow(1)
    panel.resize(240, 3000)
    panel.setAttribute(Qt.WA_DontShowOnScreen, True)
    panel.show()
    for _ in range(5):
        app.processEvents()
    return panel


for dark in (False, True):
    panel = build(dark)
    tag = "fosc" if dark else "clar"
    page = panel.scroll.widget()
    h = page.sizeHint().height()
    panel.resize(240, min(3000, h + 120))
    app.processEvents()
    for name, card in (("punts", panel.points_card), ("plantes", panel.floors_card), ("mapes", panel.map_card)):
        card.grab().save(str(out / f"{name}-{tag}.png"))
    panel.grab().save(str(out / f"tauler-{tag}.png"))
    # every button is visible and has an icon that draws
    for b in (panel.up_btn, panel.down_btn, panel.floor_add, panel.floor_remove, panel.map_make, panel.map_show, panel.map_all,
              panel.map_own, panel.look, panel.move, panel.remove):
        assert b.isVisible() and b.width() > 20 and not b.icon().isNull(), b.text()
    assert panel.scroll.widget().width() <= 240
    d = GenerateDialog(None)
    d.update_to(0.42, "Panorama 3 de 8: Menjador")
    d.grab().save(str(out / f"modal-{tag}.png"))
    d.finish()
print("ok", out)
