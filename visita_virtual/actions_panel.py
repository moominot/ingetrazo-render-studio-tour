# SPDX-License-Identifier: GPL-3.0-or-later
"""The actions in the panel: the tool that places them (a click on a surface, like a label), the window that edits one, their rows in
the tree (an action under its point, its options under it) and their marks in the 3D view. The data is in :mod:`actions`."""
from __future__ import annotations

from PySide6.QtCore import QObject, QSize, Qt
from PySide6.QtGui import QColor, QVector3D
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QToolButton, QVBoxLayout,
                               QWidget)

from . import actions as A, icons, points as P, wheel_guard
from .label_tool import AddLabelTool
from .texts import tr
from .ui import CentredButton, flat_style

ICON_NAMES = (("light", "Lights"), ("sun", "Sun and time of day"), ("furniture", "Furniture"), ("material", "Materials"),
              ("plant", "Plants"), ("swap", "Other"))


class AddActionTool(AddLabelTool):
    name = "Add action"
    description = "Add an action to a point: click where its button goes."

    def on_activate(self, viewport) -> None:
        super().on_activate(viewport)
        self.name = tr("Add action")

    def status_clause(self) -> str:
        return tr("Click the model to put the button of the action · Esc = done")


class ActionDialog(QDialog):
    """Name, icon, when it shows and the options of an action. Nothing changes until OK (ONE undo step)."""

    def __init__(self, panel, point_view, action=None) -> None:
        super().__init__(panel.window() or panel)
        from .dialogs import _buttons, _narrow
        self.panel, self.action = panel, action
        self.point_id = str(P.data_of(point_view).get("id"))
        name = P.data_of(point_view).get("nom") or point_view.name
        self.setWindowTitle(tr("Action of «{name}»", name=name))
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(380)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.name_edit = QLineEdit(action["name"] if action else "")
        self.name_edit.setPlaceholderText(tr("Lights, furniture, time of day…"))
        form.addRow(tr("Name"), self.name_edit)
        self.icon_combo = _narrow(QComboBox())
        self.icon_combo.setIconSize(QSize(18, 18))
        for key, label in ICON_NAMES:
            self.icon_combo.addItem(icons.icon("act_" + key), tr(label), key)
        self.icon_combo.setCurrentIndex(max(0, self.icon_combo.findData(action["icon"] if action else A.DEFAULT_ICON)))
        form.addRow(tr("Icon"), self.icon_combo)
        self.when_combo = _narrow(QComboBox())
        self.when_combo.setToolTip(tr("Always, or only while an option of another action of this point is shown: with «No furniture», "
                                      "an action that switches the lights. It then starts from that option's picture."))
        self.when_combo.addItem(tr("Always"), None)
        scene = panel.scene
        parents = A.possible_parents(scene, self.point_id, action["id"] if action else "")
        for a in parents:
            for o in a["options"]:
                self.when_combo.addItem(tr("Only with «{name}: {option}»", name=A.title(a), option=o["name"] or o["id"]), f"{a['id']}|{o['id']}")
        items = {a["id"]: a for a in A.actions(scene)}
        up = A.condition(items, action) if action else None
        self.when_combo.setCurrentIndex(max(0, self.when_combo.findData("|".join(up))) if up else 0)
        self.when_label = QLabel(tr("Shows"))
        form.addRow(self.when_label, self.when_combo)
        self.when_label.setVisible(bool(parents))
        self.when_combo.setVisible(bool(parents))
        lay.addLayout(form)

        title = QLabel(tr("Options, all seen from this same point"))
        title.setToolTip(tr("The first option is what is already shown. Every other one is a scene of its own (layers, lights, hour, "
                            "style), always seen from the eye of the point."))
        lay.addWidget(title)
        self._rows: list = []
        self._rows_lay = QVBoxLayout()
        self._rows_lay.setSpacing(4)
        lay.addLayout(self._rows_lay)
        self.add_button = CentredButton()
        self.add_button.setText(tr("Add option"))
        self.add_button.setIcon(icons.icon("add_action"))
        self.add_button.setIconSize(QSize(18, 18))
        self.add_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.add_button.setMinimumHeight(28)
        self.add_button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.add_button.clicked.connect(lambda _c=False: self.add_option())
        lay.addWidget(self.add_button)
        for o in (action["options"] if action else ({"id": None, "name": "", "scene": ""},) * 2):
            self.add_option(o)
        lay.addStretch(1)
        lay.addWidget(_buttons(self))
        wheel_guard.watch(self)
        self.name_edit.setFocus()

    def add_option(self, option=None) -> None:
        from .dialogs import _narrow
        o = option or {"id": None, "name": "", "scene": ""}
        n = len(self._rows)
        row = QWidget(self)
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(4)
        edit = QLineEdit(o["name"])
        edit.setPlaceholderText(tr("Option {n}", n=n + 1))
        line.addWidget(edit, 1)
        combo = _narrow(QComboBox())
        remove = QToolButton()
        remove.setFixedSize(28, 28)
        remove.setIcon(icons.icon("remove"))
        remove.setIconSize(QSize(16, 16))
        remove.setToolTip(tr("Remove this option (its scene stays in the Scenes tab)."))
        if n == 0:
            combo.addItem(tr("What is already shown"), "")
            combo.setEnabled(False)
            remove.setEnabled(False)
        else:
            combo.addItem(tr("New scene (a copy to adjust)"), A.NEW)
            combo.setToolTip(tr("A new scene starts as a copy of the first option: select it in the tree afterwards, change what you want "
                                "and press the update button. Or choose a scene you already have: only what it shows counts, its camera does "
                                "not, the point of view stays."))
            scene = self.panel.scene
            current = A.scene_of(scene, o["scene"])
            choices = A.point_scene_choices(scene)
            if o["id"] and current is None:        # as it is, until another one is chosen: never a new scene unasked
                combo.addItem(tr("Its scene is gone"), None)
                combo.setCurrentIndex(1)
            if current is not None and current not in choices:
                choices.insert(0, current)
            for v in choices:
                combo.addItem(v.name, v)
            if current is not None:
                combo.setCurrentIndex(1 + choices.index(current))
        line.addWidget(combo, 1)
        line.addWidget(remove)
        entry = {"id": o["id"], "row": row, "edit": edit, "combo": combo}
        remove.clicked.connect(lambda _c=False, e=entry: self.remove_option(e))
        self._rows.append(entry)
        self._rows_lay.addWidget(row)
        self._enable()

    def remove_option(self, entry) -> None:
        if len(self._rows) <= 2 or entry is self._rows[0]:
            return
        self._rows.remove(entry)
        self._rows_lay.removeWidget(entry["row"])
        entry["row"].hide()
        entry["row"].deleteLater()
        self._enable()

    def _enable(self) -> None:
        self.add_button.setEnabled(len(self._rows) < A.MAX_OPTIONS)
        for e in self._rows[1:]:
            e["row"].findChild(QToolButton).setEnabled(len(self._rows) > 2)

    def values(self) -> dict:
        when = self.when_combo.currentData()
        return dict(name=self.name_edit.text().strip(), icon=self.icon_combo.currentData(), when=tuple(when.split("|")) if when else None,
                    options=[{"id": e["id"], "name": e["edit"].text().strip() or tr("Option {n}", n=k),
                              "view": None if k == 1 else e["combo"].currentData()} for k, e in enumerate(self._rows, 1)])


