# SPDX-License-Identifier: GPL-3.0-or-later
"""Editing one label: a form (text with a few formatting buttons, icon, a small preview) and the little window that opens by the
click that makes a label. Only the screen: what is written is stored by :mod:`labels` (one undo step per change) and cleaned for the
page by :mod:`rich_text`."""
from __future__ import annotations

import base64
import re

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QImage, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QSizePolicy,
                               QTextBrowser, QToolButton, QVBoxLayout, QWidget)

from . import icons, rich_text as R
from .texts import tr

#: The names of the icons as the person sees them.
ICON_NAMES = (("info", "Information"), ("material", "Material"), ("door", "Door"), ("window", "Window"),
              ("light", "Lamp"), ("plant", "Plant"), ("stairs", "Stairs"), ("star", "Highlight"))


#: A picture in a label is scaled to this width (pixels) and saved as JPEG: sharp enough for a page, 30-60 KB.
IMAGE_WIDTH = 480
IMAGE_QUALITY = 80


def encode_image(image: QImage, max_width: int = IMAGE_WIDTH, quality: int = IMAGE_QUALITY, max_bytes: int | None = None):
    """``(data URI, width, height)`` of the picture scaled to at most ``max_width`` pixels wide and saved as JPEG (a transparent
    picture is put on white first); lowered in quality and size until it weighs less than ``max_bytes`` (default: what the page takes).
    None when the picture cannot be encoded."""
    from . import rich_text as R
    max_bytes = max_bytes or R.MAX_IMAGE_BYTES
    if image.isNull():
        return None
    img = image
    if img.hasAlphaChannel():
        flat = QImage(img.size(), QImage.Format_RGB32)
        flat.fill(QColor(255, 255, 255))
        p = QPainter(flat)
        p.drawImage(0, 0, img)
        p.end()
        img = flat
    img = img.convertToFormat(QImage.Format_RGB32)
    if img.width() > max_width:
        img = img.scaledToWidth(max_width, Qt.SmoothTransformation)
    for _attempt in range(8):
        data = QByteArray()
        buf = QBuffer(data)
        buf.open(QIODevice.WriteOnly)
        ok = img.save(buf, "JPEG", quality)
        buf.close()
        if not ok:
            return None
        if data.size() <= max_bytes:
            return "data:image/jpeg;base64," + base64.b64encode(bytes(data)).decode("ascii"), img.width(), img.height()
        if quality > 50:
            quality -= 15
        else:
            img = img.scaledToWidth(max(32, int(img.width() * 0.8)), Qt.SmoothTransformation)
    return None


def _image_icon() -> QIcon:
    """A little picture (a frame, a hill and a sun), drawn here so that the button shows something."""
    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    ink = QColor(QGuiApplication.palette().text().color())
    p.setPen(QPen(ink, 3.2))
    p.drawRoundedRect(6, 9, 36, 30, 4, 4)
    p.drawPolyline([QPoint(8, 35), QPoint(19, 22), QPoint(27, 30), QPoint(33, 25), QPoint(41, 34)])
    p.setBrush(ink)
    p.drawEllipse(30, 14, 6, 6)
    p.end()
    return QIcon(pm)


from html import escape as html_escape  # noqa: E402


class _TextEdit(QPlainTextEdit):
    committed = Signal()
    image_pasted = Signal(object)

    def canInsertFromMimeData(self, source):  # noqa: N802 (Qt)
        return source.hasImage() or super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source):  # noqa: N802 (Qt)
        if source.hasImage():
            image = source.imageData()
            if isinstance(image, QImage) and not image.isNull():
                self.image_pasted.emit(image)
                return
        super().insertFromMimeData(source)

    def focusOutEvent(self, event):  # noqa: N802 (Qt)
        super().focusOutEvent(event)
        self.committed.emit()


