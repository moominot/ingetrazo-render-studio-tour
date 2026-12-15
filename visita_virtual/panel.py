# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Virtual visit» tab: three cards (Points · Map · Export) and a foot."""
from __future__ import annotations

import math
import threading
import time
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit,
                               QProgressBar, QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from . import flow, icons, points as P, wheel_guard
from .settings import SIZES, Settings
from .texts import tr
from .labels_panel import LabelsCard
from .tool import AddPointTool
from .ui import Card, CentredButton, flat_style

_WARN = "#d9731f"
_OK = "#2e8b57"
THEME_ITEMS = (("clar", "Light"), ("fosc", "Dark"), ("custom", "Own CSS"))


def _length_box(minimum=0.3, maximum=5.0):
    try:
        from views.length_field import LengthSpinBox
        box = LengthSpinBox(minimum=minimum, maximum=maximum)
    except ImportError:
        box = QDoubleSpinBox()
        box.setDecimals(2)
        box.setRange(minimum, maximum)
        box.setSuffix(" m")
    box.setKeyboardTracking(False)
    return box


def _button(text, icon_key, tip="", checkable=False, height=28, icon=18):
    b = CentredButton()
    b.setText(text)
    b.setIcon(icons.icon(icon_key))
    b.setToolTip(tip)
    b.setCheckable(checkable)
    b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    b.setIconSize(QSize(icon, icon))
    b.setMinimumHeight(height)
    return b


def _caption(text="", grey=False):
    label = QLabel(text)
    label.setWordWrap(True)
    if grey:
        label.setStyleSheet("color: palette(mid);")
    return label


def _narrow(combo):
    """A drop-down that never makes the tray wider (a long name is cut, not the panel stretched)."""
    combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(6)
    combo.setMinimumWidth(60)
    return combo


