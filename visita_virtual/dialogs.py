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