class ActionsCard(QObject):
    """Built by the panel (``panel.actions``). ``add`` is the toolbar's button that switches the tool on."""

    def __init__(self, panel) -> None:
        super().__init__(panel)
        self.panel = panel
        self.tool = AddActionTool(self._tool_add, self._tool_state, self.stop_tool, self._tool_miss)
        self.add = panel._tool_button("add_action", tr(
            "Add an action to the selected point: click the surface where its button goes. It changes the panorama without moving: "
            "lights on or off, another furniture, another hour."), checkable=True)
        self.add.clicked.connect(lambda on: self.start_tool() if on else self.stop_tool())
        try:
            panel.app.add_overlay(self._draw_markers)
        except Exception:  # noqa: BLE001 - an old IngeTrazo: no overlays
            pass

    @property
    def scene(self):
        return self.panel.scene

    def enable(self) -> None:
        self.add.setEnabled(self.panel._worker is None and bool(P.point_views(self.scene)))

    # ---- what is selected in the tree --------------------------------------------------------
    def current(self) -> tuple:
        """``(action id, option id)`` of the row selected (``None`` for what it is not)."""
        kind, ident = self.panel._sel()
        if kind == "action":
            return ident, None
        if kind == "option":
            return tuple(ident.split("|", 1))
        return None, None

    def current_view(self):
        """The scene of the option selected; for a first option the one it starts from (a point's scene, or a chained option's)."""
        aid, oid = self.current()
        return A.option_view(self.scene, aid, oid) if oid else None

    def _point_view(self, pid):
        return next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == pid), None)

    def _target_point(self, pos):
        """The point a new action is for: the one selected (or the one the selected row hangs from), else the closest to the click."""
        item = self.panel.tree.currentItem()
        while item is not None and self.panel.tree.kind_of(item) != "point":
            item = item.parent()
        view = self._point_view(self.panel.tree.id_of(item)) if item is not None else None
        if view is not None:
            return view
        import math
        return min(P.point_views(self.scene), key=lambda v: math.dist(P.eye_of(v), pos), default=None)

    # ---- rows of the tree -------------------------------------------------------------------
    def rows(self) -> dict:
        """``{point id: [(kind, id, label, "", 0, 0, extra)]}``: each action followed by its options."""
        out: dict = {}
        items = {a["id"]: a for a in A.actions(self.scene)}
        for a in items.values():
            up = A.condition(items, a)
            note = ""
            if up:
                parent = items[up[0]]
                note = tr("Only with «{name}: {option}»", name=A.title(parent), option=A.option(parent, up[1])["name"])
            rows = out.setdefault(a["point"], [])
            rows.append(("action", a["id"], A.title(a), "", 0, 0, (a["icon"], note)))
            for k, o in enumerate(a["options"]):
                lost = k > 0 and A.scene_of(self.scene, o["scene"]) is None
                rows.append(("option", f"{a['id']}|{o['id']}", o["name"] or tr("Option {n}", n=k + 1), "", 0, 0, (k == 0, lost)))
        return out

    # ---- editing ---------------------------------------------------------------------------
    def _save(self, action_id=None, **values):
        before = getattr(self.scene, "version", 0)
        aid = A.save_action(self.panel.history, self.scene, action_id, **values)
        if aid is None:
            self.panel.say(tr("The action could not be saved."), warn=True)
            return None
        self.panel.labels.index.adopt(self.scene, before)
        self.panel._pending_sel = ("action", aid)
        self.panel._done()
        return aid

    def edit(self, aid=None) -> None:
        a = A.get(self.scene, aid or self.current()[0] or "")
        view = self._point_view(a["point"]) if a else None
        if view is None:
            return
        dlg = ActionDialog(self.panel, view, a)
        if self.panel._exec(dlg):
            self._save(a["id"], **dlg.values())

    def remove(self) -> None:
        aid, _oid = self.current()
        a = A.get(self.scene, aid) if aid else None
        if a is not None and A.remove_action(self.panel.history, self.scene, aid):
            self.panel._pending_sel = ("point", a["point"])
            self.panel._done()
            self.panel.say(tr("Action removed. The scenes of its options stay in the Scenes tab."))

    def show(self) -> None:
        """An option: the 3D view shows its scene, from the eye of the point. An action: the view goes to its button."""
        aid, oid = self.current()
        a = A.get(self.scene, aid) if aid else None
        if a is None:
            return
        app = self.panel.app
        if oid is None:
            app.viewport.camera.target = QVector3D(*a["pos"])
            app.viewport.camera.distance = min(float(app.viewport.camera.distance), 3.0)
            app.viewport.update()
            return
        view, point = self.current_view(), self._point_view(a["point"])
        if view is None or point is None:
            self.panel.say(tr("The scene of that option is gone."), warn=True)
            return
        self.show_scene(view, point)
        self.panel.say(tr("You are at the eye of «{name}», with «{option}».", name=P.data_of(point).get("nom") or point.name,
                          option=A.option(a, oid)["name"]))

    def show_scene(self, view, point) -> None:
        """The scene as the 3D view shows it, but from the eye of the point (at once: the tab's own glide would go to its camera)."""
        app = self.panel.app
        view.apply_state(self.scene)
        point.apply_camera(app.viewport.camera)
        try:
            from core import scene_extras
            scene_extras.recall(view, self.scene)
        except ImportError:
            pass
        self.panel._done()

    def point_of_current(self):
        aid, _oid = self.current()
        a = A.get(self.scene, aid) if aid else None
        return self._point_view(a["point"]) if a else None

    def own_scene(self) -> bool:
        """Is an option with a scene of its own selected (not the first one, which is the point's or the chained option's)?"""
        aid, oid = self.current()
        a = A.get(self.scene, aid) if oid else None
        o = A.option(a, oid) if a else None
        return bool(o and o["scene"] and A.scene_of(self.scene, o["scene"]) is not None)

    def update_option(self, view=None, settings=None) -> bool:
        view = view if view is not None else (self.current_view() if self.own_scene() else None)
        if view is None:
            return False
        self.panel._studio_panel()
        keep = self.panel._sel()
        if not A.update_option(self.panel.history, self.scene, view, self.panel.app.viewport.camera, settings):
            return False
        self.panel._pending_sel = keep
        self.panel._done()
        self.panel.say(tr("«{name}» updated: layers, objects, light and style of the option.", name=view.name))
        return True

    # ---- the tool --------------------------------------------------------------------------
    def start_tool(self) -> None:
        vp = self.panel.app.viewport
        if vp.active_tool is not self.tool:
            vp.set_active_tool(self.tool)
        self.add.setChecked(True)
        self.tool.refresh_hint(vp)
        vp.setFocus()

    def stop_tool(self) -> None:
        vp = self.panel.app.viewport
        if vp.active_tool is not self.tool:
            self.add.setChecked(False)
            return
        go = getattr(self.panel.app.window, "_activate_tool", None)
        go("select") if callable(go) else vp.set_active_tool(None)

    def _tool_state(self, active: bool) -> None:
        self.add.setChecked(active)

    def _tool_miss(self) -> None:
        self.panel.say(tr("Click on the model: there is nothing there to put the button on."), warn=True)

    def _tool_add(self, viewport, pos, normal, _text, _icon, _screen=None) -> None:
        view = self._target_point(pos)
        if view is None:
            self.panel.say(tr("There are no points yet. Add one with «Add point»."), warn=True)
            return
        self.stop_tool()                          # its window comes next, and then its options are adjusted: one at a time
        self.panel._studio_panel()
        dlg = ActionDialog(self.panel, view)
        if self.panel._exec(dlg) and self._save(point=P.data_of(view).get("id"), pos=pos, normal=normal, **dlg.values()):
            self.panel.say(tr("Action added. Select each option in the tree, adjust the model or the light and press the update button."))

    # ---- the marks in the 3D view -------------------------------------------------------------
    def _draw_markers(self, viewport, painter) -> None:
        import numpy as np
        from PySide6.QtCore import QPointF, QRectF
        from PySide6.QtGui import QPen
        scene = getattr(viewport, "scene", None)
        if scene is None or not self.panel._markers_wanted():
            return
        items = A.actions(scene)
        if not items:
            return
        px, py, front = self.panel.app.world_to_pixels(np.array([a["pos"] for a in items], dtype=float))
        accent, current = icons._accent(), self.current()[0]
        painter.setRenderHint(painter.RenderHint.Antialiasing, True)
        for i, a in enumerate(items):
            if not front[i]:
                continue
            on = a["id"] == current
            r = 12 if on else 10
            rect = QRectF(px[i] - r, py[i] - r, 2 * r, 2 * r)
            painter.setBrush(QColor(255, 255, 255, 255 if on else 225))      # white with the accent round it: a button, not a label
            painter.setPen(QPen(accent, 2.5 if on else 1.8))
            painter.drawRoundedRect(rect, 5, 5)
            icons.icon("act_" + a["icon"]).paint(painter, rect.adjusted(3, 3, -3, -3).toRect())
            if on:
                painter.setPen(QColor(255, 255, 255))
                font = painter.font()
                font.setPixelSize(11)
                painter.setFont(font)
                painter.drawText(QPointF(px[i] + r + 4, py[i] + 4), A.title(a))
