# SPDX-License-Identifier: GPL-3.0-or-later
"""Editing one label: a form (text with a few formatting buttons, icon, a small preview) and the little window that opens by the
click that makes a label. Only the screen: what is written is stored by :mod:`labels` (one undo step per change) and cleaned for the
page by :mod:`rich_text`."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QPlainTextEdit, QSizePolicy, QTextBrowser, QToolButton,
                               QVBoxLayout, QWidget)

from . import icons, rich_text as R
from .texts import tr

#: The names of the icons as the person sees them.
ICON_NAMES = (("info", "Information"), ("material", "Material"), ("door", "Door"), ("window", "Window"),
              ("light", "Lamp"), ("plant", "Plant"), ("stairs", "Stairs"), ("star", "Highlight"))


class _TextEdit(QPlainTextEdit):
    committed = Signal()

    def focusOutEvent(self, event):  # noqa: N802 (Qt)
        super().focusOutEvent(event)
        self.committed.emit()


class LabelForm(QWidget):
    """``text`` (a plain-text editor: plain text or a little HTML), the formatting buttons, ``icon_box`` and a preview.

    ``changed(text, icon)`` is emitted when the person finishes with the text (leaves it, or Ctrl+Enter) or picks an icon;
    the owner stores it. ``set_values`` shows a label without emitting anything."""

    changed = Signal(object, object)           # text or None, icon or None

    def __init__(self, parent=None, rows: int = 3) -> None:
        super().__init__(parent)
        self._loading = False
        self._shown = ("", "info")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self.text = _TextEdit()
        self.text.setPlaceholderText(tr("What it says"))
        self.text.setToolTip(tr("Write what the label says: several lines are fine. A little HTML works too "
                                "(bold, italic, underline, lists, links); the buttons below add it."))
        self.text.setTabChangesFocus(True)
        self.text.setMinimumHeight(self.text.fontMetrics().lineSpacing() * rows + 14)
        self.text.setMaximumHeight(self.text.fontMetrics().lineSpacing() * (rows + 4) + 14)
        self.text.committed.connect(self._commit_text)
        self.text.textChanged.connect(self._text_changed)
        lay.addWidget(self.text)
        QShortcut(QKeySequence("Ctrl+Return"), self.text, activated=self._commit_text, context=Qt.WidgetShortcut)
        QShortcut(QKeySequence("Ctrl+Enter"), self.text, activated=self._commit_text, context=Qt.WidgetShortcut)

        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(2)
        self.format_buttons = []
        for glyph, tip, bold, italic, under, fn in (
                ("B", "Bold", True, False, False, lambda: self._wrap("<b>", "</b>")),
                ("I", "Italic", False, True, False, lambda: self._wrap("<i>", "</i>")),
                ("U", "Underline", False, False, True, lambda: self._wrap("<u>", "</u>")),
                ("•", "Bulleted list", False, False, False, self._list),
                ("↗", "Link", False, False, False, self._link)):
            b = QToolButton()
            b.setText(glyph)
            font = QFont(b.font())
            font.setBold(bold)
            font.setItalic(italic)
            font.setUnderline(under)
            b.setFont(font)
            b.setToolTip(tr(tip))
            b.setAutoRaise(True)
            b.setFixedSize(22, 24)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _c=False, f=fn: f())
            bar.addWidget(b)
            self.format_buttons.append(b)
        bar.addSpacing(4)
        self.icon_box = QComboBox()
        self.icon_box.setIconSize(QSize(20, 20))
        self.icon_box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.icon_box.setMinimumContentsLength(3)
        self.icon_box.setMinimumWidth(64)
        self.icon_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.icon_box.setToolTip(tr("The icon the label has in the visit."))
        for key, name in ICON_NAMES:
            self.icon_box.addItem(icons.icon("tag_" + key), tr(name), key)
        self.icon_box.activated.connect(self._icon_picked)
        bar.addWidget(self.icon_box, 1)
        lay.addLayout(bar)

        self.preview = QTextBrowser()
        self.preview.setOpenLinks(False)
        self.preview.setOpenExternalLinks(False)
        self.preview.setMaximumHeight(84)
        self.preview.setToolTip(tr("How the text will look in the visit."))
        self.preview.hide()
        lay.addWidget(self.preview)

    # ---- what is shown ---------------------------------------------------------------------------
    def set_values(self, text: str, icon: str) -> None:
        self._loading = True
        try:
            if self.text.toPlainText() != text:
                self.text.setPlainText(text)
            self.icon_box.setCurrentIndex(max(0, self.icon_box.findData(icon)))
            self._shown = (text, icon)
        finally:
            self._loading = False
        self._update_preview()

    def values(self) -> tuple:
        return self.text.toPlainText(), self.icon_box.currentData()

    def set_editable(self, on: bool) -> None:
        self.text.setEnabled(on)
        self.icon_box.setEnabled(on)
        for b in self.format_buttons:
            b.setEnabled(on)

    # ---- the formatting buttons ---------------------------------------------------------------------
    def _selection(self) -> str:
        return self.text.textCursor().selectedText().replace(" ", "\n")

    def _wrap(self, before: str, after: str) -> None:
        cur = self.text.textCursor()
        sel = self._selection()
        cur.insertText(f"{before}{sel}{after}")
        if not sel:
            cur.movePosition(cur.MoveOperation.Left, cur.MoveMode.MoveAnchor, len(after))
            self.text.setTextCursor(cur)
        self.text.setFocus()

    def _list(self) -> None:
        sel = self._selection() or tr("item")
        items = "".join(f"<li>{line}</li>\n" for line in sel.split("\n") if line.strip())
        self.text.textCursor().insertText(f"<ul>\n{items}</ul>")
        self.text.setFocus()

    def _link(self) -> None:
        cur = self.text.textCursor()
        sel = self._selection() or tr("link")
        start = cur.selectionStart()
        head = '<a href="'
        cur.insertText(f'{head}https://">{sel}</a>')
        cur.setPosition(start + len(head))
        cur.movePosition(cur.MoveOperation.Right, cur.MoveMode.KeepAnchor, len("https://"))
        self.text.setTextCursor(cur)
        self.text.setFocus()

    # ---- preview and commits -------------------------------------------------------------------------
    def _text_changed(self) -> None:
        if not self._loading:
            self._update_preview()

    def _update_preview(self) -> None:
        source = self.text.toPlainText()
        rich = R.looks_like_html(source) or "\n" in source.strip()
        self.preview.setVisible(rich)
        if rich:
            self.preview.setHtml(R.clean_html(source))

    def _commit_text(self) -> None:
        if self._loading:
            return
        text = self.text.toPlainText()
        if text != self._shown[0]:
            self._shown = (text, self._shown[1])
            self.changed.emit(text, None)

    def _icon_picked(self, _i) -> None:
        if self._loading:
            return
        icon = self.icon_box.currentData()
        self._shown = (self._shown[0], icon)
        self.changed.emit(None, icon)


class LabelPopover(QFrame):
    """A small window, not modal, next to the click that made a label: write it and pick its icon. Enter on its own is a line break;
    Ctrl+Enter, «Done» or Esc closes it (what was written is kept)."""

    def __init__(self, on_change, on_close=None, parent=None) -> None:
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint)
        self.setFrameShape(QFrame.StyledPanel)
        self.setAutoFillBackground(True)
        self.on_change, self.on_close = on_change, on_close
        self.label_id = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        self.form = LabelForm(rows=3)
        self.form.changed.connect(self._changed)
        lay.addWidget(self.form)
        row = QHBoxLayout()
        row.addStretch(1)
        self.done = QToolButton()
        self.done.setText(tr("Done"))
        self.done.setToolTip(tr("Close this window (Ctrl+Enter). What you wrote is kept."))
        self.done.clicked.connect(lambda _c=False: self.finish())
        row.addWidget(self.done)
        lay.addLayout(row)
        self.setMinimumWidth(260)
        self.resize(300, self.sizeHint().height())
        QShortcut(QKeySequence("Escape"), self, activated=self.finish, context=Qt.WindowShortcut)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.finish, context=Qt.WindowShortcut)

    def open_for(self, label_id: str, text: str, icon: str, global_pos: QPoint | None = None) -> None:
        if self.isVisible():
            self.form._commit_text()                  # what was written for the previous label is kept
        self.label_id = label_id
        self.form.set_values(text, icon)
        if global_pos is not None:
            self.adjustSize()
            screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
            area = screen.availableGeometry()
            x = min(max(area.left(), global_pos.x() + 16), area.right() - self.width())
            y = min(max(area.top(), global_pos.y() + 16), area.bottom() - self.height())
            self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(0, self.form.text.setFocus)

    def _changed(self, text, icon) -> None:
        if self.label_id is not None:
            self.on_change(self.label_id, text, icon)

    def finish(self) -> None:
        self.form._commit_text()
        self.hide()
        self.label_id = None
        if self.on_close is not None:
            self.on_close()
