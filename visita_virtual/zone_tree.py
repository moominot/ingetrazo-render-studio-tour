# SPDX-License-Identifier: GPL-3.0-or-later
"""The tree of zones and points, with drag and drop that the DATA controls.

Qt's own «move rows» drag (``InternalMove``) edits the tree and then the model has to be made to agree: rows vanish, the
document and the list disagree, the undo is a mess. Here the tree never moves a row: a drop only says «this node, to that
zone, at that place» (:attr:`ZoneTree.moved`); the panel changes the document (one undo step) and shows it again from the
document. The same code that decides where a drop lands draws the line that says so (``drop_target``).

Rows: a zone is a top-level row; its points hang from it. Column 0 is the name; column 1 is the map column (a zone's map
button, a point's «on the map of the zone you work on» icon): a click there does not select the row.
"""
from __future__ import annotations

from PySide6.QtCore import QByteArray, QMimeData, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen
from PySide6.QtWidgets import QAbstractItemView, QStyle, QStyledItemDelegate, QTreeWidget

from . import icons

MIME = "application/x-visita-node"
KIND = Qt.UserRole + 1                 # "zone" | "point"
ID = Qt.UserRole                       # the zone's id ("" = the implicit «No zone») or the point's id
MAP_COL = 1
MAP_WIDTH = 30


MAP_STATE = Qt.UserRole + 4            # what the map column says: "on", "off", "map", "nomap" (maps); "show", "hide" (a label's eye); None (nothing)


