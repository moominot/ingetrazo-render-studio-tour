# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Render Studio 360 Tour» tab: three cards (Points · Map · Export) and a foot."""
from __future__ import annotations

import threading
import time
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QProgressBar,
                               QScrollArea, QSizePolicy, QToolButton, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import flow, icons, points as P, wheel_guard
from .settings import SIZES, Settings
from .texts import tr
from .actions_panel import ActionsCard
from .labels_panel import LabelsCard
from .tool import AddPointTool
from . import labels as L, rich_text as R
from .dialogs import InfoDialog, MapPointsDialog, PointDialog, VisitDialog, ZoneDialog
from .ui import Card, CentredButton, flat_style
from .zone_tree import ID, KIND, MAP_COL, MAP_STATE, ZoneTree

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


def _zones_help_text() -> str:
    """What the extension does and the steps to a visit, very short (shown while there is no zone yet)."""
    steps = (tr("Add a zone (a floor or an area)."),
             tr("Add points: click the floor and drag to aim."),
             tr("Optional: labels, and a map for each zone."),
             tr("Press «Generate» and share the file."))
    items = "".join(f"<li style='margin-bottom:4px'>{t}</li>" for t in steps)
    return (f"<p><b>{tr('A 360° visit of your model, in a single HTML file.')}</b></p>"
            f"<ol style='margin-left:-18px'>{items}</ol>")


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
        self._pending_sel = None               # (kind, id) the tree selects when it is next shown from the document
        self._folded: set = set()              # ids of the zones folded in the tree
        self._made_maps: list = []             # the maps Generate made for floors that had none
        self.settings.load()
        self._loading = False
        self._rows: list = []                  # [(id, label)] shown in the list
        self._known: dict = {}                 # id -> name, as of the last refresh
        self._worker = None
        self._session = None                   # Render Studio's window opened as the tool of a point (host API), or None
        self._session_pid = None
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
        self.labels = LabelsCard(self)          # the labels: the tool, the marks, the eye (labels_panel.py)
        self.actions = ActionsCard(self)        # the actions: other pictures of a point (actions_panel.py)
        self._build_zones(lay)
        self._page_lay = lay
        self._build_export(lay)                 # Export keeps its own height, right under Zones, which has the room
        lay.addStretch(0)                       # (takes the free room only while Zones is folded)
        self._balance_room()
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

    def say(self, text: str, warn: bool = False) -> None:
        self.message.setText(f'<span style="color:{_WARN}">{text}</span>' if warn else text)

    # ---- the cards ------------------------------------------------------------------------
    # ---- the cards ------------------------------------------------------------------------
    def _tool_button(self, icon_key: str, tip: str, checkable: bool = False, big: bool = False) -> QToolButton:
        """An icon-only button of the toolbars: ``big`` for the ones that matter most (new zone, point, label)."""
        b = QToolButton()
        b.setIcon(icons.icon(icon_key))
        b.setIconSize(QSize(24, 24) if big else QSize(18, 18))
        b.setToolTip(tip)
        b.setCheckable(checkable)
        b.setMinimumHeight(38 if big else 28)
        b.setStyleSheet("padding: 4px 2px;")           # five of them side by side in the narrow tray
        b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        return b

    def _build_zones(self, lay) -> None:
        card = self.zones_card = Card(tr("Zones"), "zones", icon="floor", kind="column")
        box = card.body_layout
        self.tree = ZoneTree()
        self.tree.setMinimumHeight(96)
        self.tree.setToolTip(tr(
            "The zones of the visit, their points and the labels each point sees, in the order of the page. Drag to "
            "reorder, or to move a point to another zone. Double click: rename a zone, edit a point or a label. Right "
            "column: on a zone, its map; on a point, whether it shows on the map of the zone you work on; on a label, "
            "whether it is shown (eye)."))
        self.tree.currentItemChanged.connect(self._selected)
        self.tree.itemDoubleClicked.connect(self._double_clicked)
        self.tree.itemChanged.connect(self._renamed)
        self.tree.itemExpanded.connect(lambda it: self._expanded(it, True))
        self.tree.itemCollapsed.connect(lambda it: self._expanded(it, False))
        self.tree.moved.connect(self._dropped)
        self.tree.map_clicked.connect(self._map_clicked)
        self.tree.nudge.connect(self.move_in_order)
        self.tree.delete_pressed.connect(self.remove_selected)
        # what the extension does, while there is no zone yet (in the tree's place when the tree is empty, above it otherwise)
        self.zones_help = _caption(_zones_help_text())
        self.zones_help.setTextFormat(Qt.RichText)
        self.zones_help.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.zones_help.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        self.zones_help.hide()
        box.addWidget(self.zones_help)
        box.addWidget(self.tree, 1)             # the tree takes all the height the card is given
        # the main buttons, big: new zone, new point, new label
        main = QHBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(4)
        self.zone_add = self._tool_button("add_zone", tr("Add a zone to the visit (a folder in the Scenes tab)."), big=True)
        self.zone_add.clicked.connect(lambda _c=False: self.add_floor())
        self.add = self._tool_button("add_point", tr(
            "Add a point to the selected zone: click the floor of the model, drag to say where it looks."),
            checkable=True, big=True)
        self.add.clicked.connect(lambda on: self.start_tool() if on else self.stop_tool())
        self.labels.add.setIconSize(QSize(24, 24))
        self.labels.add.setMinimumHeight(38)
        self.actions.add.setIconSize(QSize(24, 24))
        self.actions.add.setMinimumHeight(38)
        for b in (self.zone_add, self.add, self.labels.add, self.actions.add):
            main.addWidget(b)
        box.addLayout(main)
        # the others, smaller; «Update point» only when a point is selected
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(4)
        self.update_btn = self._tool_button("update", tr(
            "The point takes the 3D view as it is now, like «Update scene» in the Scenes tab: where you stand and look (the "
            "eye and the direction), the layers, style, shadows and Render Studio settings. It stays a 360° panorama."))
        self.update_btn.clicked.connect(lambda _c=False: self.update_here())
        self.edit_btn = self._tool_button("edit", tr(
            "Edit the selected point (name, zone, eye height, text, links, doors), zone (name, colour) or label (text, "
            "icon, pictures)."))
        self.edit_btn.clicked.connect(lambda _c=False: self.edit_selected())
        self.look = self._tool_button("move", tr(
            "The 3D view goes to the eye of the selected point, to the map of the selected zone or to the selected label."))
        self.look.clicked.connect(lambda _c=False: self.look_selected())
        self.preview_btn = self._tool_button("preview", tr(
            "Adjust the look with Render Studio's preview: the style, the lights and the materials of the selected point (from "
            "its eye) or of the selected zone's map. It is not a preview of the final result. Select one of them first; the "
            "window has its own button to keep what you set."))
        self.preview_btn.setAccessibleName(tr("Preview"))
        self.preview_btn.clicked.connect(lambda _c=False: self.preview_clicked())
        self.show_pts = self._tool_button("look", tr(
            "Show the points in the 3D view (they hide by themselves when this tab is not the one in front)."), True)
        self.show_pts.setChecked(bool(self.settings.show_markers))
        self.show_pts.toggled.connect(self._show_points_toggled)
        self.remove = self._tool_button("remove", tr(
            "Delete the selected point and its scene, label, or zone (its scenes stay, without a zone). Undo brings it back."))
        self.remove.clicked.connect(lambda _c=False: self.remove_selected())
        for b in (self.look, self.preview_btn, self.update_btn, self.show_pts, self.edit_btn, self.remove):
            bar.addWidget(b)
        box.addLayout(bar)
        self.rs_note = _caption(tr("Render Studio is not here: the points are made without its settings (sky, "
                                   "light, looks)."), grey=True)
        box.addWidget(self.rs_note)
        lay.addWidget(card, 1)
        fold = card.set_open

        def set_open(on, _fold=fold):
            _fold(on)
            self._balance_room()
        card.set_open = set_open                # (a click on the title calls it)

    def _balance_room(self) -> None:
        """The room left in the panel goes to Zones; folded, it goes under Export (which follows Zones, it is not pinned to the bottom)."""
        lay = getattr(self, "_page_lay", None)
        if lay is None:
            return
        opened = self.zones_card.is_open()
        lay.setStretch(0, 1 if opened else 0)
        lay.setStretch(2, 0 if opened else 1)

    def _build_export(self, lay) -> None:
        card = self.export_card = Card(tr("Export"), "export", icon="export", kind="column")
        box = card.body_layout

        def line(*widgets):
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(4)
            for w, stretch in widgets:
                row.addWidget(w, stretch)
            box.addLayout(row)

        def side(icon_key, tip):
            b = QToolButton()
            b.setFixedSize(28, 28)
            b.setIcon(icons.icon(icon_key))
            b.setIconSize(QSize(18, 18))
            b.setToolTip(tip)
            return b

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText(tr("Title"))
        self.title_edit.setToolTip(tr("Title of the visit."))
        self.title_edit.editingFinished.connect(lambda: self._commit_visit("title", self.title_edit.text()))
        self.details_btn = side("edit", tr("Subtitle and text of the visit."))
        self.details_btn.clicked.connect(lambda _c=False: self.edit_visit_dialog())
        line((self.title_edit, 1), (self.details_btn, 0))
        self.theme_combo = _narrow(QComboBox())
        for key, label in THEME_ITEMS:
            self.theme_combo.addItem(tr(label), key)
        self.theme_combo.setToolTip(tr("Theme"))
        self.theme_combo.currentIndexChanged.connect(self._theme_changed)
        self.size_combo = _narrow(QComboBox())
        for s in SIZES:
            self.size_combo.addItem(tr("{n} (preview)", n=s) if s == 1024 else str(s), s)
        self.size_combo.setToolTip(tr("Width of each panorama in pixels. 1024 is a quick preview."))
        self.size_combo.currentIndexChanged.connect(
            lambda _i: self._commit_visit("size", self.size_combo.currentData()))
        line((self.theme_combo, 1), (self.size_combo, 1))
        self.css_button = _button(tr("CSS file…"), "open_file", tr("Your own style sheet, added after the theme."))
        self.css_button.clicked.connect(lambda _c=False: self._choose_css())
        box.addWidget(self.css_button)
        self.file_edit = QLineEdit()
        self.file_edit.setToolTip(tr("Name of the HTML file."))
        self.file_edit.editingFinished.connect(lambda: self._commit_visit("file_name", self.file_edit.text()))
        self.folder_button = side("open_file", tr("Where the visit is written."))
        self.folder_button.clicked.connect(lambda _c=False: self._choose_folder())
        self.info_btn = side("tag_info", tr("What the visit is and where it works."))
        self.info_btn.clicked.connect(lambda _c=False: self.show_info())
        line((self.file_edit, 1), (self.folder_button, 0), (self.info_btn, 0))
        lay.addWidget(card)

    def _build_foot(self, root) -> None:
        foot = QWidget()
        grid = QGridLayout(foot)
        grid.setContentsMargins(6, 4, 6, 2)
        grid.setSpacing(4)
        self.generate = _button(tr("Generate"), "generate", tr("Make the panoramas and the HTML page."),
                                height=42, icon=22)
        self.generate.clicked.connect(lambda _c=False: self.generate_clicked())
        self.generate.setStyleSheet("padding: 4px 2px;")
        grid.addWidget(self.generate, 0, 0)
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
    def _tree_rows(self, scene) -> list:
        """``[(kind, id, label, colour, n points, n maps, extra)]``: each zone followed by its points, each point followed by the
        labels that see it (id ``point|label``); the implicit «No zone» last, when a point has none; and last the group of the
        labels no point sees (once that is known)."""
        zones = P.floors(scene)
        known = {f.id for f in zones}
        by: dict = {}
        for n, v in enumerate(P.point_views(scene), 1):
            by.setdefault(P.floor_of(v) if P.floor_of(v) in known else "", []).append((n, v))
        maps = P.map_views(scene)
        heads = [(f.id, f.name, f.color) for f in zones] + ([("", tr("No zone"), "")] if by.get("") else [])
        data = {a["id"]: a for a in L.labels(scene)}
        seen = self.labels.seen_by()
        names = P.names(scene)

        def label_row(prefix, lid):
            a = data[lid]
            return ("label", f"{prefix}|{lid}", R.first_line(a["text"], views=names) or tr("(no text)"), "", 0, 0,
                    (a["icon"], L.is_visible(a)))

        acts = self.actions.rows()
        rows = []
        for fid, name, color in heads:
            mine = by.get(fid, [])
            rows.append(("zone", fid, name, color, len(mine), sum(1 for m in maps if P.floor_of(m) == fid), None))
            for n, v in mine:
                pid = str(P.data_of(v).get("id"))
                rows.append(("point", pid, f"{n}  {P.data_of(v).get('nom') or v.name}", color, 0, 0, None))
                rows += acts.get(pid, [])
                rows += [label_row(pid, lid) for lid in seen.get(pid, []) if lid in data]
        lost = [lid for lid in self.labels.unseen() if lid in data]
        if lost:
            rows.append(("unseen", "", tr("Not seen"), "", len(lost), 0, None))
            rows += [label_row("", lid) for lid in lost]
        return rows

    def _sel(self) -> tuple:
        """What the tree has selected: ``("point", id)``, ``("zone", id)`` (id ``""``: the implicit «No zone»),
        ``("label", "point|label")``, ``("unseen", "")`` or ``(None, None)``."""
        item = self.tree.currentItem()
        if item is None:
            return (None, None)
        return (self.tree.kind_of(item), self.tree.id_of(item))

    def current_id(self):
        kind, ident = self._sel()
        return ident if kind == "point" else None

    def _zone_of_item(self, item) -> str:
        """The zone a row belongs to (a point's labels belong to its zone's; the group of unseen labels to none: the zone you
        were working on stays)."""
        while item is not None and self.tree.kind_of(item) != "zone":
            item = item.parent()
        return self.tree.id_of(item) if item is not None else self._floor

    def _current_view(self):
        pid = self.current_id()
        return next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == pid), None) if pid else None

    def refresh(self, *_a) -> None:
        """Show the document as it is now (called after any edit, undo, tab change)."""
        if self._loading:
            return
        self._loading = True
        try:
            scene = self.scene
            views = P.point_views(scene)
            self.labels.refresh()             # first: who sees what is worked out again when something it depends on changed
            rows = self._tree_rows(scene)
            want, self._pending_sel = self._pending_sel or self._sel(), None
            if rows != self._rows:
                self._fill_tree(rows, want)
            self._rows = rows
            self._show_zones_help(not P.floors(scene), bool(rows))
            kind, _ident = self._sel()
            if kind is not None:
                self._floor = self._zone_of_item(self.tree.currentItem())
            self._warn_lost(views)
            self._paint_map_column()
            self._refresh_export(scene)
            self.rs_note.setVisible(not self._render_studio_here())
            self._enable()
        finally:
            self._loading = False

    def _show_zones_help(self, no_zones: bool, has_rows: bool) -> None:
        """The explanation shows while no zone has been made; the tree hides with it only when it has nothing to show."""
        self.zones_help.setVisible(no_zones)
        self.tree.setVisible(has_rows or not no_zones)
        self.zones_card.body_layout.setStretchFactor(self.zones_help, 0 if self.tree.isVisibleTo(self.zones_card.body) else 1)

    def _fill_tree(self, rows, want) -> None:
        tree = self.tree
        bar = tree.verticalScrollBar()
        keep = bar.value()
        tree.blockSignals(True)
        tree.clear()
        zone = point = group = action = None
        for kind, ident, label, color, n_pts, n_maps, extra in rows:
            if kind == "zone":
                item = zone = QTreeWidgetItem(tree)
                flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
                if ident:
                    flags |= Qt.ItemIsEditable | Qt.ItemIsDragEnabled
                item.setFlags(flags)
                font = item.font(0)
                font.setBold(True)
                item.setFont(0, font)
                item.setIcon(0, _chip(color, 14))
                item.setToolTip(0, f"{label}\n" + _count(n_pts, "{n} point", "{n} points") + " · "
                                + _count(n_maps, "{n} map", "{n} maps"))
            elif kind == "point":
                item = point = QTreeWidgetItem(zone)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
                item.setToolTip(0, label)
            elif kind == "unseen":
                item = group = QTreeWidgetItem(tree)
                point = None
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                font = item.font(0)
                font.setBold(True)
                item.setFont(0, font)
                item.setForeground(0, QBrush(QColor(_WARN)))
                item.setToolTip(0, tr("Not seen from any point: it will not appear in the visit. Move it, or add a point that sees it."))
            elif kind == "action":
                item = action = QTreeWidgetItem(point)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                item.setIcon(0, icons.icon("act_" + extra[0]))
                item.setToolTip(0, label + (f"\n{extra[1]}" if extra[1] else ""))
            elif kind == "option":
                item = QTreeWidgetItem(action)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                first, lost = extra
                item.setToolTip(0, tr("What is already shown: it has no scene of its own.") if first else
                                tr("Its scene is gone: edit the action and choose another one.") if lost else label)
                if first:
                    item.setForeground(0, QBrush(self.palette().color(QPalette.Disabled, QPalette.Text)))
                elif lost:
                    item.setForeground(0, QBrush(QColor(_WARN)))
            else:                                                      # a label: under its point, or in the unseen group
                item = QTreeWidgetItem(point if ident.split("|", 1)[0] else group)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                icon_key, visible = extra
                item.setIcon(0, icons.icon("tag_" + icon_key))
                item.setToolTip(0, label)
                if not visible:
                    item.setForeground(0, QBrush(self.palette().color(QPalette.Disabled, QPalette.Text)))
            item.setText(0, label)
            item.setData(0, ID, ident)
            item.setData(0, KIND, kind)
        for top in tree.top_items():
            top.setExpanded(tree.id_of(top) not in self._folded)
            for k in range(top.childCount()):
                child = top.child(k)
                child.setExpanded(f"{tree.id_of(child)}" not in self._folded)
                for j in range(child.childCount()):
                    child.child(j).setExpanded(tree.id_of(child.child(j)) not in self._folded)
        pick = tree.item_for(*want) if want[0] else None
        if pick is None:
            pick = tree.item_for("zone", self._floor) or (tree.top_items()[0] if tree.top_items() else None)
        if pick is not None:
            tree.setCurrentItem(pick)
        tree.blockSignals(False)
        bar.setValue(keep)
        self._fit_tree()

    def _fit_tree(self) -> None:
        row = self.tree.sizeHintForRow(0)
        row = row if row > 0 else 24
        # Never fixed: the tree takes all the height the panel has (its card is the one that grows). Its least is what its
        # rows need, up to eight, so that a short panel shows a scroll bar before the cards are squeezed.
        self.tree.setMinimumHeight(max(4, min(self.tree.visible_rows(), 8)) * row + 8)
        self.tree.setMaximumHeight(16777215)

    def _expanded(self, item, opened: bool) -> None:
        if self._loading:
            return
        ident = self.tree.id_of(item)
        (self._folded.discard if opened else self._folded.add)(ident)
        self._fit_tree()

    def _paint_map_column(self) -> None:
        """The map column. A zone: its map button (lit when it has a map). A point: whether it shows on the map of the zone you work
        on (lit) or not (dim). A label: its eye, open or dim."""
        scene = self.scene
        tree = self.tree
        cur = P.map_view(scene, self._floor)
        shown = set(P.map_point_ids(scene, cur)) if cur is not None else set()
        zone_name = next((f.name for f in P.floors(scene) if f.id == self._floor), tr("No zone"))
        visible = {a["id"]: L.is_visible(a) for a in L.labels(scene)}
        tree.blockSignals(True)

        def label_state(item):
            lid = tree.id_of(item).split("|", 1)[1]
            on = visible.get(lid, True)
            item.setData(MAP_COL, MAP_STATE, "show" if on else "hide")
            item.setToolTip(MAP_COL, tr("Shown in the 3D view and in the page: click to hide it.") if on
                            else tr("Hidden: click to show it."))

        for top in tree.top_items():
            if tree.kind_of(top) == "unseen":
                for k in range(top.childCount()):
                    label_state(top.child(k))
                continue
            zid = tree.id_of(top)
            has = P.map_view(scene, zid) is not None
            top.setData(MAP_COL, MAP_STATE, "map" if has else "nomap")
            top.setToolTip(MAP_COL, tr("Map of the zone: click to show it, make it or choose another scene.") if has
                           else tr("This zone has no map yet: click to make one or choose a scene."))
            for k in range(top.childCount()):
                c = top.child(k)
                pid = tree.id_of(c)
                if cur is None:
                    c.setData(MAP_COL, MAP_STATE, None)
                    c.setToolTip(MAP_COL, tr("The zone «{name}» has no map yet.", name=zone_name))
                else:
                    on = pid in shown
                    c.setData(MAP_COL, MAP_STATE, "on" if on else "off")
                    c.setToolTip(MAP_COL, (tr("On the map of «{name}»: click to hide it.", name=zone_name) if on
                                           else tr("Not on the map of «{name}»: click to show it.", name=zone_name)))
                for j in range(c.childCount()):
                    if tree.kind_of(c.child(j)) == "label":
                        label_state(c.child(j))
        tree.blockSignals(False)
        tree.viewport().update()

    def _warn_lost(self, views) -> None:
        now = {P.data_of(v).get("id"): P.data_of(v).get("nom") or v.name for v in views}
        gone = [name for pid, name in self._known.items() if pid not in now]
        self._known = now
        if gone and self._rows is not None:
            self.say(tr("The scene of {names} is gone (deleted outside this tab, or the add was undone).",
                        names=", ".join(f"«{g}»" for g in gone)), warn=True)

    def _refresh_export(self, scene) -> None:
        d = P.visit_data(scene)
        for edit, key in ((self.title_edit, "title"), (self.file_edit, "file_name")):
            value = str(d.get(key) or ("visita.html" if key == "file_name" else ""))
            if edit.text() != value and not edit.hasFocus():
                edit.setText(value)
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
        self.folder_button.setToolTip(tr("Where the visit is written.") + (f"\n{folder}" if folder else ""))

    def _enable(self) -> None:
        busy = self._worker is not None
        self.scroll.setEnabled(not busy)
        kind, ident = self._sel()
        point = kind == "point" and not busy
        zone = kind == "zone" and bool(ident) and not busy
        label = kind == "label" and not busy
        action = kind in ("action", "option") and not busy
        own = kind == "option" and self.actions.own_scene()
        self.update_btn.setVisible(kind in ("point", "option"))           # there only when a point or an option is selected
        self.update_btn.setEnabled(point or (action and own))
        self.edit_btn.setEnabled(point or zone or label or action)
        self.remove.setEnabled(point or zone or label or (action and kind == "action"))
        self.look.setEnabled(point or label or action or (kind == "zone" and not busy and P.map_view(self.scene, ident) is not None))
        self.zone_add.setEnabled(not busy)
        self.add.setEnabled(not busy)
        self.labels.enable()
        self.actions.enable()
        self.preview_btn.setEnabled(not busy and (point or (action and own) or (kind == "zone" and P.map_view(self.scene, ident) is not None)))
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

    # ---- the tree --------------------------------------------------------------------------
    def _selected(self, item, previous=None) -> None:
        if self._loading or item is None:
            return
        if not self._leave_session(self._preview_key()):          # «Save the changes?» was answered Cancel: stay where you were
            if previous is not None:
                self.tree.blockSignals(True)
                self.tree.setCurrentItem(previous)
                self.tree.blockSignals(False)
            return
        self._floor = self._zone_of_item(item)           # the zone you work on follows what you pick
        self._paint_map_column()
        self._enable()
        self.app.viewport.update()

    def _double_clicked(self, item, column) -> None:
        if column != 0 or self._loading:
            return
        kind = self.tree.kind_of(item)
        if kind == "point":
            self.edit_point_dialog(self.tree.id_of(item))
        elif kind == "label":
            self.labels.edit_label(self.tree.id_of(item).split("|", 1)[1])
        elif kind == "action":
            self.actions.edit(self.tree.id_of(item))
        elif kind == "option":
            self.actions.show()
        elif kind == "zone" and self.tree.id_of(item):
            self.tree.editItem(item, 0)

    def _renamed(self, item, column) -> None:
        """The name of a zone typed in the tree."""
        if self._loading or column != 0 or self.tree.kind_of(item) != "zone" or not self.tree.id_of(item):
            return
        zid = self.tree.id_of(item)
        if P.edit_floor(self.history, self.scene, zid, name=item.text(0)):
            self._done()
        else:
            self._rows = None                               # blank or unchanged: show the document's name again
            self.refresh()

    def _dropped(self, kind: str, ident: str, zone: str, index: int) -> None:
        """A drop on the tree: the document changes (ONE undo step) and the tree is shown again from it."""
        if self._worker is not None:
            return
        if kind == "point":
            view = next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == ident), None)
            if view is None or not P.move_point(self.history, self.scene, view, zone, None if index < 0 else index):
                self.refresh()
                return
            self._folded.discard(zone)
            self._pending_sel = ("point", ident)
        else:
            if not P.move_floor(self.history, self.scene, ident, index if index >= 0 else 10 ** 6):
                self.refresh()
                return
            self._pending_sel = ("zone", ident)
        self._done()

    def move_in_order(self, step: int) -> None:
        """The selected point one place earlier/later inside its zone, or the selected zone among the zones (Alt+Up/Down)."""
        kind, ident = self._sel()
        if kind == "point":
            view = self._current_view()
            if view is not None and P.move_in_order(self.history, self.scene, view, step):
                self._pending_sel = ("point", ident)
                self._done()
        elif kind == "zone" and ident:
            ids = [f.id for f in P.floors(self.scene)]
            if P.move_floor(self.history, self.scene, ident, ids.index(ident) + step):
                self._pending_sel = ("zone", ident)
                self._done()

    # ---- the actions on the selection -------------------------------------------------------
    def edit_selected(self) -> None:
        kind, ident = self._sel()
        if kind == "point":
            self.edit_point_dialog(ident)
        elif kind == "zone" and ident:
            self.edit_zone_dialog(ident)
        elif kind == "label":
            self.labels.edit_label(ident.split("|", 1)[1])
        elif kind in ("action", "option"):
            self.actions.edit()

    def look_selected(self) -> None:
        kind, ident = self._sel()
        if kind == "point":
            self.look_from_here()
        elif kind == "zone":
            self.show_zone_map(ident)
        elif kind == "label":
            self.labels.show_label(ident.split("|", 1)[1])
        elif kind in ("action", "option"):
            self.actions.show()

    def remove_selected(self) -> None:
        kind, ident = self._sel()
        if kind == "point":
            self.remove_point()
        elif kind == "zone" and ident:
            self.remove_floor()
        elif kind == "label":
            self.labels.remove_label(ident.split("|", 1)[1])
        elif kind == "action":
            self.actions.remove()

    def _exec(self, dialog) -> bool:
        return dialog.exec() == QDialog.Accepted

    def edit_point_dialog(self, pid=None) -> None:
        view = next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == (pid or self.current_id())), None)
        if view is not None:
            dlg = PointDialog(self, view)
            if self._exec(dlg):
                self.apply_point(view, dlg.values())

    def apply_point(self, view, values: dict) -> None:
        """What the point's window says, as ONE undo step."""
        if values.get("alt") is not None and abs(float(values["alt"]) - self.settings.eye_height) > 1e-9:
            self.settings.eye_height = float(values["alt"])            # the points you add next take it too
            self.settings.save()
        if P.edit_point(self.history, self.scene, view, **values):
            self._pending_sel = ("point", P.data_of(view).get("id"))
            self._done()

    def edit_zone_dialog(self, zid) -> None:
        floor = next((f for f in P.floors(self.scene) if f.id == zid), None)
        if floor is not None:
            dlg = ZoneDialog(self, floor)
            if self._exec(dlg):
                self.apply_zone(zid, dlg.values())

    def apply_zone(self, zid: str, values: dict) -> None:
        if P.edit_floor(self.history, self.scene, zid, **values):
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
        if self._sel()[0] == "option":
            self.actions.update_option()
            return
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
        if self._session_alive() and self._session_pid == self._view_key(view):
            self._session.close("host", restore=True)
        if P.remove_point(self.history, self.scene, view):
            self._known.pop(P.data_of(view).get("id"), None)       # we did it: no warning
            self._done()
            self.say(tr("«{name}» removed (Undo brings it back).", name=name))

    def _confirm(self, text: str) -> bool:
        return QMessageBox.question(self, tr("Render Studio 360 Tour"), text) == QMessageBox.Yes

    def _studio_panel(self):
        """Render Studio's panel (built when asked), or None."""
        try:
            dock = self.app.window.extension_panels().get("extension_render_studio")
            maker = getattr(dock.widget(), "studio_panel", None) if dock is not None else None
            return maker() if callable(maker) else None
        except Exception:  # noqa: BLE001 - not here, or it could not be built
            return None

    # ---- Render Studio's window as the tool of a point (its host API) -------------------------------
    def _preview_view(self):
        """What the preview works on: the selected point, or the map scene of the selected zone (``None``: nothing to open)."""
        kind, ident = self._sel()
        if kind == "point":
            return self._current_view()
        if kind == "zone":
            return P.map_view(self.scene, ident or "")
        if kind == "option" and self.actions.own_scene():
            return self.actions.current_view()
        return None

    @staticmethod
    def _view_key(view):
        """The identity of a scene the window can be open on: a point's id, or ``map:<id>`` for a map."""
        if view is None:
            return None
        if P.is_point(view) or P.is_map(view):
            return P.data_of(view).get("id") if P.is_point(view) else "map:" + P.map_id(view)
        return "option:" + str(P.data_of(view).get("sid"))

    def _preview_key(self):
        return self._view_key(self._preview_view())

    def _session_alive(self) -> bool:
        return self._session is not None and bool(getattr(self._session, "alive", False))

    def ask_save_changes(self, name: str) -> str:
        """«Save the changes?» -> ``"save"``, ``"discard"`` or ``"cancel"`` (Render Studio's own question when it is there)."""
        try:
            import importlib
            pkg = type(self._studio_panel()).__module__.rsplit(".", 1)[0]
            return importlib.import_module(pkg + ".host_api").ask_save_changes(self.window() or self, name)
        except Exception:  # noqa: BLE001 - no Render Studio question: ours
            box = QMessageBox(self.window() or self)
            box.setIcon(QMessageBox.Question)
            box.setWindowTitle(tr("Save the changes?"))
            box.setText(tr("Save the changes of «{name}»?", name=name))
            save = box.addButton(tr("Save and close"), QMessageBox.AcceptRole)
            discard = box.addButton(tr("Discard"), QMessageBox.DestructiveRole)
            box.addButton(tr("Cancel"), QMessageBox.RejectRole)
            box.exec()
            return "save" if box.clickedButton() is save else "discard" if box.clickedButton() is discard else "cancel"

    def _leave_session(self, new_pid, force: bool = False) -> bool:
        """The selection goes to ``new_pid`` (``None``: not a point) while the window is open on a point: with changes it asks
        «Save the changes?». False: the user said Cancel (or the save failed), so the selection must stay."""
        s = self._session
        if not self._session_alive() or (new_pid == self._session_pid and new_pid is not None and not force):
            return True
        if getattr(s, "dirty", False):
            answer = self.ask_save_changes(self._session_name())
            if answer == "cancel" or (answer == "save" and not s.save()):
                return False
            if answer == "save":
                return True                                    # the save action closed the window
            s.close("discarded", restore=True)
        else:
            s.close("host", restore=True)
        return True

    def _session_name(self) -> str:
        view = next((v for v in self.scene.saved_views if self._view_key(v) == self._session_pid), None)
        return (P.data_of(view).get("nom") or view.name) if view is not None else ""

    def _session_closed(self, session, reason: str) -> None:
        if self._session is session:
            self._session, self._session_pid = None, None

    def show_panel(self) -> None:
        """This panel in front again (the window the settings were saved from is closing): its dock is raised, if it was hidden or
        tabbed behind another."""
        def raise_dock():
            try:
                from PySide6.QtWidgets import QDockWidget
                node = self.parentWidget()
                while node is not None and not isinstance(node, QDockWidget):
                    node = node.parentWidget()
                if node is not None:
                    self.app.show_panel(node)
            except Exception:  # noqa: BLE001 - no dock to raise: the panel stays as it is
                pass
        QTimer.singleShot(0, raise_dock)                     # after the window has closed, so it does not take the focus back

    def save_point_settings(self, pid: str, ctx) -> bool:
        """«Save the point's settings» (the window's primary action): the point takes what the window holds, as ONE undo step.
        False (the window stays open) when it could not."""
        view = next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == pid), None)
        if view is None:
            self.say(tr("The scene of that point is gone."), warn=True)
            return False
        cam = ctx.camera()
        if not getattr(cam, "perspective", True):
            self.say(tr("Stand at the point first: the view is not in perspective (Camera ▸ Position Camera)."), warn=True)
            return False
        if not P.update_point_from_host(self.history, self.scene, view, cam, ctx.settings(), bool(ctx.camera_changed)):
            self.say(tr("The settings of the point could not be saved."), warn=True)
            return False
        self._pending_sel = ("point", pid)
        self._done()
        self.say(tr("«{name}» updated: where you stand and look, layers, style and light.",
                    name=P.data_of(view).get("nom") or view.name))
        self.show_panel()
        return True

    def save_map_settings(self, key: str, ctx) -> bool:
        """«Save the map's settings»: the zone's map scene takes what the window holds, as ONE undo step."""
        view = next((v for v in self.scene.saved_views if P.is_map(v) and self._view_key(v) == key), None)
        if view is None:
            self.say(tr("The scene of that map is gone."), warn=True)
            return False
        if not P.update_map_from_host(self.history, self.scene, view, ctx.camera(), ctx.settings(), bool(ctx.camera_changed)):
            self.say(tr("The settings of the map could not be saved."), warn=True)
            return False
        self._done()
        self.say(tr("«{name}» updated: view, layers, style and light of the map.", name=view.name))
        self.show_panel()
        return True

    def save_option_settings(self, key: str, ctx) -> bool:
        """«Save the option's settings»: the scene of an action's option takes what the window holds (never its camera)."""
        view = next((v for v in self.scene.saved_views if P.data_of(v).get("sid") and self._view_key(v) == key), None)
        if view is None or not self.actions.update_option(view, ctx.settings()):
            self.say(tr("The settings of the option could not be saved."), warn=True)
            return False
        self.show_panel()
        return True

    def _open_host_window(self, panel, view) -> bool:
        """Render Studio's own window with the buttons of a point or of a map (its API 1). Returns False when it could not open."""
        pid = str(self._view_key(view))
        is_map = P.is_map(view) and not P.is_point(view)
        name = view.name if is_map else (P.data_of(view).get("nom") or view.name)
        if is_map:
            action = {"id": "save", "label": tr("Save the map's settings"), "icon": "save", "primary": True, "closes": True,
                      "tooltip": tr("The map takes what you set here: style, light, materials and, if you moved, the view. "
                                    "Closing the window without saving undoes the changes."),
                      "callback": lambda ctx, p=pid: self.save_map_settings(p, ctx)}
        elif not P.is_point(view):
            name = view.name
            action = {"id": "save", "label": tr("Save the option's settings"), "icon": "save", "primary": True, "closes": True,
                      "tooltip": tr("The option takes what you set here: style, light and materials. It is always seen from the eye of its "
                                    "point. Closing the window without saving undoes the changes."),
                      "callback": lambda ctx, p=pid: self.save_option_settings(p, ctx)}
        else:
            action = {"id": "save", "label": tr("Save the point's settings"), "icon": "save", "primary": True, "closes": True,
                      "tooltip": tr("The point takes what you set here: style, light, materials and, if you moved, the view. "
                                    "It stays a 360° panorama. Closing the window without saving undoes the changes."),
                      "callback": lambda ctx, p=pid: self.save_point_settings(p, ctx)}
        spec = {
            "id": "visita_virtual", "title": name,
            "actions": [action],
            "confirm_close": lambda ctx, n=name: self.ask_save_changes(n),
        }
        session = panel.open_preview(host=spec)
        if session is None:
            return False
        self._session, self._session_pid = session, pid
        spec_obj = getattr(session, "spec", None)
        if spec_obj is not None:
            spec_obj.on_close = lambda reason, s=session: self._session_closed(s, reason)
        return True

    def edit_light_here(self) -> None:
        view = self._preview_view()
        if view is not None and not self._leave_session(self._view_key(view), force=True):
            return
        panel = self._studio_panel()
        host = view is not None and panel is not None and getattr(panel, "host_api_version", 0) >= 1
        if view is not None and host:
            # The window remembers the camera it opens with: the point's own, at once (a glide would be caught half way).
            point = None if P.is_point(view) or P.is_map(view) else self.actions.point_of_current()
            if point is not None:                     # an option: its scene, from the eye of the point
                self.actions.show_scene(view, point)
            else:
                view.apply(self.scene, self.app.viewport.camera)
                self._done()
        elif view is not None:
            self._show_scene(view)
        if host:
            if self._open_host_window(panel, view):
                self.say(tr("Set the sky, the light and the materials, then press «Save the map's settings».") if P.is_map(view) and not P.is_point(view)
                         else tr("Set the sky, the light and the materials, then press «Save the point's settings»."))
            else:
                self.say(tr("Render Studio could not open its preview (is Blender found?)."), warn=True)
            return
        if panel is None or not hasattr(panel, "open_preview"):
            self.say(tr("Render Studio is not here. Set the light with the usual preview, then press Update point."),
                     warn=True)
            return
        if panel.open_preview() is None:
            self.say(tr("Render Studio could not open its preview (is Blender found?)."), warn=True)
            return
        self.say(tr("Set the sky and the light in the preview; then press Update point.") if view is not None
                 else tr("Render Studio's preview is open: change the scene, the lights and the materials."))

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
        self._pending_sel = ("point", pid)
        self._done()
        note = "" if P.has_render_studio(view) else " " + tr("Render Studio is not here: no 360° settings kept.")
        self.say(tr("Point «{name}» added.", name=P.data_of(view).get("nom")) + note)

    # ---- the maps (the map column) -----------------------------------------------------------
    def _map_clicked(self, item, global_pos) -> None:
        """A click in the map column: on a zone, its map menu; on a point, on/off on the map of the zone you work on."""
        if self._worker is not None:
            return
        kind = self.tree.kind_of(item)
        if kind == "zone":
            self._run_menu(self._zone_map_menu(self.tree.id_of(item)), global_pos)
        elif kind == "label":
            self.labels.toggle_visible(self.tree.id_of(item).split("|", 1)[1])
        elif kind == "point":
            self.toggle_point_on_map(self.tree.id_of(item))

    def _run_menu(self, menu, global_pos) -> None:
        menu.exec(global_pos)

    def toggle_point_on_map(self, pid: str) -> None:
        """The point shows or not on the map of the zone you work on (one undo step)."""
        cur = P.map_view(self.scene, self._floor)
        if cur is None:
            self.say(tr("This zone has no map yet: use the map button of the zone."), warn=True)
            return
        if P.toggle_map_point(self.history, self.scene, cur, pid, pid not in P.map_point_ids(self.scene, cur)):
            self._done()

    def _zone_map_menu(self, zid: str):
        menu = QMenu(self)
        view = P.map_view(self.scene, zid)
        show = menu.addAction(icons.icon("move"), tr("Show map"))
        show.setEnabled(view is not None)
        show.triggered.connect(lambda _c=False: self.show_zone_map(zid))
        make = menu.addAction(icons.icon("make_map"), tr("Make isometric map"))
        make.setToolTip(tr("A scene seen from above in isometric, with the model cut at the eye height of the zone."))
        make.triggered.connect(lambda _c=False: self.make_zone_map(zid))
        sub = menu.addMenu(icons.icon("map"), tr("Use scene"))
        names = [v.name for v in self.scene.saved_views if not P.is_point(v)]     # any scene that is not a visit point
        sub.setEnabled(bool(names))
        for name in names:
            sub.addAction(name).triggered.connect(lambda _c=False, n=name: self.use_scene_as_map(zid, n))
        if view is not None:
            menu.addSeparator()
            allp = menu.addAction(icons.icon("points"), tr("Map: every point"))
            allp.triggered.connect(lambda _c=False: self.map_points_preset(zid, True))
            own = menu.addAction(icons.icon("floor"), tr("Map: only this zone's"))
            own.triggered.connect(lambda _c=False: self.map_points_preset(zid, False))
            manual = menu.addAction(icons.icon("edit"), tr("Manual…"))
            manual.triggered.connect(lambda _c=False: self.map_manual_dialog(zid))
            unset = menu.addAction(icons.icon("remove"), tr("Not a map any more"))
            unset.triggered.connect(lambda _c=False: self.unset_zone_map(zid))
        return menu

    def make_zone_map(self, zid: str) -> None:
        """An isometric map of the zone, cut at the eye height of its points; the 3D view goes to it."""
        self._studio_panel()
        view = P.make_map(self.history, self.scene, self.app.viewport.camera, alt=self.settings.eye_height, floor=zid)
        if view is None:
            self.say(tr("The map scene could not be made."), warn=True)
            return
        self._done()
        self._show_scene(view)
        self.say(tr("Map scene «{name}» made: isometric, cut at eye height.", name=view.name))

    def use_scene_as_map(self, zid: str, name: str) -> None:
        view = next((v for v in self.scene.saved_views if v.name == name), None)
        if view is not None and P.choose_map(self.history, self.scene, view, zid):
            self._done()
            self._show_scene(view)

    def show_zone_map(self, zid: str) -> None:
        view = P.map_view(self.scene, zid)
        if view is not None:
            self._show_scene(view)

    def unset_zone_map(self, zid: str) -> None:
        view = P.map_view(self.scene, zid)
        if view is not None and P.unset_map(self.history, self.scene, view):
            self._done()

    def map_manual_dialog(self, zid: str) -> None:
        """Choose by hand which points the map of the zone shows (one undo step when accepted)."""
        view = P.map_view(self.scene, zid)
        if view is None:
            return
        dlg = MapPointsDialog(self, zid)
        if self._exec(dlg) and P.set_map_points(self.history, self.scene, view, dlg.values()):
            self._done()

    def map_points_preset(self, zid: str, everyone: bool) -> None:
        view = P.map_view(self.scene, zid)
        if view is not None and P.set_map_points(self.history, self.scene, view, None, everyone=everyone):
            self._done()

    # ---- the zones ------------------------------------------------------------------------
    def add_floor(self) -> None:
        fid = P.add_floor(self.history, self.scene)
        if not fid:
            self.say(tr("The zone could not be made."), warn=True)
            return
        self._floor = fid
        self._pending_sel = ("zone", fid)
        self._done()
        self.say(tr("Zone added. The points you add now go to it."))

    def remove_floor(self) -> None:
        if self._floor and self._confirm(tr("Remove this zone? Its scenes stay, without a zone.")):
            if P.remove_floor(self.history, self.scene, self._floor):
                self._floor = ""
                self._done()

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

    def edit_visit_dialog(self) -> None:
        """Subtitle and text of the visit, in a window (one undo step)."""
        dlg = VisitDialog(self)
        if self._exec(dlg):
            self.apply_visit_details(dlg.values())

    def apply_visit_details(self, values: dict) -> None:
        if P.set_visit(self.history, self.scene, **values):
            self.app.viewport.update()

    @staticmethod
    def info_text() -> str:
        return tr("The visit is a single HTML file. The gyroscope, Cardboard and VR only work if the HTML is served over "
                  "https (for example GitHub Pages), not by opening the local file or over http.")

    def show_info(self) -> None:
        self._exec(InfoDialog(self, tr("About the visit"), self.info_text()))

    def preview_clicked(self) -> None:
        """Render Studio's preview, to change the scene, the lights and the materials: from the eye of the selected point, or from
        the 3D view as it is when no point is selected. It never makes the visit."""
        if self._worker is None:
            self.edit_light_here()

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
            self.folder_button.setToolTip(tr("Where the visit is written.") + f"\n{Path(path).name}")

    # ---- Generate --------------------------------------------------------------------------
    def _flush(self) -> None:
        """Whatever is half typed goes into the document before it is read."""
        self.labels.flush()
        self._commit_visit("title", self.title_edit.text())

    def generate_clicked(self, quick: bool = False, only=None) -> None:
        """``only``: the ids of the points to make (None: all of them)."""
        if self._worker is not None:
            self._cancel.set()
            self.say(tr("Cancelling…"))
            return
        self._flush()
        L.prune_media(self.history, self.scene)              # pictures no label uses any more (one undo step, none when there are none)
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
        if only is not None:
            visit.points = [p for p in visit.points if p.id in only]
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
        name = d.get("file_name") or "visita.html"
        if quick:
            name = Path(name).stem + "-preview.html"
        opts = flow.Options(out_dir=Path(self.settings.out_dir), file_name=name,
                            size=1024 if quick else int(d.get("size") or 2048), theme=theme, css_extra=css,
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
                text += "<br>" + tr("Maps made for the zones that had none: {names}.", names=", ".join(f"«{n}»" for n in self._made_maps))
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
