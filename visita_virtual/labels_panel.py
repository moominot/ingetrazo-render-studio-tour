# SPDX-License-Identifier: GPL-3.0-or-later
"""The labels of the panel, without a card of their own: they hang in the tree under every point that sees them (the panel shows
them; this controller works out who sees what, keeps the tool that adds them, the little editor by the click, the marks in the 3D
view and the actions on one label). The data and the projection are in :mod:`labels`."""
from __future__ import annotations

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QColor, QVector3D

from . import icons, labels as L, points as P, rich_text as R
from .label_editor import ICON_NAMES, LabelForm, LabelWindow  # noqa: F401 (ICON_NAMES: kept importable from here)
from .label_tool import AddLabelTool
from .texts import tr

_WARN = "#d9731f"
#: Above this many triangles the panel does not work out who sees what while you edit (the export does).
MAX_LIVE_TRIS = 600_000


class LabelsCard(QObject):
    """Built by the panel (``panel.labels``). ``add`` is the toolbar's button that switches the tool on."""

    def __init__(self, panel) -> None:
        super().__init__(panel)
        self.panel = panel
        self.index = L.SeenIndex(MAX_LIVE_TRIS)   # who sees what: worked out in slices, never all at once
        self._counted = False
        P.add_adopter(self.index.adopt)          # an edit of the visit (a point's name, text, links…) leaves the model alone
        self._signature = None
        self._timer = QTimer(self)               # a moment after the last change the work starts, a few ms at a time
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._tick)
        self._window = None                     # the edit window is made when first needed: it hangs from the program's window then
        self.tool = AddLabelTool(self._tool_add, self._tool_state, self.stop_tool, self._tool_miss)
        self.add = panel._tool_button("add_label", tr(
            "Click the model where you want to say something: a material, a door, an explanation. It is placed in the "
            "model, so it shows in every panorama that sees it."), checkable=True)
        self.add.clicked.connect(lambda on: self.start_tool() if on else self.stop_tool())
        self._install_overlay()

    # ---- helpers -------------------------------------------------------------------------
    @property
    def popover(self) -> LabelWindow:
        """The one (modal) window where a label is edited."""
        if self._window is None:
            self._window = LabelWindow(self._popover_edit, self._popover_closed, parent=self.panel.window() or self.panel)
            self._window.form.media_source = lambda: L.media(self.scene)
            self._window.form.views_source = self._views
            self._window.form.failed.connect(lambda m: self.panel.say(m, warn=True))
            self._window.form.notice.connect(lambda m: self.panel.say(m))
        return self._window

    def _views(self) -> list:
        """``[(zone name, [(point id, name)])]``: where a label's button can take to."""
        pts, zones = P.points(self.scene), P.floors(self.scene)
        known = {z.id for z in zones}
        out = [(z.name, [(p.id, p.name) for p in pts if p.floor == z.id]) for z in zones]
        return out + [(tr("No zone"), [(p.id, p.name) for p in pts if p.floor not in known])]

    @property
    def scene(self):
        return self.panel.scene

    def current_id(self):
        """The label selected in the tree (``None``: what is selected is not a label)."""
        kind, ident = self.panel._sel()
        return ident.split("|", 1)[1] if kind == "label" and "|" in ident else None

    def _all(self) -> list:
        return L.labels(self.scene)

    @property
    def counted(self) -> bool:
        """Is who-sees-what up to date (not being worked out again)?"""
        return self._counted

    def seen_by(self) -> dict:
        """``{point id: [label ids]}`` as last worked out (kept while it is worked out again: the tree does not blink)."""
        out: dict = {}
        for lid, pids in self.index.seen.items():
            for pid in pids:
                out.setdefault(pid, []).append(lid)
        return out

    def unseen(self) -> list:
        """The ids of the labels no point sees (only said when the count is up to date)."""
        if not self._counted:
            return []
        return [a["id"] for a in self._all() if a["id"] in self.index.seen and not self.index.seen[a["id"]]]   # (a new one is not known yet)

    # ---- showing the document ---------------------------------------------------------------
    def refresh(self) -> None:
        """Called by the panel after it shows the document: the count starts again when the labels, the points or the model changed."""
        items = self._all()
        sig = (tuple((a["id"], tuple(a["pos"]), tuple(a["normal"] or ())) for a in items),
               tuple((p.id, tuple(round(c, 3) for c in p.eye)) for p in P.points(self.scene)),
               getattr(self.scene, "version", 0))
        self.enable()
        if sig != self._signature and (items or self.panel.app.viewport.active_tool is self.tool):
            self._signature = sig
            self._schedule(items)          # who sees what is worked out a moment after the last change
        elif not items:
            self._signature = sig
            self.index.seen = {}
            self._counted = False

    def enable(self) -> None:
        self.add.setEnabled(self.panel._worker is None)

    def _schedule(self, items=None) -> None:
        """Ask for the count again (what the labels, the points or the document are now) and start it a moment later."""
        items = self._all() if items is None else items
        self._counted = False
        self.index.want(self.scene, items, P.points(self.scene))
        self._timer.start()

    def _tick(self) -> None:
        """A slice of the work (about 10 ms), then the interface gets its turn; the next slice follows at once."""
        try:
            more = self.index.step(0.010)
        except Exception:  # noqa: BLE001 - the count is a courtesy; the export does it again
            more = False
            self.index.too_big = True
        if more:
            self._timer.start(1)
            return
        self._counted = self.index.ready and not self.index.too_big
        if self._counted:
            self.panel.refresh()              # the labels hang under the points that see them
            self.panel.app.viewport.update()

    def count(self) -> None:
        """The whole count now (for the tests and for callers that can wait; the panel itself uses the slices)."""
        self._timer.stop()
        self.index.want(self.scene, self._all(), P.points(self.scene))
        while self.index.step(1e9):
            pass
        self._counted = self.index.ready and not self.index.too_big
        if self._counted:
            self.panel.refresh()
            self.panel.app.viewport.update()

    # ---- editing -------------------------------------------------------------------------
    def _store(self, lid, text=None, icon=None, images=None) -> bool:
        v0 = getattr(self.scene, "version", 0)
        if not L.set_label(self.panel.history, self.scene, lid, text=text, icon=icon, images=images):
            return False
        self.index.adopt(self.scene, v0)       # the model is the same: its triangles stay
        if self._window is not None and self._window.isVisible() and self._window.label_id == lid and images is not None:
            self.popover.form.adopt_images((L.get(self.scene, lid) or {}).get("images"))
        self.panel._done()
        return True

    def flush(self) -> None:
        if self._window is not None and self._window.isVisible():
            self._window.accept()

    def _popover_edit(self, lid, text, icon, images=None) -> None:
        self._store(lid, text, icon, images)

    def _popover_closed(self) -> None:
        vp = self.panel.app.viewport
        try:
            vp.setFocus()
        except Exception:  # noqa: BLE001
            pass

    def edit_label(self, lid=None) -> None:
        """The edit window of a label: the same one that opens when the label is made. Every change is ONE undo step."""
        lid = lid or self.current_id()
        a = L.get(self.scene, lid) if lid else None
        if a is None:
            return
        self.popover.open_for(lid, a["text"], a["icon"], None, a.get("images") or ())

    def toggle_visible(self, lid: str) -> bool:
        """The eye of a label: shown or hidden (ONE undo step). A hidden label has no mark in the 3D view and is not in the page."""
        a = L.get(self.scene, lid)
        v0 = getattr(self.scene, "version", 0)
        if a is None or not L.set_visible(self.panel.history, self.scene, lid, not L.is_visible(a)):
            return False
        self.index.adopt(self.scene, v0)
        self.panel._done()
        return True

    def show_label(self, lid=None) -> None:
        lid = lid or self.current_id()
        a = L.get(self.scene, lid) if lid else None
        if a is None:
            return
        cam = self.panel.app.viewport.camera
        cam.target = QVector3D(*a["pos"])
        cam.distance = min(float(cam.distance), 3.0)
        self.panel.app.viewport.update()
        self.panel.say(tr("The view is on the label «{name}».", name=R.first_line(a["text"], views=P.names(self.scene)) or tr("(no text)")))

    def remove_label(self, lid=None) -> None:
        lid = lid or self.current_id()
        v0 = getattr(self.scene, "version", 0)
        if lid and L.remove_label(self.panel.history, self.scene, lid):
            self._window.reject() if self._window is not None and self._window.isVisible() and self._window.label_id == lid else None
            self.index.adopt(self.scene, v0)
            self.panel._done()
            self.panel.say(tr("Label removed."))

    # ---- the tool ------------------------------------------------------------------------
    def start_tool(self) -> None:
        vp = self.panel.app.viewport
        if vp.active_tool is not self.tool:
            vp.set_active_tool(self.tool)
        self.add.setChecked(True)
        self._schedule()                           # the model's triangles are collected now, so the first label is instant
        self.tool.refresh_hint(vp)
        vp.setFocus()

    def stop_tool(self) -> None:
        vp = self.panel.app.viewport
        if vp.active_tool is not self.tool:
            self.add.setChecked(False)
            return
        go = getattr(self.panel.app.window, "_activate_tool", None)
        if callable(go):
            go("select")
        else:
            vp.set_active_tool(None)

    def _tool_state(self, active: bool) -> None:
        self.add.setChecked(active)
        if not active and self._window is not None and self._window.isVisible():
            self._window.finish()
        if not active:
            L.prune_media(self.panel.history, self.scene)          # a safe moment: the removal is its own undo step, nothing is lost

    def _tool_miss(self) -> None:
        self.panel.say(tr("Click on the model: there is nothing there to put a label on."), warn=True)

    def _tool_add(self, viewport, pos, normal, text, icon, screen=None) -> None:
        v0 = getattr(self.scene, "version", 0)
        lid = L.add_label(self.panel.history, self.scene, pos, normal, text, icon)
        if lid is None:
            self.panel.say(tr("The label could not be made."), warn=True)
            return
        self.index.adopt(self.scene, v0)
        self.panel._done()
        self.panel.say(tr("Label «{name}» added.", name=R.first_line(text, views=P.names(self.scene))) if text else tr("Label added: write what it says."))
        self._open_popover(viewport, lid, text, icon, screen)

    def _open_popover(self, viewport, lid, text, icon, screen) -> None:
        """The edit window by the click (where it was left, once it has been moved), so that the text and the icon can be written at once."""
        at = None
        try:
            from PySide6.QtCore import QPoint
            if screen is not None:
                at = viewport.mapToGlobal(QPoint(int(screen.x()), int(screen.y())))
        except Exception:  # noqa: BLE001 - no real window (tests): it opens where it was
            at = None
        self.popover.open_for(lid, text, icon, at)

    # ---- the marks in the 3D view ----------------------------------------------------------
    def _install_overlay(self) -> None:
        try:
            self.panel.app.add_overlay(self._draw_markers)
        except Exception:  # noqa: BLE001 - an old IngeTrazo: no overlays; the labels still work
            pass

    def _draw_markers(self, viewport, painter) -> None:
        import numpy as np
        from PySide6.QtCore import QPointF, QRectF
        from PySide6.QtGui import QPen
        scene = getattr(viewport, "scene", None)
        if scene is None or not self.panel._markers_wanted():
            return
        items = L.visible_labels(L.labels(scene))      # a hidden label has no mark
        if not items:
            return
        px, py, front = self.panel.app.world_to_pixels(np.array([a["pos"] for a in items], dtype=float))
        accent = icons._accent()
        current = self.current_id()
        painter.setRenderHint(painter.RenderHint.Antialiasing, True)
        for i, a in enumerate(items):
            if not front[i]:
                continue
            on = a["id"] == current
            lost = self._counted and not self.index.seen.get(a["id"])
            r = 9 if on else 7
            fill = QColor(_WARN if lost else accent.name())
            fill.setAlpha(255 if on else 200)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            rect = QRectF(px[i] - r, py[i] - r, 2 * r, 2 * r)
            painter.drawRoundedRect(rect, 3, 3)
            icons.icon("tag_" + a["icon"]).paint(painter, rect.adjusted(2, 2, -2, -2).toRect())
            name = R.first_line(a["text"], views=P.names(scene)) if on else ""
            if name:
                painter.setPen(QColor(255, 255, 255))
                font = painter.font()
                font.setPixelSize(11)
                painter.setFont(font)
                painter.drawText(QPointF(px[i] + r + 4, py[i] + 4), name)