class _Delegate(QStyledItemDelegate):
    """The map column's icon, drawn in the middle of its cell: lit (on, or a zone's map), dim (off, or a zone without a map)."""

    def paint(self, painter, option, index) -> None:  # noqa: N802 (Qt)
        super().paint(painter, option, index)                 # the row's ground (selection, hover); no decoration of its own
        state = index.data(MAP_STATE)
        if state is None:
            return
        dim = state in ("off", "nomap", "hide")
        selected = bool(option.state & QStyle.State_Selected)
        r, size = option.rect, 16
        painter.save()
        if dim and selected:
            painter.setOpacity(0.45)
        icons.icon({"nomap": "make_map", "show": "look", "hide": "look"}.get(state, "map")).paint(
            painter, QRect(r.x() + (r.width() - size) // 2, r.y() + (r.height() - size) // 2, size, size), Qt.AlignCenter,
            QIcon.Selected if selected else (QIcon.Disabled if dim else QIcon.Normal))
        painter.restore()


class ZoneTree(QTreeWidget):
    moved = Signal(str, str, str, int)        # kind, id, target zone id, place among that zone's points / among the zones (-1: end)
    map_clicked = Signal(object, object)      # the item, the global position of the click
    nudge = Signal(int)                       # Alt+Up / Alt+Down: one place earlier / later
    delete_pressed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setColumnCount(2)
        self.setHeaderHidden(True)
        self.setIndentation(14)
        self.setIconSize(QSize(14, 14))
        self.setUniformRowHeights(True)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)         # a double click asks (see the panel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTextElideMode(Qt.ElideRight)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(False)                              # drawn by paintEvent from the same rule as the drop
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setItemDelegateForColumn(MAP_COL, _Delegate(self))
        head = self.header()
        head.setStretchLastSection(False)
        head.setSectionResizeMode(0, head.ResizeMode.Stretch)
        head.setSectionResizeMode(MAP_COL, head.ResizeMode.Fixed)
        head.resizeSection(MAP_COL, MAP_WIDTH)
        self._hint = None                       # ("line", y) | ("row", item)
        self._press = None

    # ---- the rows ---------------------------------------------------------------------------
    def kind_of(self, item) -> str:
        return str(item.data(0, KIND) or "")

    def id_of(self, item) -> str:
        v = item.data(0, ID)
        return "" if v is None else str(v)

    def top_items(self) -> list:
        return [self.topLevelItem(i) for i in range(self.topLevelItemCount())]

    def zone_items(self) -> list:
        """The zones (not the group of labels nobody sees, which closes the tree)."""
        return [z for z in self.top_items() if self.kind_of(z) == "zone"]

    def visible_rows(self) -> int:
        def count(item) -> int:
            return 1 + (sum(count(item.child(k)) for k in range(item.childCount())) if item.isExpanded() else 0)
        return sum(count(z) for z in self.top_items())

    def item_for(self, kind: str, ident) -> object:
        def find(item):
            if self.kind_of(item) == kind and self.id_of(item) == ident:
                return item
            for k in range(item.childCount()):
                got = find(item.child(k))
                if got is not None:
                    return got
            return None
        for top in self.top_items():
            got = find(top)
            if got is not None:
                return got
        return None

    def select_node(self, kind: str, ident) -> bool:
        item = self.item_for(kind, ident)
        if item is None:
            return False
        self.setCurrentItem(item)
        return True

    # ---- dragging ---------------------------------------------------------------------------
    def mimeTypes(self):  # noqa: N802 (Qt)
        return [MIME]

    def mimeData(self, items):  # noqa: N802 (Qt)
        mime = QMimeData()
        if items:
            it = items[0]
            if self.kind_of(it) not in ("zone", "point") or (self.kind_of(it) == "zone" and not self.id_of(it)):
                return mime                                   # «No zone», a label or a group: not things to move
            mime.setData(MIME, QByteArray(f"{self.kind_of(it)}:{self.id_of(it)}".encode("utf-8")))
        return mime

    @staticmethod
    def _dragged(mime):
        if mime is None or not mime.hasFormat(MIME):
            return None
        kind, _s, ident = bytes(mime.data(MIME)).decode("utf-8").partition(":")
        return (kind, ident) if kind in ("zone", "point") else None

    def drop_target(self, pos, kind: str, ident: str):
        """Where a drop at ``pos`` lands: ``(zone id, place, hint)`` or ``None``. ``place`` counts the target's points (or the
        zones) WITHOUT the one being moved; -1 is the end. ``hint`` is what to draw."""
        item = self.itemAt(pos)
        zones = self.zone_items()
        if not zones:
            return None
        while item is not None and self.kind_of(item) in ("label", "action", "option"):        # what hangs from a point is that point
            item = item.parent()
        if item is not None and (self.kind_of(item) == "unseen" or self.kind_of(item.parent() or item) == "unseen"):
            return None
        if item is None:
            item = zones[-1]
            pos = pos.__class__(pos.x(), self.visualItemRect(item).bottom() + 1000)
        rect = self.visualItemRect(item)
        upper = pos.y() < rect.top() + rect.height() / 2
        if kind == "point":
            if self.kind_of(item) == "zone":
                return (self.id_of(item), -1, ("row", item))
            parent = item.parent()
            ids = [self.id_of(parent.child(k)) for k in range(parent.childCount())]
            at = ids.index(self.id_of(item)) + (0 if upper else 1)
            before = [i for i in ids[:at] if i != ident]
            y = rect.top() if upper else rect.bottom() + 1
            return (self.id_of(parent), len(before), ("line", y))
        # a zone: before or after the zone the row belongs to, by which half of that zone's block (it and its points) the
        # pointer is in; the implicit «No zone» is always last, so dropping on it puts the zone after the last real one
        real = [z for z in zones if self.id_of(z)]
        zone = item if self.kind_of(item) == "zone" else item.parent()
        if not self.id_of(zone):
            if not real:
                return None
            zone, upper = real[-1], False
        else:
            first = self.visualItemRect(zone)
            last_item = zone.child(zone.childCount() - 1) if (zone.isExpanded() and zone.childCount()) else zone
            bottom = self.visualItemRect(last_item).bottom() + 1
            upper = pos.y() < (first.top() + bottom) / 2
        ids = [self.id_of(z) for z in real]
        at = ids.index(self.id_of(zone)) + (0 if upper else 1)
        before = [i for i in ids[:at] if i != ident]
        if upper:
            y = self.visualItemRect(zone).top()
        else:
            last = zone.child(zone.childCount() - 1) if (zone.isExpanded() and zone.childCount()) else zone
            y = self.visualItemRect(last).bottom() + 1
        return ("", len(before), ("line", y))

    def dragEnterEvent(self, ev) -> None:  # noqa: N802 (Qt)
        if self._dragged(ev.mimeData()) is not None:
            ev.acceptProposedAction()
        else:
            ev.ignore()

    def dragMoveEvent(self, ev) -> None:  # noqa: N802 (Qt)
        node = self._dragged(ev.mimeData())
        pos = ev.position().toPoint()
        target = self.drop_target(pos, *node) if node else None
        if target is None:
            self._hint = None
            ev.ignore()
        else:
            self._hint = target[2]
            ev.acceptProposedAction()
        bar = self.verticalScrollBar()
        if pos.y() < 18:
            bar.setValue(bar.value() - 6)
        elif pos.y() > self.viewport().height() - 18:
            bar.setValue(bar.value() + 6)
        self.viewport().update()

    def dragLeaveEvent(self, ev) -> None:  # noqa: N802 (Qt)
        self._hint = None
        self.viewport().update()
        ev.accept()

    def dropEvent(self, ev) -> None:  # noqa: N802 (Qt)
        node = self._dragged(ev.mimeData())
        self._hint = None
        self.viewport().update()
        target = self.drop_target(ev.position().toPoint(), *node) if node else None
        ev.setDropAction(Qt.IgnoreAction)                       # nothing for Qt to move or delete: the data decides
        ev.accept()
        if node is not None and target is not None:
            self.moved.emit(node[0], node[1], target[0], target[1])

    def paintEvent(self, ev) -> None:  # noqa: N802 (Qt)
        super().paintEvent(ev)
        if self._hint is None:
            return
        p = QPainter(self.viewport())
        accent = QColor(self.palette().highlight().color())
        if self._hint[0] == "line":
            p.setPen(QPen(accent, 2))
            y = int(self._hint[1])
            p.drawLine(4, y, self.viewport().width() - 4, y)
        else:
            rect = self.visualItemRect(self._hint[1])
            p.setPen(QPen(accent, 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 3, 3)
        p.end()

    # ---- the clicks -------------------------------------------------------------------------
    def _map_hit(self, ev):
        item = self.itemAt(ev.position().toPoint())
        if item is not None and ev.button() == Qt.LeftButton and self.columnAt(ev.position().toPoint().x()) == MAP_COL:
            return item
        return None

    def mousePressEvent(self, ev) -> None:  # noqa: N802 (Qt)
        item = self._map_hit(ev)
        if item is not None:                    # the map column: an action, not a selection (nor the start of a drag)
            self.map_clicked.emit(item, ev.globalPosition().toPoint())
            ev.accept()
            return
        super().mousePressEvent(ev)

    def mouseDoubleClickEvent(self, ev) -> None:  # noqa: N802 (Qt)
        item = self._map_hit(ev)
        if item is not None:
            self.map_clicked.emit(item, ev.globalPosition().toPoint())
            ev.accept()
            return
        super().mouseDoubleClickEvent(ev)

    def keyPressEvent(self, ev) -> None:  # noqa: N802 (Qt)
        if ev.modifiers() & Qt.AltModifier and ev.key() in (Qt.Key_Up, Qt.Key_Down):
            self.nudge.emit(-1 if ev.key() == Qt.Key_Up else 1)
            ev.accept()
            return
        if ev.key() == Qt.Key_Delete:
            self.delete_pressed.emit()
            ev.accept()
            return
        super().keyPressEvent(ev)