def _chip(color: str, size: int = 12) -> QIcon:
    """A small rounded square in the colour of a floor (an empty outline when there is none): the same chip is on the floor,
    on its points and on its maps, so a glance says who belongs to whom."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    box = pm.rect().adjusted(1, 1, -1, -1)
    if color:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
    else:
        p.setPen(QColor(128, 128, 128))
        p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(box, 3, 3)
    p.end()
    return QIcon(pm)


def _count(n: int, one: str, many: str) -> str:
    return tr(one, n=n) if n == 1 else tr(many, n=n)


def LINKS_LEGEND_TIP() -> str:
    return tr("Click a point to change how it is linked from here: Automatic (a link when it is seen from here and not too "
              "far), Always (a link whatever is between) or Never.")


#: How a point is linked from the selected one, in the order a click goes through.
LINK_STATES = ("auto", "always", "never")


class ClickBar(QProgressBar):
    clicked = Signal()

    def mousePressEvent(self, ev) -> None:  # noqa: N802 (Qt)
        self.clicked.emit()
        super().mousePressEvent(ev)


class CommitText(QPlainTextEdit):
    """A text box that says it is done when it loses the focus (one undo step
    per edit, not one per letter)."""

    committed = Signal()

    def focusOutEvent(self, ev) -> None:  # noqa: N802 (Qt)
        super().focusOutEvent(ev)
        self.committed.emit()


class VisitPanel(QWidget):
    def __init__(self, app, deps=None, deferred: bool = True) -> None:
        super().__init__()
        self.app = app
        self.deps = deps                       # fakes, in the tests
        self.deferred = deferred               # Generate starts after the click has been drawn (tests: at once)
        self.settings = Settings()
        self._floor = ""                       # the floor selected in the list
        self._map = ""                         # id of the map selected in its list
        self._made_maps: list = []             # the maps Generate made for floors that had none
        self.settings.load()
        self._loading = False
        self._rows: list = []                  # [(id, label)] shown in the list
        self._known: dict = {}                 # id -> name, as of the last refresh
        self._worker = None
        self._dialog = None
        self._pending = None
        self._cancel = threading.Event()
        self._last_html = None
        self.tool = AddPointTool(self.settings, self._tool_add, self._tool_state, self.stop_tool)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        scroll = self.scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        page = QWidget()
        scroll.setWidget(page)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 8, 6, 6)
        lay.setSpacing(6)
        self._build_points(lay)
        self.labels = LabelsCard(self)          # the labels: the tool, the list, the marks (labels_panel.py)
        lay.addWidget(self.labels.card)
        self._build_floors(lay)
        self._build_map(lay)
        self._build_export(lay)
        lay.addStretch(1)
        root.addWidget(scroll, 1)
        self._build_foot(root)
        self.setStyleSheet(flat_style())
        wheel_guard.watch(self)
        self._install_overlay()
        self.refresh()
        try:
            app.on_document_changed(self.refresh)
        except Exception:  # noqa: BLE001 - an old IngeTrazo: no such hook
            pass

    # ---- helpers on the document ----------------------------------------------------------
    @property
    def scene(self):
        return self.app.viewport.scene

    @property
    def history(self):
        return self.app.viewport.history

    def _done(self) -> None:
        notify = getattr(self.app.viewport, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self.app.viewport.update()
        self.refresh()

    def _current_view(self):
        pid = self.current_id()
        return next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == pid), None)

    def current_id(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item is not None else None

    def say(self, text: str, warn: bool = False) -> None:
        self.message.setText(f'<span style="color:{_WARN}">{text}</span>' if warn else text)

    # ---- the cards ------------------------------------------------------------------------
    def _build_points(self, lay) -> None:
        card = self.points_card = Card(tr("Points"), "points", icon="points", kind="column")
        box = card.body_layout
        self.list = QListWidget()
        self.list.setMinimumHeight(86)
        self.list.setMaximumHeight(130)
        self.list.setIconSize(QSize(12, 12))
        self.list.setToolTip(tr("The points of the visit, floor by floor and in the order of the page. Each one is a scene "
                                "in the folder «Visita virtual»."))
        self.list.currentRowChanged.connect(self._selected)
        box.addWidget(self.list)
        order = QGridLayout()
        order.setContentsMargins(0, 0, 0, 0)
        order.setSpacing(4)
        self.up_btn = _button(tr("Up"), "up", tr("One place earlier in the order of its floor."))
        self.up_btn.clicked.connect(lambda _c=False: self.move_in_order(-1))
        self.down_btn = _button(tr("Down"), "down", tr("One place later in the order of its floor."))
        self.down_btn.clicked.connect(lambda _c=False: self.move_in_order(1))
        self.show_pts = QToolButton()
        self.show_pts.setCheckable(True)
        self.show_pts.setChecked(bool(self.settings.show_markers))
        self.show_pts.setFixedSize(28, 28)
        self.show_pts.setIcon(icons.icon("look"))
        self.show_pts.setIconSize(QSize(18, 18))
        self.show_pts.setToolTip(tr("Show the points in the 3D view (they hide by themselves when this tab is not the one in front)."))
        self.show_pts.toggled.connect(self._show_points_toggled)
        order.addWidget(self.up_btn, 0, 0)
        order.addWidget(self.down_btn, 0, 1)
        order.addWidget(self.show_pts, 0, 2)
        box.addLayout(order)

        host = QWidget()
        form = QFormLayout(host)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.name_edit = QLineEdit()
        self.name_edit.editingFinished.connect(self._commit_point)
        form.addRow(tr("Name"), self.name_edit)
        self.point_floor = _narrow(QComboBox())
        self.point_floor.setIconSize(QSize(12, 12))
        self.point_floor.setToolTip(tr("The floor this point belongs to: its scene goes to that floor's folder."))
        self.point_floor.activated.connect(self._point_floor_picked)
        self.point_floor_label = QLabel(tr("Floor"))
        form.addRow(self.point_floor_label, self.point_floor)
        self.text_edit = CommitText()
        self.text_edit.setFixedHeight(54)
        self.text_edit.setPlaceholderText(tr("Text shown with this view"))
        self.text_edit.committed.connect(self._commit_point)
        form.addRow(self.text_edit)
        self.eye_box = _length_box()
        self.eye_box.setToolTip(tr("Eye height of the selected point, above its floor. The points you add next take it too."))
        self.eye_box.setValue(self.settings.eye_height)
        self.eye_box.valueChanged.connect(self._eye_changed)
        form.addRow(tr("Eye height"), self.eye_box)
        box.addWidget(host)

        links_label = _caption(tr("Links from here"))
        links_label.setToolTip(LINKS_LEGEND_TIP())
        box.addWidget(links_label)
        self.links_list = QListWidget()
        self.links_list.setMinimumHeight(60)
        self.links_list.setMaximumHeight(110)
        self.links_list.setIconSize(QSize(16, 16))
        self.links_list.setToolTip(LINKS_LEGEND_TIP())
        self.links_list.itemClicked.connect(self._cycle_link)
        box.addWidget(self.links_list)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.look = _button(tr("Look from here"), "look", tr("The 3D view goes to the eye of this point."))
        self.look.clicked.connect(lambda _c=False: self.look_from_here())
        self.remove = _button(tr("Remove"), "remove", tr("Delete the point and its scene (Undo brings it back)."))
        self.remove.clicked.connect(lambda _c=False: self.remove_point())
        grid.addWidget(self.look, 0, 0)
        grid.addWidget(self.remove, 0, 1)
        box.addLayout(grid)
        self.rs_note = _caption(tr("Render Studio is not here: the points are made without its settings (sky, "
                                   "light, looks)."), grey=True)
        box.addWidget(self.rs_note)
        lay.addWidget(card)

    def _build_floors(self, lay) -> None:
        card = self.floors_card = Card(tr("Floors"), "floors", icon="floor", kind="column")
        box = card.body_layout
        self.floor_list = QListWidget()
        self.floor_list.setIconSize(QSize(14, 14))
        self.floor_list.setMinimumHeight(44)
        self.floor_list.setMaximumHeight(120)
        self.floor_list.setToolTip(tr(
            "A floor is a folder of scenes inside «Visita virtual», with a colour: its points carry it everywhere. "
            "The page lists the points floor by floor."))
        self.floor_list.currentRowChanged.connect(self._floor_picked)
        box.addWidget(self.floor_list)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.floor_add = _button(tr("New"), "floor", tr("Add a floor to the visit (a folder in the Scenes tab)."))
        self.floor_add.clicked.connect(lambda _c=False: self.add_floor())
        self.floor_remove = _button(tr("Remove"), "remove", tr(
            "The floor goes; its scenes stay in «Visita virtual», without a floor."))
        self.floor_remove.clicked.connect(lambda _c=False: self.remove_floor())
        grid.addWidget(self.floor_add, 0, 0)
        grid.addWidget(self.floor_remove, 0, 1)
        box.addLayout(grid)
        row = QHBoxLayout()
        row.setSpacing(4)
        self.floor_name = QLineEdit()
        self.floor_name.setPlaceholderText(tr("Floor name"))
        self.floor_name.editingFinished.connect(self._commit_floor_name)
        row.addWidget(self.floor_name, 1)
        self.floor_color = QToolButton()
        self.floor_color.setFixedSize(28, 28)
        self.floor_color.setIconSize(QSize(16, 16))
        self.floor_color.setToolTip(tr("Colour of the floor: click for the next one."))
        self.floor_color.clicked.connect(lambda _c=False: self._next_color())
        row.addWidget(self.floor_color)
        self.floor_row = QWidget()
        self.floor_row.setLayout(row)
        row.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self.floor_row)
        lay.addWidget(card)

    def _build_map(self, lay) -> None:
        card = self.map_card = Card(tr("Maps"), "map", icon="map", kind="column")
        box = card.body_layout
        self.map_list = QListWidget()
        self.map_list.setIconSize(QSize(14, 14))
        self.map_list.setMinimumHeight(44)
        self.map_list.setMaximumHeight(110)
        self.map_list.setToolTip(tr(
            "A map is a scene (isometric, a section, see-through…) that the page draws the points on. A floor can have "
            "several; each shows the points ticked below."))
        self.map_list.currentRowChanged.connect(self._map_row_picked)
        box.addWidget(self.map_list)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.map_make = _button(tr("Make map"), "make_map", tr(
            "A scene seen from above in isometric, with the model cut at eye height; it goes to the selected floor."))
        self.map_make.clicked.connect(lambda _c=False: self.make_map())
        self.map_show = _button(tr("Show"), "look", tr("The 3D view goes to the map scene."))
        self.map_show.clicked.connect(lambda _c=False: self.show_map())
        grid.addWidget(self.map_make, 0, 0)
        grid.addWidget(self.map_show, 0, 1)
        box.addLayout(grid)
        row = QHBoxLayout()
        row.setSpacing(4)
        row.setContentsMargins(0, 0, 0, 0)
        self.map_combo = _narrow(QComboBox())
        self.map_combo.setToolTip(tr("Use a scene you already have as a map of the selected floor."))
        self.map_combo.activated.connect(self._map_picked)
        row.addWidget(self.map_combo, 1)
        self.map_unset = QToolButton()
        self.map_unset.setFixedSize(28, 28)
        self.map_unset.setIcon(icons.icon("remove"))
        self.map_unset.setIconSize(QSize(16, 16))
        self.map_unset.setToolTip(tr("This scene stops being a map (the scene itself stays)."))
        self.map_unset.clicked.connect(lambda _c=False: self.unset_map())
        row.addWidget(self.map_unset)
        box.addLayout(row)
        self.map_points_label = _caption(tr("Points on the map"))
        box.addWidget(self.map_points_label)
        self.map_points = QListWidget()
        self.map_points.setIconSize(QSize(12, 12))
        self.map_points.setMinimumHeight(70)
        self.map_points.setMaximumHeight(150)
        self.map_points.setToolTip(tr("Tick the points this map shows, whatever their floor."))
        self.map_points.itemChanged.connect(self._map_point_ticked)
        box.addWidget(self.map_points)
        pick = QGridLayout()
        pick.setContentsMargins(0, 0, 0, 0)
        pick.setSpacing(4)
        self.map_all = _button(tr("All"), "points", tr("Show every point on this map."))
        self.map_all.clicked.connect(lambda _c=False: self._map_points_preset(True))
        self.map_own = _button(tr("Its floor"), "floor", tr("Only the points of this map's floor."))
        self.map_own.clicked.connect(lambda _c=False: self._map_points_preset(False))
        pick.addWidget(self.map_all, 0, 0)
        pick.addWidget(self.map_own, 0, 1)
        box.addLayout(pick)
        lay.addWidget(card)

    def _build_export(self, lay) -> None:
        card = self.export_card = Card(tr("Export"), "export", icon="export", kind="column")
        box = card.body_layout
        host = QWidget()
        form = QFormLayout(host)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.title_edit = QLineEdit()
        self.title_edit.editingFinished.connect(lambda: self._commit_visit("title", self.title_edit.text()))
        form.addRow(tr("Title"), self.title_edit)
        self.subtitle_edit = QLineEdit()
        self.subtitle_edit.editingFinished.connect(lambda: self._commit_visit("subtitle", self.subtitle_edit.text()))
        form.addRow(tr("Subtitle"), self.subtitle_edit)
        self.info_edit = CommitText()
        self.info_edit.setFixedHeight(54)
        self.info_edit.setPlaceholderText(tr("Text of the project"))
        self.info_edit.committed.connect(lambda: self._commit_visit("info", self.info_edit.toPlainText()))
        form.addRow(self.info_edit)
        self.theme_combo = _narrow(QComboBox())
        for key, label in THEME_ITEMS:
            self.theme_combo.addItem(tr(label), key)
        self.theme_combo.currentIndexChanged.connect(self._theme_changed)
        form.addRow(tr("Theme"), self.theme_combo)
        self.css_button = _button(tr("CSS file…"), "open_file", tr("Your own style sheet, added after the theme."))
        self.css_button.clicked.connect(lambda _c=False: self._choose_css())
        form.addRow(self.css_button)
        self.open_edit = QLineEdit()
        self.open_edit.setPlaceholderText(tr("Automatic: BIM doors and layers named door, porta, puerta…"))
        self.open_edit.setToolTip(tr(
            "Extra layers the links see through, separated by commas (what is tagged IfcDoor in the BIM panel always "
            "is): a closed door is a way between two points, not a wall. The panoramas still show it."))
        self.open_edit.editingFinished.connect(lambda: self._commit_open_layers())
        form.addRow(tr("Doors"), self.open_edit)

        self.size_combo = _narrow(QComboBox())
        for s in SIZES:
            self.size_combo.addItem(tr("{n} (preview)", n=s) if s == 1024 else str(s), s)
        self.size_combo.setToolTip(tr("Width of each panorama in pixels. 1024 is a quick preview."))
        self.size_combo.currentIndexChanged.connect(
            lambda _i: self._commit_visit("size", self.size_combo.currentData()))
        form.addRow(tr("Resolution"), self.size_combo)
        self.file_edit = QLineEdit()
        self.file_edit.setToolTip(tr("Name of the HTML file."))
        self.file_edit.editingFinished.connect(lambda: self._commit_visit("file_name", self.file_edit.text()))
        form.addRow(tr("File"), self.file_edit)
        box.addWidget(host)
        self.folder_button = _button(tr("Folder…"), "open_file", tr("Where the visit is written."))
        self.folder_button.clicked.connect(lambda _c=False: self._choose_folder())
        box.addWidget(self.folder_button)
        lay.addWidget(card)

    def _build_foot(self, root) -> None:
        foot = QWidget()
        grid = QGridLayout(foot)
        grid.setContentsMargins(6, 4, 6, 2)
        grid.setSpacing(4)
        self.edit_light = _button(tr("Edit light"), "light", tr(
            "Go to the point and open Render Studio's preview from its eye. Set the sky and the light, then press "
            "Update point."))
        self.edit_light.clicked.connect(lambda _c=False: self.edit_light_here())
        self.update_btn = _button(tr("Update point"), "update", tr(
            "The point takes the 3D view as it is now, like «Update scene» in the Scenes tab: where you stand and look (the eye and the direction), the layers, style, shadows and Render Studio settings. It stays a 360° panorama."))
        self.update_btn.clicked.connect(lambda _c=False: self.update_here())
        self.add = _button(tr("Add point"), "add_point", tr("Click the floor of the model to put a point."),
                           checkable=True, height=42, icon=22)
        self.add.clicked.connect(lambda on: self.start_tool() if on else self.stop_tool())
        self.generate = _button(tr("Generate"), "generate", tr("Make the panoramas and the HTML page."),
                                height=42, icon=22)
        self.generate.clicked.connect(lambda _c=False: self.generate_clicked())
        for b in (self.edit_light, self.update_btn, self.add, self.generate, self.look, self.remove):
            b.setStyleSheet("padding: 4px 2px;")       # the two columns of the narrow tray need every pixel
        grid.addWidget(self.edit_light, 0, 0)
        grid.addWidget(self.update_btn, 0, 1)
        grid.addWidget(self.add, 1, 0)
        grid.addWidget(self.generate, 1, 1)
        root.addWidget(foot)
        self.progress = ClickBar()
        self.progress.clicked.connect(self._show_modal)
        self.progress.setToolTip(tr("Click to see the progress window again."))
        self.progress.setRange(0, 1000)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.progress.setVisible(False)
        pad = QWidget()
        pl = QVBoxLayout(pad)
        pl.setContentsMargins(6, 2, 6, 0)
        pl.addWidget(self.progress)
        root.addWidget(pad)
        self.message = _caption()
        self.message.setStyleSheet("color: palette(mid);")
        self.message.setOpenExternalLinks(False)
        self.message.linkActivated.connect(self._open_link)
        self.message.setContentsMargins(8, 2, 8, 6)
        root.addWidget(self.message)

    # ---- refreshing -----------------------------------------------------------------------
    def _point_rows(self, scene) -> list:
        """``[(point id or None, text, colour)]``: the points in the visit's order, with a header row (id ``None``) before each
        floor's when there are floors."""
        floors = {f.id: f for f in P.floors(scene)}
        rows, last = [], None
        for n, v in enumerate(P.point_views(scene), 1):
            fid = P.floor_of(v) if P.floor_of(v) in floors else ""
            if floors and fid != last:
                rows.append((None, floors[fid].name if fid else tr("No floor"), floors[fid].color if fid else ""))
                last = fid
            rows.append((P.data_of(v).get("id"), f"{n}  {P.data_of(v).get('nom') or v.name}",
                         floors[fid].color if fid else ""))
        return rows

    def refresh(self, *_a) -> None:
        """Show the document as it is now (called after any edit, undo, tab change)."""
        if self._loading:
            return
        self._loading = True
        try:
            scene = self.scene
            views = P.point_views(scene)
            rows = self._point_rows(scene)
            keep = self.current_id()
            if rows != self._rows:
                self.list.clear()
                for pid, label, color in rows:
                    item = QListWidgetItem(label)
                    item.setData(Qt.UserRole, pid)
                    item.setIcon(_chip(color) if pid is not None or color else QIcon())
                    if pid is None:
                        item.setFlags(Qt.ItemIsEnabled)          # a header: nothing to select
                        font = item.font()
                        font.setBold(True)
                        item.setFont(font)
                    self.list.addItem(item)
                ids = [r[0] for r in rows if r[0] is not None]
                want = ids.index(keep) if keep in ids else (0 if ids else -1)
                at = [i for i, r in enumerate(rows) if r[0] is not None]
                self.list.setCurrentRow(at[want] if want >= 0 else -1)
            self._rows = rows
            self._warn_lost(views)
            self._load_editors()
            self.labels.refresh()
            self._refresh_floors(scene)
            self._refresh_map(scene)
            self._refresh_export(scene)
            self.rs_note.setVisible(not self._render_studio_here())
            self._enable()
        finally:
            self._loading = False

    def _warn_lost(self, views) -> None:
        now = {P.data_of(v).get("id"): P.data_of(v).get("nom") or v.name for v in views}
        gone = [name for pid, name in self._known.items() if pid not in now]
        self._known = now
        if gone and self._rows is not None:
            self.say(tr("The scene of {names} is gone (deleted outside this tab, or the add was undone).",
                        names=", ".join(f"«{g}»" for g in gone)), warn=True)

    def _load_editors(self) -> None:
        view = self._current_view()
        d = P.data_of(view) if view is not None else {}
        name = d.get("nom") or (view.name if view is not None else "")
        if self.name_edit.text() != name and not self.name_edit.hasFocus():
            self.name_edit.setText(name)
        text = d.get("text") or ""
        if self.text_edit.toPlainText() != text and not self.text_edit.hasFocus():
            self.text_edit.setPlainText(text)

        if view is not None:
            self.eye_box.blockSignals(True)
            self.eye_box.setValue(P.point_alt(view))
            self.eye_box.blockSignals(False)
        self._load_links(view, d)

    def _link_state(self, d, oid) -> str:
        if oid in (d.get("enllacos_manuals") or ()):
            return "always"
        return "never" if oid in (d.get("enllacos_exclosos") or ()) else "auto"

    def _link_text(self, view, other_view, state) -> str:
        name = P.data_of(other_view).get("nom") or other_view.name
        words = {"auto": tr("Automatic"), "always": tr("Always"), "never": tr("Never")}[state]
        if state == "auto":                          # what is cheap to know: how far it is (seen-or-not needs the rays)
            dist = math.dist(P.eye_of(view), P.eye_of(other_view))
            words += " · " + (tr("{d} m, too far", d=f"{dist:.0f}") if dist > float(self.settings.max_dist)
                              else tr("{d} m", d=f"{dist:.0f}"))
        return f"{name}\n{words}"

    def _load_links(self, view, d) -> None:
        mine = d.get("id")
        bar = self.links_list.verticalScrollBar()
        scroll = bar.value()
        self.links_list.blockSignals(True)
        self.links_list.clear()
        for v in P.point_views(self.scene):
            other = P.data_of(v)
            if view is None or other.get("id") == mine:
                continue
            state = self._link_state(d, other.get("id"))
            item = QListWidgetItem(self._link_text(view, v, state))
            item.setData(Qt.UserRole, other.get("id"))
            item.setData(Qt.UserRole + 1, state)
            item.setIcon(icons.icon("link_" + state))
            self.links_list.addItem(item)
        self.links_list.blockSignals(False)
        bar.setValue(scroll)
        names = P.visit_data(self.scene).get("open_layers")
        text = ", ".join(names) if names else ""
        if self.open_edit.text() != text and not self.open_edit.hasFocus():
            self.open_edit.setText(text)

    def _cycle_link(self, item) -> None:
        """A click on a row (its name too) goes Automatic → Always → Never → Automatic; one undo step each."""
        view = self._current_view()
        if view is None or self._loading:
            return
        oid, state = item.data(Qt.UserRole), item.data(Qt.UserRole + 1)
        new = LINK_STATES[(LINK_STATES.index(state) + 1) % len(LINK_STATES)]
        d = P.data_of(view)
        manual = [i for i in (d.get("enllacos_manuals") or ()) if i != oid] + ([oid] if new == "always" else [])
        excluded = [i for i in (d.get("enllacos_exclosos") or ()) if i != oid] + ([oid] if new == "never" else [])
        if P.set_point(self.history, self.scene, view, links_manual=manual, links_excluded=excluded):
            self._done()

    def _commit_open_layers(self) -> None:
        if self._loading:
            return
        names = [n.strip() for n in self.open_edit.text().split(",") if n.strip()]
        self._commit_visit("open_layers", names or None)

    def _refresh_floors(self, scene) -> None:
        floors = P.floors(scene)
        ids = [f.id for f in floors]
        if self._floor not in ids:
            self._floor = ids[0] if ids else ""
        views = P.point_views(scene)
        n_pts = {f.id: sum(1 for v in views if P.floor_of(v) == f.id) for f in floors}
        n_maps = {f.id: sum(1 for v in P.map_views(scene) if P.floor_of(v) == f.id) for f in floors}
        self.floor_list.blockSignals(True)
        self.floor_list.clear()
        for f in floors:
            item = QListWidgetItem(f"{f.name}\n" + _count(n_pts[f.id], "{n} point", "{n} points") + " · "
                                   + _count(n_maps[f.id], "{n} map", "{n} maps"))
            item.setData(Qt.UserRole, f.id)
            item.setIcon(_chip(f.color, 14))
            self.floor_list.addItem(item)
        self.floor_list.setCurrentRow(ids.index(self._floor) if self._floor in ids else -1)
        self.floor_list.setFixedHeight(min(3, max(1, len(ids))) * 40 + 6)
        self.floor_list.blockSignals(False)
        cur = self._current_view()
        here = P.floor_of(cur) if cur is not None else ""
        self.point_floor.blockSignals(True)
        self.point_floor.clear()
        self.point_floor.addItem(_chip(""), tr("No floor"), "")
        for f in floors:
            self.point_floor.addItem(_chip(f.color), f.name, f.id)
        self.point_floor.setCurrentIndex(max(0, self.point_floor.findData(here)))
        self.point_floor.blockSignals(False)
        for w in (self.point_floor, self.point_floor_label):
            w.setVisible(bool(ids))
        for w in (self.floor_list, self.floor_row, self.floor_remove):
            w.setVisible(bool(ids))
        sel = next((f for f in floors if f.id == self._floor), None)
        self.floor_color.setIcon(_chip(sel.color if sel else "", 16))
        name = sel.name if sel else ""
        if self.floor_name.text() != name and not self.floor_name.hasFocus():
            self.floor_name.setText(name)

    def _refresh_map(self, scene) -> None:
        maps = P.map_views(scene)
        ids = [P.map_id(v) for v in maps]
        if self._map not in ids:
            own = next((P.map_id(v) for v in maps if P.floor_of(v) == self._floor), None)
            self._map = own or (ids[0] if ids else "")
        colors = {f.id: f.color for f in P.floors(scene)}
        self.map_list.blockSignals(True)
        self.map_list.clear()
        for v in maps:
            n = len(P.map_point_ids(scene, v))
            item = QListWidgetItem(f"{v.name}\n" + _count(n, "{n} point", "{n} points"))
            item.setData(Qt.UserRole, P.map_id(v))
            item.setIcon(_chip(colors.get(P.floor_of(v), ""), 14))
            self.map_list.addItem(item)
        self.map_list.setCurrentRow(ids.index(self._map) if self._map in ids else -1)
        self.map_list.setFixedHeight(min(3, max(1, len(ids))) * 40 + 6)
        self.map_list.blockSignals(False)
        self.map_combo.blockSignals(True)
        self.map_combo.clear()
        self.map_combo.addItem(tr("Use another scene…"), None)
        for v in scene.saved_views:
            if not P.is_point(v) and not P.is_map(v):
                self.map_combo.addItem(v.name, v.name)
        self.map_combo.setCurrentIndex(0)
        self.map_combo.blockSignals(False)
        self._refresh_map_points(scene)

    def _current_map(self):
        return next((v for v in P.map_views(self.scene) if P.map_id(v) == self._map), None)

    def _refresh_map_points(self, scene) -> None:
        view = self._current_map()
        shown = set(P.map_point_ids(scene, view)) if view is not None else set()
        self.map_points.blockSignals(True)
        self.map_points.clear()
        if view is not None:
            for pid, label, color in self._point_rows(scene):
                item = QListWidgetItem(label)
                item.setData(Qt.UserRole, pid)
                if pid is None:
                    item.setFlags(Qt.ItemIsEnabled)
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setIcon(_chip(color))
                else:
                    item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
                    item.setCheckState(Qt.Checked if pid in shown else Qt.Unchecked)
                    item.setIcon(_chip(color))
                self.map_points.addItem(item)
        self.map_points.blockSignals(False)
        for w in (self.map_points, self.map_points_label, self.map_all, self.map_own):
            w.setVisible(view is not None)

    def _refresh_export(self, scene) -> None:
        d = P.visit_data(scene)
        for edit, key in ((self.title_edit, "title"), (self.subtitle_edit, "subtitle"),
                          (self.file_edit, "file_name")):
            value = str(d.get(key) or ("visita.html" if key == "file_name" else ""))
            if edit.text() != value and not edit.hasFocus():
                edit.setText(value)
        info = str(d.get("info") or "")
        if self.info_edit.toPlainText() != info and not self.info_edit.hasFocus():
            self.info_edit.setPlainText(info)
        i = self.theme_combo.findData(d.get("theme", "clar"))
        self.theme_combo.blockSignals(True)
        self.theme_combo.setCurrentIndex(max(0, i))
        self.theme_combo.blockSignals(False)
        self.css_button.setVisible(self.theme_combo.currentData() == "custom")
        self.css_button.setText(Path(self.settings.css_path).name if self.settings.css_path else tr("CSS file…"))
        j = self.size_combo.findData(int(d.get("size") or 2048))
        self.size_combo.blockSignals(True)
        self.size_combo.setCurrentIndex(max(0, j))
        self.size_combo.blockSignals(False)
        folder = Path(self.settings.out_dir).name if self.settings.out_dir else ""
        self.folder_button.setText(folder or tr("Folder…"))

    def _enable(self) -> None:
        busy = self._worker is not None
        self.scroll.setEnabled(not busy)
        has = self._current_view() is not None and not busy
        for b in (self.look, self.remove, self.edit_light, self.update_btn):
            b.setEnabled(has)
        view = self._current_view()
        same = [P.data_of(v).get("id") for v in P.point_views(self.scene) if view is not None and P.floor_of(v) == P.floor_of(view)]
        at = same.index(P.data_of(view).get("id")) if view is not None and P.data_of(view).get("id") in same else -1
        self.up_btn.setEnabled(has and at > 0)
        self.down_btn.setEnabled(has and 0 <= at < len(same) - 1)
        self.add.setEnabled(not busy)
        self.labels.enable()
        self.map_make.setEnabled(not busy)
        has_map = self._current_map() is not None and not busy
        self.map_show.setEnabled(has_map)
        self.map_unset.setEnabled(has_map)
        self.generate.setEnabled(True)
        self.generate.setText(tr("Cancel") if busy else tr("Generate"))
        self.generate.setIcon(icons.icon("cancel" if busy else "generate"))

    def _render_studio_here(self) -> bool:
        """Is Render Studio part of this IngeTrazo? (Its panel is built when first needed, so ask for its tab.)"""
        try:
            if self.app.window.extension_panels().get("extension_render_studio") is not None:
                return True
        except Exception:  # noqa: BLE001
            pass
        try:
            from core import scene_extras
            return P.RS_KEY in getattr(scene_extras, "_hooks", {})
        except ImportError:
            return False

    # ---- the list --------------------------------------------------------------------------
    def _selected(self, _row) -> None:
        if self._loading:
            return
        view = self._current_view()
        floor = P.floor_of(view) if view is not None else ""
        if floor and floor != self._floor:                  # the floor you work on follows the point you pick
            self._floor = floor
            self.refresh()
            return
        self._load_editors()
        self._refresh_floors(self.scene)
        self._enable()
        self.app.viewport.update()

    def move_in_order(self, step: int) -> None:
        view = self._current_view()
        if view is not None and P.move_in_order(self.history, self.scene, view, step):
            self._done()

    def _commit_point(self) -> None:
        view = self._current_view()
        if view is None or self._loading:
            return
        d = P.data_of(view)
        name, text = self.name_edit.text().strip(), self.text_edit.toPlainText()
        if name == (d.get("nom") or view.name) and text == (d.get("text") or ""):
            return
        if P.set_point(self.history, self.scene, view, name=name or None, text=text):
            self._done()

    def _eye_changed(self, value) -> None:
        """The eye height of the selected point (and of the ones you add next)."""
        if self._loading:
            return
        self.settings.eye_height = float(value)
        self.settings.save()
        view = self._current_view()
        if view is not None and P.set_point_height(self.history, self.scene, view, float(value)):
            self._done()

    # ---- the actions on a point ------------------------------------------------------------
    def _show_scene(self, view) -> None:
        tray = getattr(getattr(self.app, "window", None), "tray", None)
        scenes = getattr(tray, "scenes", None)
        if scenes is not None and hasattr(scenes, "show_view"):
            scenes.show_view(view)
        else:
            view.apply(self.scene, self.app.viewport.camera)
            self._done()

    def look_from_here(self) -> None:
        view = self._current_view()
        if view is not None:
            self._show_scene(view)
            self.say(tr("You are at the eye of «{name}».", name=P.data_of(view).get("nom") or view.name))

    def update_here(self) -> None:
        view = self._current_view()
        cam = self.app.viewport.camera
        if view is None:
            return
        if not getattr(cam, "perspective", True):
            self.say(tr("Stand at the point first: the view is not in perspective (Camera ▸ Position Camera)."),
                     warn=True)
            return
        self._studio_panel()
        if P.update_point(self.history, self.scene, view, cam):
            self._done()
            self.say(tr("«{name}» updated: where you stand and look, layers, style and light.", name=P.data_of(view).get("nom") or view.name))

    def remove_point(self) -> None:
        view = self._current_view()
        if view is None:
            return
        name = P.data_of(view).get("nom") or view.name
        if not self._confirm(tr("Delete the point «{name}» and its scene?", name=name)):
            return
        if P.remove_point(self.history, self.scene, view):
            self._known.pop(P.data_of(view).get("id"), None)       # we did it: no warning
            self._done()
            self.say(tr("«{name}» removed (Undo brings it back).", name=name))

    def _confirm(self, text: str) -> bool:
        return QMessageBox.question(self, tr("Visita virtual"), text) == QMessageBox.Yes

    def _studio_panel(self):
        """Render Studio's panel (built when asked), or None."""
        try:
            dock = self.app.window.extension_panels().get("extension_render_studio")
            maker = getattr(dock.widget(), "studio_panel", None) if dock is not None else None
            return maker() if callable(maker) else None
        except Exception:  # noqa: BLE001 - not here, or it could not be built
            return None

    def edit_light_here(self) -> None:
        view = self._current_view()
        if view is None:
            return
        self._show_scene(view)
        panel = self._studio_panel()
        if panel is None or not hasattr(panel, "open_preview"):
            self.say(tr("Render Studio is not here. Set the light with the usual preview, then press Update point."),
                     warn=True)
            return
        if panel.open_preview() is None:
            self.say(tr("Render Studio could not open its preview (is Blender found?)."), warn=True)
            return
        self.say(tr("Set the sky and the light in the preview; then press Update point."))

    # ---- the add tool ----------------------------------------------------------------------
    def start_tool(self) -> None:
        vp = self.app.viewport
        if vp.active_tool is not self.tool:
            vp.set_active_tool(self.tool)
        self.add.setChecked(True)
        self.tool.refresh_hint(vp)
        vp.setFocus()

    def stop_tool(self) -> None:
        vp = self.app.viewport
        if vp.active_tool is not self.tool:
            self.add.setChecked(False)
            return
        go = getattr(self.app.window, "_activate_tool", None)
        if callable(go):
            go("select")
        else:
            vp.set_active_tool(None)

    def _tool_state(self, active: bool) -> None:
        self.add.setChecked(active)

    def _tool_add(self, viewport, base, look_at) -> None:
        self._studio_panel()                 # its settings are kept in the scene only once its panel is built
        view = P.add_point(self.history, self.scene, viewport.camera, base, look_at, alt=self.settings.eye_height,
                           floor=self._floor)
        if view is None:
            self.say(tr("The point could not be made."), warn=True)
            return
        pid = P.data_of(view).get("id")
        self._done()
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == pid:
                self.list.setCurrentRow(i)
        note = "" if P.has_render_studio(view) else " " + tr("Render Studio is not here: no 360° settings kept.")
        self.say(tr("Point «{name}» added.", name=P.data_of(view).get("nom")) + note)

    # ---- the map ---------------------------------------------------------------------------
    def make_map(self) -> None:
        self._studio_panel()
        view = P.make_map(self.history, self.scene, self.app.viewport.camera, alt=self.settings.eye_height,
                          floor=self._floor)
        if view is None:
            self.say(tr("The map scene could not be made."), warn=True)
            return
        self._map = P.map_id(view)
        self._done()
        self.say(tr("Map scene «{name}» made: isometric, cut at eye height.", name=view.name))

    def _map_picked(self, index) -> None:
        name = self.map_combo.itemData(index)
        view = next((v for v in self.scene.saved_views if v.name == name), None)
        if view is not None and P.choose_map(self.history, self.scene, view, self._floor):
            self._map = P.map_id(view)
            self._done()

    def _map_row_picked(self, row) -> None:
        if self._loading or row < 0:
            return
        self._map = self.map_list.item(row).data(Qt.UserRole)
        self._refresh_map_points(self.scene)
        self._enable()

    def unset_map(self) -> None:
        view = self._current_map()
        if view is not None and P.unset_map(self.history, self.scene, view):
            self._map = ""
            self._done()

    def _map_point_ticked(self, item) -> None:
        view = self._current_map()
        pid = item.data(Qt.UserRole)
        if view is None or self._loading or pid is None:
            return
        if P.toggle_map_point(self.history, self.scene, view, pid, item.checkState() == Qt.Checked):
            self._done()

    def _map_points_preset(self, everyone: bool) -> None:
        view = self._current_map()
        if view is not None and P.set_map_points(self.history, self.scene, view, None, everyone=everyone):
            self._done()

    def _map_picked(self, index) -> None:
        name = self.map_combo.itemData(index)
        view = next((v for v in self.scene.saved_views if v.name == name), None)
        if view is not None and P.choose_map(self.history, self.scene, view, self._floor):
            self._done()

    # ---- the floors ------------------------------------------------------------------------
    def add_floor(self) -> None:
        fid = P.add_floor(self.history, self.scene)
        if not fid:
            self.say(tr("The floor could not be made."), warn=True)
            return
        self._floor = fid
        self._done()
        self.say(tr("Floor added. The points and the map you make now go to it."))

    def remove_floor(self) -> None:
        if self._floor and self._confirm(tr("Remove this floor? Its scenes stay, without a floor.")):
            if P.remove_floor(self.history, self.scene, self._floor):
                self._floor = ""
                self._done()

    def _floor_picked(self, row) -> None:
        if self._loading or row < 0:
            return
        self._floor = self.floor_list.item(row).data(Qt.UserRole) or ""
        view = self._current_map()
        if view is None or P.floor_of(view) != self._floor:      # its map comes forward
            own = next((v for v in P.map_views(self.scene) if P.floor_of(v) == self._floor), None)
            if own is not None:
                self._map = P.map_id(own)
        self._loading = True
        try:
            self._refresh_floors(self.scene)
            self._refresh_map(self.scene)
            self._enable()
        finally:
            self._loading = False

    def _next_color(self) -> None:
        if self._floor and P.set_floor_color(self.history, self.scene, self._floor,
                                             P.next_floor_color(self.scene, self._floor)):
            self._done()

    def _commit_floor_name(self) -> None:
        if self._loading or not self._floor:
            return
        name = self.floor_name.text().strip()
        if name and name != next((f.name for f in P.floors(self.scene) if f.id == self._floor), name):
            if P.rename_floor(self.history, self.scene, self._floor, name):
                self._done()

    def _point_floor_picked(self, _i) -> None:
        view = self._current_view()
        floor = self.point_floor.currentData() or ""
        if view is not None and floor != P.floor_of(view) and P.set_point_floor(self.history, self.scene, view, floor):
            self._done()

    def show_map(self) -> None:
        view = self._current_map()
        if view is not None:
            self._show_scene(view)

    # ---- the visit's data ------------------------------------------------------------------
    def _commit_visit(self, key: str, value) -> None:
        if self._loading:
            return
        if key == "file_name":
            value = flow.safe_file_name(value)
        if P.set_visit(self.history, self.scene, **{key: value}):
            if key == "file_name" and self.file_edit.text() != value:
                self.file_edit.setText(value)
            self.app.viewport.update()

    def _theme_changed(self, _i) -> None:
        self.css_button.setVisible(self.theme_combo.currentData() == "custom")
        self._commit_visit("theme", self.theme_combo.currentData())

    def _choose_css(self) -> None:
        path, _f = QFileDialog.getOpenFileName(self, tr("CSS file…"), self.settings.css_path, "CSS (*.css)")
        if path:
            self.settings.css_path = path
            self.settings.save()
            self.css_button.setText(Path(path).name)

    def _choose_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, tr("Folder…"), self.settings.out_dir or str(Path.home()))
        if path:
            self.settings.out_dir = path
            self.settings.save()
            self.folder_button.setText(Path(path).name)

    # ---- Generate --------------------------------------------------------------------------
    def _flush(self) -> None:
        """Whatever is half typed goes into the document before it is read."""
        self._commit_point()
        self.labels.flush()
        self._commit_visit("title", self.title_edit.text())
        self._commit_visit("subtitle", self.subtitle_edit.text())
        self._commit_visit("info", self.info_edit.toPlainText())

    def generate_clicked(self) -> None:
        if self._worker is not None:
            self._cancel.set()
            self.say(tr("Cancelling…"))
            return
        self._flush()
        if not P.point_views(self.scene):
            self.say(tr("There are no points yet. Add one with «Add point»."), warn=True)
            return
        self._made_maps = []
        if P.floors_without_map(self.scene):             # a floor with points and no map gets its own (one undo step)
            self._studio_panel()
            self._made_maps = P.ensure_floor_maps(self.history, self.scene, self.app.viewport.camera,
                                                  alt=self.settings.eye_height)
            if self._made_maps:
                self._done()
        visit = P.to_visit(self.scene)
        if not visit.points:
            self.say(tr("There are no points yet. Add one with «Add point»."), warn=True)
            return
        if not self.settings.out_dir:
            self._choose_folder()
            if not self.settings.out_dir:
                return
        d = P.visit_data(self.scene)
        theme = d.get("theme", "clar")
        css = Path(self.settings.css_path) if (theme == "custom" and self.settings.css_path) else None
        if theme == "custom" and css is None:
            self.say(tr("Choose your CSS file, or another theme."), warn=True)
            return
        opts = flow.Options(out_dir=Path(self.settings.out_dir), file_name=d.get("file_name") or "visita.html",
                            size=int(d.get("size") or 2048), theme=theme, css_extra=css,
                            quality=int(self.settings.quality), max_dist=float(self.settings.max_dist),
                            max_links=int(self.settings.max_links), lang=self._lang(),
                            open_layers=d.get("open_layers") or None)
        self._cancel.clear()
        deps, app = self.deps, self.app

        def run(progress):
            return flow.generate(app, visit, opts, progress=progress, cancelled=self._cancel.is_set,
                                 deps=deps or flow.Deps())

        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.say(tr("Starting…"))
        from .progress import GenerateDialog
        self._t0 = time.monotonic()
        self._dialog = GenerateDialog(self.window() or self, on_cancel=self._cancel.set, on_hidden=self._modal_hidden)
        self._worker = True                         # busy: only Cancel works until it ends
        self._lock_window(True)
        self._enable()
        self._pending = run
        if self.deferred:
            QTimer.singleShot(0, self._run_flow)
        else:
            self._run_flow()

    def _run_flow(self) -> None:
        """The flow, in the interface's thread (``panos`` exports the model and keeps the events going while Blender
        works, so the window answers and Cancel is heard)."""
        run, self._pending = self._pending, None
        try:
            out, error = run(self._on_progress), None
        except BaseException as exc:  # noqa: BLE001 - said in the message line, never raised into Qt
            out, error = None, exc
        self._on_finished(out, error)

    def _lang(self) -> str:
        from . import texts
        try:
            return str(texts.LANGUAGE() or "en").lower()[:2]
        except Exception:  # noqa: BLE001
            return "en"

    def _on_progress(self, fraction: float, text: str) -> None:
        fraction = max(0.0, min(1.0, fraction))
        self.progress.setValue(int(fraction * 1000))
        words = tr(text) if text else ""
        if self._dialog is not None:
            self._dialog.update_to(fraction, words)
        if self._dialog is None or not self._dialog.isVisible():       # hidden: the panel says how far it is
            from .progress import left_text
            parts = [f"{int(fraction * 100)} %", words, left_text(fraction, time.monotonic() - self._t0)]
            self.say(f'<a href="show:modal">{" · ".join(x for x in parts if x)}</a>')
        else:
            self.say(words)
        QApplication.processEvents()                # the bar moves and Cancel is heard

    def _modal_hidden(self) -> None:
        self.say(f'<a href="show:modal">{int(self.progress.value() / 10)} % · {tr("Working in the background. Click to see it.")}</a>')

    def _show_modal(self) -> None:
        if self._dialog is not None:
            self._dialog.show()
            self._dialog.raise_()
            self._dialog.activateWindow()

    def _lock_window(self, on: bool) -> None:
        """While the model is exported the document must not change under the flow: the 3D view, the menus and the tool bars
        of the main window are switched off (the tray stays on: it has Cancel and the progress)."""
        win = getattr(self.app, "window", None)
        if win is None:
            return
        if on:
            self._locked = []
            try:
                from PySide6.QtWidgets import QMenuBar, QToolBar
                parts = [w for w in (getattr(win, "centralWidget", lambda: None)(),) if w is not None]
                parts += win.findChildren(QToolBar) + win.findChildren(QMenuBar)
                for w in parts:
                    if w.isEnabled() and not w.isAncestorOf(self) and w is not self:
                        w.setEnabled(False)
                        self._locked.append(w)
            except Exception:  # noqa: BLE001 - an unusual window: the dialog's own warning is all there is
                pass
        else:
            for w in getattr(self, "_locked", []):
                try:
                    w.setEnabled(True)
                except RuntimeError:       # the widget is gone
                    pass
            self._locked = []

    def _on_finished(self, result, error) -> None:
        self._worker = None
        self._lock_window(False)
        self.progress.setVisible(False)
        if self._dialog is not None:
            self._dialog.finish()
            self._dialog = None
        if error is not None:
            if isinstance(error, flow.Cancelled):
                self.say(tr("Cancelled. What was already rendered is kept for next time."))
            elif isinstance(error, flow.FlowError):
                self.say(tr(error.key, **error.values), warn=True)
            else:
                self.say(tr("It failed: {error}", error=str(error) or type(error).__name__), warn=True)
        else:
            self._last_html = result.html
            text = tr("Done: {file}", file=result.html.name) + " · " \
                + f'<a href="open:file">{tr("Open")}</a> · <a href="open:folder">{tr("Open folder")}</a>'
            if self._made_maps:
                text += "<br>" + tr("Maps made for the floors that had none: {names}.", names=", ".join(f"«{n}»" for n in self._made_maps))
            for key, values in result.warnings:
                text += f'<br><span style="color:{_WARN}">{tr(key, **values)}</span>'
            self.say(text)
        self._enable()

    def _open_link(self, link: str) -> None:
        if link == "show:modal":
            self._show_modal()
            return
        if self._last_html is None:
            return
        target = Path(self._last_html)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target if link == "open:file" else target.parent)))

    # ---- markers in the viewport -----------------------------------------------------------
    def _show_points_toggled(self, on: bool) -> None:
        self.settings.show_markers = bool(on)
        self.settings.save()
        self.app.viewport.update()

    def _markers_wanted(self) -> bool:
        """The switch is on and this tab is not hidden behind another one."""
        return bool(self.settings.show_markers) and (self.parentWidget() is None or self.isVisibleTo(self.window()))

    def showEvent(self, ev) -> None:  # noqa: N802 (Qt)
        super().showEvent(ev)
        self.app.viewport.update()

    def hideEvent(self, ev) -> None:  # noqa: N802 (Qt)
        super().hideEvent(ev)
        self.app.viewport.update()

    def _install_overlay(self) -> None:
        try:
            self.app.add_overlay(self._draw_markers)
        except Exception:  # noqa: BLE001 - an old IngeTrazo: no overlays; the points still work
            pass

    def _draw_markers(self, viewport, painter) -> None:
        import numpy as np
        from PySide6.QtCore import QPointF, QRectF
        from PySide6.QtGui import QColor, QPen
        scene = getattr(viewport, "scene", None)
        if scene is None or not self._markers_wanted():
            return
        views = P.point_views(scene)
        if not views:
            return
        eyes = np.array([P.eye_of(v) for v in views], dtype=float)
        floors = eyes.copy()
        floors[:, 2] -= np.array([float(P.data_of(v).get("alt_ull") or P.DEFAULT_EYE) for v in views])
        ex, ey, front = self.app.world_to_pixels(eyes)
        fx, fy, _ff = self.app.world_to_pixels(floors)
        accent = icons._accent()
        current = self.current_id()
        painter.setRenderHint(painter.RenderHint.Antialiasing, True)
        for i, v in enumerate(views):
            if not front[i]:
                continue
            on = P.data_of(v).get("id") == current
            pen = QPen(accent, 1.5)
            painter.setPen(pen)
            painter.drawLine(QPointF(fx[i], fy[i]), QPointF(ex[i], ey[i]))
            r = 10 if on else 8
            fill = QColor(accent)
            fill.setAlpha(255 if on else 190)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            painter.drawEllipse(QPointF(ex[i], ey[i]), r, r)
            painter.setPen(QColor(255, 255, 255))
            font = painter.font()
            font.setBold(True)
            font.setPixelSize(11)
            painter.setFont(font)
            painter.drawText(QRectF(ex[i] - r, ey[i] - r, 2 * r, 2 * r), Qt.AlignCenter, str(i + 1))