class LabelForm(QWidget):
    """``text`` (a plain-text editor: plain text or a little HTML), the formatting buttons, ``icon_box`` and a preview.

    ``changed(text, icon)`` is emitted when the person finishes with the text (leaves it, or Ctrl+Enter) or picks an icon;
    the owner stores it. ``set_values`` shows a label without emitting anything."""

    changed = Signal(object, object, object)   # text or None, icon or None, pictures or None
    failed = Signal(str)                       # a picture that could not be added (the owner says so)

    def __init__(self, parent=None, rows: int = 3) -> None:
        super().__init__(parent)
        self._loading = False
        self._shown = ("", "info")
        self._images: list = []                # [{id, ref, alt, w, h}] of the label shown
        self._pending: dict = {}               # id -> data URI of a picture added and not stored yet
        #: Where the pictures of the document are (``{ref: data URI}``); the owner sets it.
        self.media_source = lambda: {}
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
        self.text.image_pasted.connect(self.add_image)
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
            b.setFixedSize(26, 26)
            b.setStyleSheet("padding: 0px;")        # the shared style's padding would crush the letter
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _c=False, f=fn: f())
            bar.addWidget(b)
            self.format_buttons.append(b)
        self.image_button = QToolButton()
        self.image_button.setIcon(_image_icon())
        self.image_button.setIconSize(QSize(18, 18))
        self.image_button.setToolTip(tr("Add a picture from a file (a picture on the clipboard can be pasted with Ctrl+V)."))
        self.image_button.setAutoRaise(True)
        self.image_button.setFixedSize(26, 26)
        self.image_button.setStyleSheet("padding: 0px;")
        self.image_button.setFocusPolicy(Qt.NoFocus)
        self.image_button.clicked.connect(lambda _c=False: self._pick_image())
        bar.addWidget(self.image_button)
        self.format_buttons.append(self.image_button)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.icon_box = QComboBox()
        self.icon_box.setIconSize(QSize(20, 20))
        self.icon_box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.icon_box.setMinimumContentsLength(12)
        self.icon_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.icon_box.setToolTip(tr("The icon the label has in the visit."))
        for key, name in ICON_NAMES:
            self.icon_box.addItem(icons.icon("tag_" + key), tr(name), key)
        self.icon_box.activated.connect(self._icon_picked)
        names = [self.icon_box.itemText(i) for i in range(self.icon_box.count())]
        wide = max((self.icon_box.fontMetrics().horizontalAdvance(n) for n in names), default=60) + 20 + 44
        self.icon_box.setMinimumWidth(min(wide, 200))                  # the longest name, an icon and the arrow: never cut
        self.icon_box.view().setMinimumWidth(wide)
        lay.addWidget(self.icon_box)               # on its own row: beside the six buttons there is no room in a narrow window

        self.images_box = QVBoxLayout()
        self.images_box.setContentsMargins(0, 0, 0, 0)
        self.images_box.setSpacing(2)
        lay.addLayout(self.images_box)
        self._rows: list = []

        self.preview = QTextBrowser()
        self.preview.setOpenLinks(False)
        self.preview.setOpenExternalLinks(False)
        self.preview.setMaximumHeight(84)
        self.preview.setToolTip(tr("How the text will look in the visit."))
        self.preview.hide()
        lay.addWidget(self.preview)

    # ---- what is shown ---------------------------------------------------------------------------
    def set_values(self, text: str, icon: str, images=()) -> None:
        self._loading = True
        try:
            if self.text.toPlainText() != text:
                self.text.setPlainText(text)
            self.icon_box.setCurrentIndex(max(0, self.icon_box.findData(icon)))
            self._shown = (text, icon)
            self._images = [dict(i) for i in images or ()]
            self._pending = {}
        finally:
            self._loading = False
        self._rebuild_rows()
        self._update_preview()

    def values(self) -> tuple:
        return self.text.toPlainText(), self.icon_box.currentData()

    # ---- the pictures ------------------------------------------------------------------------------
    def _pick_image(self) -> None:
        path, _f = QFileDialog.getOpenFileName(self, tr("Add a picture"), "", tr("Pictures") + " (*.png *.jpg *.jpeg *.webp *.bmp *.gif)")
        if path:
            self.add_image(QImage(path))

    def add_image(self, image: QImage, alt: str = "") -> bool:
        """Scale the picture, keep it with the label and put its marker (``[img N]``) in the text at the cursor: ONE change."""
        if self._loading:
            return False
        done = encode_image(image)
        if done is None:
            self.failed.emit(tr("That picture could not be added."))
            return False
        uri, w, h = done
        n = max([i["id"] for i in self._images] + [0]) + 1
        self._images.append({"id": n, "ref": "", "alt": alt, "w": w, "h": h})
        self._pending[n] = uri
        self.text.textCursor().insertText(f"[img {n}]")
        self._rebuild_rows()
        self._update_preview()
        self._shown = (self.text.toPlainText(), self._shown[1])
        self.changed.emit(self.text.toPlainText(), None, self._images_for_store())
        return True

    def adopt_images(self, images) -> None:
        """The document now holds the pictures as ``images`` says (``ref`` filled in): take that, without touching the text."""
        self._images = [dict(i) for i in images or ()]
        self._pending = {}
        self._rebuild_rows()

    def _images_for_store(self) -> list:
        """The pictures as :func:`labels.set_label` takes them: the new ones carry their ``data``."""
        out = []
        for i in self._images:
            i = dict(i)
            if i["id"] in self._pending:
                i["data"] = self._pending[i["id"]]
            out.append(i)
        return out

    def _used_images(self) -> list:
        used = {int(n) for n in re.findall(r"\[img (\d+)\]", self.text.toPlainText())}
        return [i for i in self._images if i["id"] in used]

    def _lookup(self, image: dict):
        return self._pending.get(image["id"]) or self.media_source().get(image["ref"])

    def _resolved(self) -> list:
        out = []
        for i in self._images:
            src = self._lookup(i)
            if src:
                out.append({"id": i["id"], "src": src, "alt": i["alt"], "w": i["w"], "h": i["h"]})
        return out

    def _rebuild_rows(self) -> None:
        for row in self._rows:                           # (not reparented: hidden and deleted)
            self.images_box.removeWidget(row)
            row.hide()
            row.deleteLater()
        self._rows = []
        for image in self._images:
            row = QWidget()
            lay = QHBoxLayout(row)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(3)
            thumb = QLabel()
            thumb.setFixedSize(40, 30)
            thumb.setToolTip(f"[img {image['id']}]")
            src = self._lookup(image)
            if src:
                pm = QPixmap()
                pm.loadFromData(base64.b64decode(src.split(",", 1)[1]))
                thumb.setPixmap(pm.scaled(40, 30, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            lay.addWidget(thumb)
            alt = QLineEdit(image["alt"])
            alt.setPlaceholderText(tr("Describe the picture"))
            alt.setToolTip(tr("What the picture shows (read by screen readers, and shown if it cannot load)."))
            alt.editingFinished.connect(lambda i=image["id"], w=alt: self._alt_changed(i, w.text()))
            lay.addWidget(alt, 1)
            rm = QToolButton()
            rm.setText("×")
            rm.setAutoRaise(True)
            rm.setFixedSize(20, 24)
            rm.setToolTip(tr("Remove the picture"))
            rm.clicked.connect(lambda _c=False, i=image["id"]: self._remove_image(i))
            lay.addWidget(rm)
            self.images_box.addWidget(row)
            self._rows.append(row)

    def _alt_changed(self, image_id: int, alt: str) -> None:
        for i in self._images:
            if i["id"] == image_id and i["alt"] != alt:
                i["alt"] = alt
                self._update_preview()
                self.changed.emit(None, None, self._images_for_store())

    def _remove_image(self, image_id: int) -> None:
        self._images = [i for i in self._images if i["id"] != image_id]
        text = self.text.toPlainText().replace(f"[img {image_id}]", "")
        self._loading = True
        self.text.setPlainText(text)
        self._loading = False
        self._rebuild_rows()
        self._update_preview()
        self._shown = (text, self._shown[1])
        self.changed.emit(text, None, self._images_for_store())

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
        """The preview is what the page will show: exactly the ``html`` that :func:`rich_text.export_fields` gives. It is there only when
        that differs from the plain text (markup that does something, several lines, a picture): empty marks such as ``<b></b>``,
        spaces or blank lines leave nothing to preview."""
        fields = R.export_fields(self.text.toPlainText(), self._resolved())
        cleaned = fields.get("html", "")
        visible = cleaned
        while True:                                               # marks with nothing inside do nothing on the page
            shorter = re.sub(r"<(b|i|u|a|li|ul|ol|p|h3|h4)\b[^>]*></\1>", "", visible)
            if shorter == visible:
                break
            visible = shorter
        rich = bool(visible.strip()) and visible != html_escape(fields["text"], quote=False)
        self.preview.setVisible(rich)
        if rich:
            self.preview.setHtml(cleaned)

    def _commit_text(self) -> None:
        if self._loading:
            return
        text = self.text.toPlainText()
        used = self._used_images()
        pruned = len(used) != len(self._images)             # a marker deleted by hand: its picture goes too
        if text != self._shown[0] or pruned:
            if pruned:
                self._images = used
                self._rebuild_rows()
            self._shown = (text, self._shown[1])
            self.changed.emit(text, None, self._images_for_store() if (pruned or self._pending) else None)

    def _icon_picked(self, _i) -> None:
        if self._loading:
            return
        icon = self.icon_box.currentData()
        self._shown = (self._shown[0], icon)
        self.changed.emit(None, icon, None)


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

    def open_for(self, label_id: str, text: str, icon: str, global_pos: QPoint | None = None, images=()) -> None:
        if self.isVisible():
            self.form._commit_text()                  # what was written for the previous label is kept
        self.label_id = label_id
        self.form.set_values(text, icon, images)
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

    def _changed(self, text, icon, images) -> None:
        if self.label_id is not None:
            self.on_change(self.label_id, text, icon, images)

    def finish(self) -> None:
        self.form._commit_text()
        self.hide()
        self.label_id = None
        if self.on_close is not None:
            self.on_close()
