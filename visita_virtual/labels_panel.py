# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Labels» card of the panel: the tool to add them, the list, the text and the icon of each one, «Show» and «Remove»,
how many points see it, and the marks in the 3D view. The data and the projection are in :mod:`labels`; this is only the screen."""
from __future__ import annotations

from PySide6.QtCore import QObject, QSize, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QVector3D
from PySide6.QtWidgets import QGridLayout, QListWidget, QListWidgetItem

from . import icons, labels as L, points as P, rich_text as R
from .label_editor import ICON_NAMES, LabelForm, LabelPopover  # noqa: F401 (ICON_NAMES: kept importable from here)
from .label_tool import AddLabelTool
from .texts import tr
from .ui import Card

_WARN = "#d9731f"
#: Above this many triangles the card does not work out who sees what while you edit (the export does).
MAX_LIVE_TRIS = 600_000


class LabelsCard(QObject):
    """Built by the panel (``panel.labels``); ``card`` is what goes in its column."""

    def __init__(self, panel) -> None:
        super().__init__(panel)
        from .panel import _button, _caption
        self.panel = panel
        self._loading = False
        self.index = L.SeenIndex(MAX_LIVE_TRIS)   # who sees what: worked out in slices, never all at once
        self._counted = False
        self._timer = QTimer(self)               # a moment after the last change the work starts, a few ms at a time
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._tick)
        self.popover = LabelPopover(self._popover_edit, self._popover_closed, parent=panel)
        self.tool = AddLabelTool(self._tool_add, self._tool_state, self.stop_tool, self._tool_miss)

        card = self.card = Card(tr("Labels"), "labels", icon="label", kind="column")
        box = card.body_layout
        self.add = _button(tr("Add label"), "add_label", tr(
            "Click the model where you want to say something: a material, a door, an explanation. It is placed in the "
            "model, so it shows in every panorama that sees it."), checkable=True)
        self.add.clicked.connect(lambda on: self.start_tool() if on else self.stop_tool())
        box.addWidget(self.add)
        self.list = QListWidget()
        self.list.setMinimumHeight(60)
        self.list.setMaximumHeight(120)
        self.list.setIconSize(QSize(16, 16))
        self.list.setToolTip(tr("The labels of the visit. The number is how many points see it."))
        self.list.currentRowChanged.connect(self._selected)
        box.addWidget(self.list)
        self.form = LabelForm()
        self.form.changed.connect(self._edited)
        self.form.failed.connect(lambda m: panel.say(m, warn=True))
        self.form.media_source = lambda: L.media(self.scene)
        self.popover.form.media_source = self.form.media_source
        self.popover.form.failed.connect(lambda m: panel.say(m, warn=True))
        self.text, self.icon_box = self.form.text, self.form.icon_box
        box.addWidget(self.form)
        self.info = _caption("")
        box.addWidget(self.info)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.show_btn = _button(tr("Show"), "look", tr("The 3D view goes to the label."))
        self.show_btn.clicked.connect(lambda _c=False: self.show_label())
        self.remove_btn = _button(tr("Remove"), "remove", tr("Delete the label (Undo brings it back)."))
        self.remove_btn.clicked.connect(lambda _c=False: self.remove_label())
        for b in (self.show_btn, self.remove_btn, self.add):
            b.setStyleSheet("padding: 4px 2px;")
        grid.addWidget(self.show_btn, 0, 0)
        grid.addWidget(self.remove_btn, 0, 1)
        box.addLayout(grid)
        self._install_overlay()

    # ---- helpers -------------------------------------------------------------------------
    @property
    def scene(self):
        return self.panel.scene

    def current_id(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item is not None else None

    def _all(self) -> list:
        return L.labels(self.scene)

    # ---- showing the document ---------------------------------------------------------------
    def refresh(self) -> None:
        if self._loading:
            return
        self._loading = True
        try:
            items = self._all()
            keep = self.current_id()
            self.list.clear()
            for a in items:
                row = QListWidgetItem()
                row.setData(Qt.UserRole, a["id"])
                row.setIcon(icons.icon("tag_" + a["icon"]))
                self.list.addItem(row)
            self._paint_rows(items)
            ids = [a["id"] for a in items]
            self.list.setCurrentRow(ids.index(keep) if keep in ids else (0 if ids else -1))
            self._load_editors()
        finally:
            self._loading = False
        self.enable()
        if items or self.panel.app.viewport.active_tool is self.tool:
            self._schedule(items)          # who sees what is worked out a moment after the last change

    def _paint_rows(self, items=None) -> None:
        items = self._all() if items is None else items
        by_id = {a["id"]: a for a in items}
        for i in range(self.list.count()):
            row = self.list.item(i)
            a = by_id.get(row.data(Qt.UserRole))
            if a is None:
                continue
            n = len(self.index.seen.get(a["id"], [])) if self._counted else None
            tail = "" if n is None else f"  ·  {n}"
            row.setText((R.first_line(a["text"]) or tr("(no text)")) + tail)
            row.setForeground(QBrush(QColor(_WARN)) if n == 0 else QBrush())

    def _load_editors(self) -> None:
        a = L.get(self.scene, self.current_id()) if self.current_id() else None
        self.form.set_editable(a is not None)
        self.form.set_values(a["text"] if a else "", a["icon"] if a else "info", a.get("images") if a else ())
        self._load_info()

    def _load_info(self) -> None:
        a = self.current_id()
        if not a or not self._counted:
            self.info.setText("")
            return
        n, total = len(self.index.seen.get(a, [])), len(P.point_views(self.scene))
        if total == 0:
            self.info.setText(tr("There are no points yet."))
        elif n == 0:
            self.info.setText(f'<span style="color:{_WARN}">' + tr(
                "Not seen from any point: it will not appear in the visit. Move it, or add a point that sees it.") + "</span>")
        else:
            self.info.setText(tr("Seen from {n} of {total} points.", n=n, total=total))

    def enable(self) -> None:
        busy = self.panel._worker is not None
        has = self.current_id() is not None and not busy
        self.add.setEnabled(not busy)
        for b in (self.show_btn, self.remove_btn):
            b.setEnabled(has)
        self.form.set_editable(has)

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
            self._paint_rows()
            self._load_info()
            self.panel.app.viewport.update()

    def count(self) -> None:
        """The whole count now (for the tests and for callers that can wait; the panel itself uses the slices)."""
        self._timer.stop()
        self.index.want(self.scene, self._all(), P.points(self.scene))
        while self.index.step(1e9):
            pass
        self._counted = self.index.ready and not self.index.too_big
        if self._counted:
            self._paint_rows()
            self._load_info()
            self.panel.app.viewport.update()

    # ---- editing -------------------------------------------------------------------------
    def _selected(self, _row) -> None:
        if not self._loading:
            self._load_editors()
            self.enable()
            self.panel.app.viewport.update()

    def _edited(self, text, icon, images=None) -> None:
        """The form says the text, the icon or the pictures changed: one undo step."""
        if self._loading or not self.current_id():
            return
        self._store(self.current_id(), text, icon, images)

    def _store(self, lid, text=None, icon=None, images=None) -> bool:
        v0 = getattr(self.scene, "version", 0)
        if not L.set_label(self.panel.history, self.scene, lid, text=text, icon=icon, images=images):
            return False
        self.index.adopt(self.scene, v0)       # the model is the same: its triangles stay
        if self.popover.isVisible() and self.popover.label_id == lid and images is not None:
            self.popover.form.adopt_images((L.get(self.scene, lid) or {}).get("images"))
        self.panel._done()
        return True

    def flush(self) -> None:
        self.form._commit_text()
        if self.popover.isVisible():
            self.popover.form._commit_text()

    def _popover_edit(self, lid, text, icon, images=None) -> None:
        self._store(lid, text, icon, images)

    def _popover_closed(self) -> None:
        vp = self.panel.app.viewport
        try:
            vp.setFocus()
        except Exception:  # noqa: BLE001
            pass

    def show_label(self) -> None:
        a = L.get(self.scene, self.current_id()) if self.current_id() else None
        if a is None:
            return
        cam = self.panel.app.viewport.camera
        cam.target = QVector3D(*a["pos"])
        cam.distance = min(float(cam.distance), 3.0)
        self.panel.app.viewport.update()
        self.panel.say(tr("The view is on the label «{name}».", name=a["text"] or tr("(no text)")))

    def remove_label(self) -> None:
        lid = self.current_id()
        v0 = getattr(self.scene, "version", 0)
        if lid and L.remove_label(self.panel.history, self.scene, lid):
            self.popover.finish() if self.popover.label_id == lid else None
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
        if not active and self.popover.isVisible():
            self.popover.finish()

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
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == lid:
                self.list.setCurrentRow(i)
        self.panel.say(tr("Label «{name}» added.", name=R.first_line(text)) if text else tr("Label added: write what it says."))
        self._open_popover(viewport, lid, text, icon, screen)

    def _open_popover(self, viewport, lid, text, icon, screen) -> None:
        """The little editor by the click, so that the text and the icon can be written at once."""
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
        items = L.labels(scene)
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
            if on and R.first_line(a["text"]):
                painter.setPen(QColor(255, 255, 255))
                font = painter.font()
                font.setPixelSize(11)
                painter.setFont(font)
                painter.drawText(QPointF(px[i] + r + 4, py[i] + 4), R.first_line(a["text"]))
