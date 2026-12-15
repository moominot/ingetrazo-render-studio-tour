# SPDX-License-Identifier: GPL-3.0-or-later
"""The windows that edit one point or one zone: everything that is not the tree and its buttons.

A window changes nothing until OK; OK is ONE undo step (``points.edit_point`` / ``points.edit_floor``). Cancel changes
nothing. ``values()`` is what the window would apply, so a test (or the panel) can read it without a mouse.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPlainTextEdit, QToolButton, QVBoxLayout)

from . import icons, points as P, wheel_guard
from .texts import tr
from .ui import flat_style

#: How a point is linked from the one being edited, in the order a click goes through.
LINK_STATES = ("auto", "always", "never")


def links_tip() -> str:
    return tr("Click a point to change how it is linked from here: Automatic (a link when it is seen from here and not too "
              "far), Always (a link whatever is between) or Never.")


def _buttons(dialog) -> QDialogButtonBox:
    box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    box.button(QDialogButtonBox.Ok).setIcon(icons.icon("edit"))
    box.button(QDialogButtonBox.Cancel).setIcon(icons.icon("cancel"))
    box.button(QDialogButtonBox.Ok).setText(tr("OK"))
    box.button(QDialogButtonBox.Cancel).setText(tr("Cancel"))
    box.accepted.connect(dialog.accept)
    box.rejected.connect(dialog.reject)
    return box


def _narrow(combo: QComboBox) -> QComboBox:
    combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(6)
    combo.setMinimumWidth(60)
    return combo


class PointDialog(QDialog):
    """Name, zone, eye height, text, the links from this point (and the visit's door layers)."""

    def __init__(self, panel, view) -> None:
        super().__init__(panel.window() or panel)
        self.panel, self.view = panel, view
        scene = panel.scene
        d = P.data_of(view)
        self.setWindowTitle(tr("Edit point"))
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(300)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.name_edit = QLineEdit(d.get("nom") or view.name)
        form.addRow(tr("Name"), self.name_edit)
        self.zone_combo = _narrow(QComboBox())
        self.zone_combo.setIconSize(QSize(12, 12))
        self.zone_combo.setToolTip(tr("The zone this point belongs to: its scene goes to that zone's folder."))
        from .panel import _chip
        self.zone_combo.addItem(_chip(""), tr("No zone"), "")
        for f in P.floors(scene):
            self.zone_combo.addItem(_chip(f.color), f.name, f.id)
        self.zone_combo.setCurrentIndex(max(0, self.zone_combo.findData(P.floor_of(view))))
        form.addRow(tr("Zone"), self.zone_combo)
        from .panel import _length_box
        self.eye_box = _length_box()
        self.eye_box.setToolTip(tr("Eye height of the point, above its floor. The points you add next take it too."))
        self.eye_box.setValue(P.point_alt(view))
        form.addRow(tr("Eye height"), self.eye_box)
        self.text_edit = QPlainTextEdit(d.get("text") or "")
        self.text_edit.setFixedHeight(60)
        self.text_edit.setPlaceholderText(tr("Text shown with this view"))
        form.addRow(self.text_edit)
        lay.addLayout(form)

        title = QLabel(tr("Links from here"))
        title.setToolTip(links_tip())
        lay.addWidget(title)
        self.links_list = QListWidget()
        self.links_list.setMinimumHeight(70)
        self.links_list.setMaximumHeight(130)
        self.links_list.setIconSize(QSize(16, 16))
        self.links_list.setToolTip(links_tip())
        self._manual = list(d.get("enllacos_manuals") or [])
        self._excluded = list(d.get("enllacos_exclosos") or [])
        self.links_list.itemClicked.connect(self._cycle)
        lay.addWidget(self.links_list)
        self._fill_links()

        form2 = QFormLayout()
        form2.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.doors_edit = QLineEdit(", ".join(P.visit_data(scene).get("open_layers") or []))
        self.doors_edit.setPlaceholderText(tr("Automatic: BIM doors and layers named door, porta, puerta…"))
        self.doors_edit.setToolTip(tr(
            "Extra layers the links see through, separated by commas (what is tagged IfcDoor in the BIM panel always "
            "is): a closed door is a way between two points, not a wall. The panoramas still show it. It is a setting "
            "of the whole visit."))
        form2.addRow(tr("Doors"), self.doors_edit)
        lay.addLayout(form2)
        lay.addWidget(_buttons(self))
        wheel_guard.watch(self)

    # ---- the links ---------------------------------------------------------------------------
    def link_state(self, oid: str) -> str:
        if oid in self._manual:
            return "always"
        return "never" if oid in self._excluded else "auto"

    def _link_text(self, other, state: str) -> str:
        name = P.data_of(other).get("nom") or other.name
        words = {"auto": tr("Automatic"), "always": tr("Always"), "never": tr("Never")}[state]
        if state == "auto":                          # what is cheap to know: how far it is (seen-or-not needs the rays)
            dist = math.dist(P.eye_of(self.view), P.eye_of(other))
            words += " · " + (tr("{d} m, too far", d=f"{dist:.0f}") if dist > float(self.panel.settings.max_dist)
                              else tr("{d} m", d=f"{dist:.0f}"))
        return f"{name}\n{words}"

    def _fill_links(self) -> None:
        mine = P.data_of(self.view).get("id")
        bar = self.links_list.verticalScrollBar()
        keep = bar.value()
        self.links_list.blockSignals(True)
        self.links_list.clear()
        for v in P.point_views(self.panel.scene):
            oid = P.data_of(v).get("id")
            if oid == mine:
                continue
            state = self.link_state(oid)
            item = QListWidgetItem(self._link_text(v, state))
            item.setData(Qt.UserRole, oid)
            item.setData(Qt.UserRole + 1, state)
            item.setIcon(icons.icon("link_" + state))
            self.links_list.addItem(item)
        self.links_list.blockSignals(False)
        bar.setValue(keep)

    def _cycle(self, item) -> None:
        """A click on a row goes Automatic → Always → Never → Automatic (nothing is saved until OK)."""
        oid, state = item.data(Qt.UserRole), item.data(Qt.UserRole + 1)
        new = LINK_STATES[(LINK_STATES.index(state) + 1) % len(LINK_STATES)]
        self._manual = [i for i in self._manual if i != oid] + ([oid] if new == "always" else [])
        self._excluded = [i for i in self._excluded if i != oid] + ([oid] if new == "never" else [])
        self._fill_links()

    # ---- what it says -------------------------------------------------------------------------
    def values(self) -> dict:
        names = [n.strip() for n in self.doors_edit.text().split(",") if n.strip()]
        return dict(name=self.name_edit.text().strip() or None, text=self.text_edit.toPlainText(),
                    floor=self.zone_combo.currentData() or "", alt=float(self.eye_box.value()),
                    links_manual=list(self._manual), links_excluded=list(self._excluded), open_layers=names or None)


class ZoneDialog(QDialog):
    """Name and colour of a zone."""

    def __init__(self, panel, floor) -> None:
        super().__init__(panel.window() or panel)
        self.panel, self.floor = panel, floor
        self.color = floor.color
        self.setWindowTitle(tr("Edit zone"))
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(260)
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.name_edit = QLineEdit(floor.name)
        self.name_edit.setPlaceholderText(tr("Zone name"))
        row.addWidget(self.name_edit, 1)
        self.color_button = QToolButton()
        self.color_button.setFixedSize(28, 28)
        self.color_button.setIconSize(QSize(16, 16))
        self.color_button.setToolTip(tr("Colour of the zone: click for the next one."))
        self.color_button.clicked.connect(lambda _c=False: self.next_color())
        row.addWidget(self.color_button)
        lay.addLayout(row)
        self._paint_color()
        lay.addWidget(_buttons(self))
        wheel_guard.watch(self)

    def _paint_color(self) -> None:
        from .panel import _chip
        self.color_button.setIcon(_chip(self.color, 16))

    def next_color(self) -> None:
        k = P.FLOOR_COLORS.index(self.color) if self.color in P.FLOOR_COLORS else -1
        self.color = P.FLOOR_COLORS[(k + 1) % len(P.FLOOR_COLORS)]
        self._paint_color()

    def values(self) -> dict:
        return dict(name=self.name_edit.text().strip() or None, color=self.color)


class LabelDialog(QDialog):
    """The edit window of a label: text (a little HTML works), icon, pictures. Nothing is stored until OK, and OK is ONE undo step
    (``values()`` is what :func:`labels.set_label` takes: a field left ``None`` is not touched)."""

    def __init__(self, panel, label: dict) -> None:
        super().__init__(panel.window() or panel)
        from . import labels as L
        from .label_editor import LabelForm
        self.panel = panel
        self.setWindowTitle(tr("Edit label"))
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(300)
        self._text = self._icon = self._images = None
        lay = QVBoxLayout(self)
        self.form = LabelForm(rows=5)
        self.form.media_source = lambda: L.media(panel.scene)
        self.form.failed.connect(lambda m: panel.say(m, warn=True))
        self.form.set_values(label["text"], label["icon"], label.get("images") or ())
        self.form.changed.connect(self._changed)
        lay.addWidget(self.form)
        lay.addWidget(_buttons(self))
        wheel_guard.watch(self)

    def _changed(self, text, icon, images) -> None:
        if text is not None:
            self._text = text
        if icon is not None:
            self._icon = icon
        if images is not None:
            self._images = images

    def values(self) -> dict:
        self.form._commit_text()
        return dict(text=self._text, icon=self._icon, images=self._images)


class VisitDialog(QDialog):
    """The subtitle and the text of the whole visit."""

    def __init__(self, panel) -> None:
        super().__init__(panel.window() or panel)
        d = P.visit_data(panel.scene)
        self.setWindowTitle(tr("Text of the visit"))
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(300)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.subtitle_edit = QLineEdit(str(d.get("subtitle") or ""))
        form.addRow(tr("Subtitle"), self.subtitle_edit)
        self.info_edit = QPlainTextEdit(str(d.get("info") or ""))
        self.info_edit.setFixedHeight(90)
        self.info_edit.setPlaceholderText(tr("Text of the project"))
        form.addRow(self.info_edit)
        lay.addLayout(form)
        lay.addWidget(_buttons(self))
        wheel_guard.watch(self)

    def values(self) -> dict:
        return dict(subtitle=self.subtitle_edit.text(), info=self.info_edit.toPlainText())


class MapPointsDialog(QDialog):
    """Which points a map shows, by hand: the points by zone with the map icon on or off, as in the tree. A click on a point's icon
    turns it on or off; on a zone's, all its points. Nothing is stored until OK (ONE undo step)."""

    def __init__(self, panel, zone_id: str) -> None:
        super().__init__(panel.window() or panel)
        from .zone_tree import ID, KIND, MAP_COL, MAP_STATE, ZoneTree
        self.panel, self.zone_id = panel, zone_id
        scene = panel.scene
        name = next((f.name for f in P.floors(scene) if f.id == zone_id), tr("No zone"))
        self.setWindowTitle(tr("Map of «{name}»", name=name))
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(280)
        view = P.map_view(scene, zone_id)
        self.shown = set(P.map_point_ids(scene, view)) if view is not None else set()
        lay = QVBoxLayout(self)
        self.tree = ZoneTree()
        self.tree.setDragEnabled(False)
        self.tree.setAcceptDrops(False)
        self.tree.setMinimumHeight(180)
        self.tree.setToolTip(tr("Click the map icon of a point to show it on this map or not; the one of a zone, for all its points."))
        known = {f.id for f in P.floors(scene)}
        by: dict = {}
        for n, v in enumerate(P.point_views(scene), 1):
            by.setdefault(P.floor_of(v) if P.floor_of(v) in known else "", []).append((n, v))
        from PySide6.QtWidgets import QTreeWidgetItem
        from .panel import _chip
        heads = [(f.id, f.name, f.color) for f in P.floors(scene)] + ([("", tr("No zone"), "")] if by.get("") else [])
        for fid, label, color in heads:
            z = QTreeWidgetItem(self.tree)
            z.setText(0, label)
            z.setIcon(0, _chip(color, 14))
            font = z.font(0)
            font.setBold(True)
            z.setFont(0, font)
            z.setData(0, ID, fid)
            z.setData(0, KIND, "zone")
            for n, v in by.get(fid, []):
                c = QTreeWidgetItem(z)
                c.setText(0, f"{n}  {P.data_of(v).get('nom') or v.name}")
                c.setData(0, ID, str(P.data_of(v).get("id")))
                c.setData(0, KIND, "point")
            z.setExpanded(True)
        self.tree.map_clicked.connect(self._clicked)
        lay.addWidget(self.tree)
        lay.addWidget(_buttons(self))
        self._paint()
        wheel_guard.watch(self)

    def _paint(self) -> None:
        from .zone_tree import MAP_COL, MAP_STATE
        for z in self.tree.zone_items():
            kids = [z.child(k) for k in range(z.childCount())]
            for c in kids:
                c.setData(MAP_COL, MAP_STATE, "on" if self.tree.id_of(c) in self.shown else "off")
            z.setData(MAP_COL, MAP_STATE, "on" if kids and all(self.tree.id_of(c) in self.shown for c in kids) else "off")
        self.tree.viewport().update()

    def _clicked(self, item, _pos) -> None:
        if self.tree.kind_of(item) == "point":
            self.toggle(self.tree.id_of(item))
        else:
            self.toggle_zone(self.tree.id_of(item))

    def toggle(self, pid: str) -> None:
        self.shown ^= {pid}
        self._paint()

    def toggle_zone(self, zid: str) -> None:
        z = self.tree.item_for("zone", zid)
        ids = {self.tree.id_of(z.child(k)) for k in range(z.childCount())}
        self.shown = (self.shown - ids) if ids <= self.shown else (self.shown | ids)
        self._paint()

    def values(self) -> list:
        """The ids the map will show, in the visit's order."""
        return [P.data_of(v).get("id") for v in P.point_views(self.panel.scene) if P.data_of(v).get("id") in self.shown]


class InfoDialog(QDialog):
    """A small window that says one thing."""

    def __init__(self, panel, title: str, text: str) -> None:
        super().__init__(panel.window() or panel)
        self.setWindowTitle(title)
        self.setStyleSheet(flat_style())
        self.setMinimumWidth(280)
        lay = QVBoxLayout(self)
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.label)
        box = QDialogButtonBox(QDialogButtonBox.Ok)
        box.button(QDialogButtonBox.Ok).setText(tr("OK"))
        box.accepted.connect(self.accept)
        lay.addWidget(box)
