# SPDX-License-Identifier: GPL-3.0-or-later
"""Editing one label: ONE window (a normal one: it moves, it resizes, it remembers where it was and how big) whose text is edited as it
will look in the visit (what you see is the final view; there is no HTML to write), with the buttons of any text editor (bold, italic,
underline, a title, lists, a link, a picture, a video, clear the format), the icon of the label and the pictures' descriptions.

The window opens in two ways, with the same code and the same look: by the click that makes a label, and from the label's own
«Edit». Only the screen: what is written is stored by :mod:`labels` (one undo step per change) and cleaned for the page by
:mod:`rich_text`. What is stored stays what it always was: plain text or a little HTML (``[img N]`` for a picture and
``[video ADDRESS]`` for a video); :func:`document_to_source` and :func:`editor_html` go between that and the editor.
HTML that is pasted is cleaned to what a label admits (:func:`rich_text.sanitize_pasted`)."""
from __future__ import annotations

import base64
import re
from html import escape as html_escape

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPoint, QRect, QSettings, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QKeySequence, QPainter, QPixmap, QShortcut, QTextBlockFormat,
                           QTextCharFormat, QTextCursor, QTextFormat, QTextImageFormat, QTextListFormat)
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMenu, QSizePolicy,
                               QTextEdit, QToolButton, QVBoxLayout, QWidget)

from . import icons, rich_text as R, videos
from .texts import tr

#: The names of the icons as the person sees them.
ICON_NAMES = (("info", "Information"), ("material", "Material"), ("door", "Door"), ("window", "Window"),
              ("light", "Lamp"), ("plant", "Plant"), ("stairs", "Stairs"), ("star", "Highlight"),
              ("lift", "Lift"), ("arrow", "Arrow"), ("place", "Place"), ("furniture", "Furniture"), ("bed", "Bedroom"),
              ("bath", "Bathroom"), ("kitchen", "Kitchen"), ("water", "Water"))


#: A picture in a label is scaled to this width (pixels) and saved as JPEG: sharp enough for a page, 30-60 KB.
IMAGE_WIDTH = 480
IMAGE_QUALITY = 80

#: How the editor names what is not text. A picture is ``ingetrazo-img:N``; a video is a link to ``ingetrazo-video:ADDRESS``.
IMG_PREFIX = "ingetrazo-img:"
VIDEO_PREFIX = "ingetrazo-video:"
VIEW_PREFIX = "ingetrazo-view:"             # a button that takes to another point of the visit: ``ingetrazo-view:ID``
_VIEW = re.compile(r"\[view ([A-Za-z0-9][A-Za-z0-9_-]{0,63})\]")
_WARN = "#d9731f"
_IMG_NAME = re.compile(r"ingetrazo-img:(\d+)")
_MARKER = re.compile(r"\[img (\d+)\]")
#: Plain text pasted is HTML only when it holds a real tag (not a «<» and a «>» with words between them).
_TAGGY = re.compile(r"</?(?:b|strong|i|em|u|br|p|ul|ol|li|h[1-6]|a|div|span|font|table|tr|td|img)(?![A-Za-z0-9])[^<>]*>", re.I)
HEADING_LEVEL = 3


def encode_image(image: QImage, max_width: int = IMAGE_WIDTH, quality: int = IMAGE_QUALITY, max_bytes: int | None = None):
    """``(data URI, width, height)`` of the picture scaled to at most ``max_width`` pixels wide and saved as JPEG (a transparent
    picture is put on white first); lowered in quality and size until it weighs less than ``max_bytes`` (default: what the page takes).
    None when the picture cannot be encoded."""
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


# ---- between what is stored and what the editor shows ----------------------------------------------------------
def _chip_style() -> str:
    pal = QGuiApplication.palette()
    c, t = pal.mid().color(), pal.text().color()
    return f"background-color: rgb({c.red()},{c.green()},{c.blue()}); color: rgb({t.red()},{t.green()},{t.blue()}); text-decoration: none;"


def view_text(views: dict, pid: str) -> str:
    """What a button to a view says in the editor."""
    return "→ " + (views[pid] if pid in views else tr("This view is gone"))


def editor_html(source: str, images=(), views=None) -> str:
    """The stored text as the HTML the editor loads: cleaned like the page's (so the editor shows what the page shows), pictures as
    ``<img src="ingetrazo-img:N">`` (the editor holds their pixels) and videos as a link to ``ingetrazo-video:ADDRESS``."""
    cleaned = R.clean_html(source)
    sizes = {int(i["id"]): i for i in images or ()}

    def pic(m):
        i = sizes.get(int(m.group(1)))
        if i is None:
            return m.group(0)
        size = f' width="{int(i["w"])}" height="{int(i["h"])}"' if i.get("w") and i.get("h") else ""
        return f'<img src="{IMG_PREFIX}{i["id"]}" alt="{html_escape(str(i.get("alt") or ""), quote=True)}"{size}>'
    cleaned = _MARKER.sub(pic, cleaned)
    chip = _chip_style()
    if views is not None:                                    # the points of the visit, {id: name}: a button says the name it has now
        cleaned = _VIEW.sub(lambda m: f'<a href="{VIEW_PREFIX}{m.group(1)}" style="{chip}{"" if m.group(1) in views else f" color: {_WARN};"}">'
                                      f"{html_escape(view_text(views, m.group(1)), quote=False)}</a>", cleaned)
    return re.sub(r'<a href="([^"]*)" data-video="[a-z]+">', lambda m: f'<a href="{VIDEO_PREFIX}{m.group(1)}" style="{chip}">', cleaned)


_ORDERED = {QTextListFormat.ListDecimal, QTextListFormat.ListLowerAlpha, QTextListFormat.ListUpperAlpha,
            QTextListFormat.ListLowerRoman, QTextListFormat.ListUpperRoman}


def _fragment(frag, plain_heading: bool):
    """``(markup, plain, tagged)`` of a piece of a paragraph: the text as stored, with its marks, and without them."""
    fmt = frag.charFormat()
    if fmt.isImageFormat() and "\ufffc" in frag.text():             # (text typed right after a picture may carry its format: that is text)
        m = _IMG_NAME.fullmatch(fmt.toImageFormat().name())
        marker = f"[img {m.group(1)}]" if m else ""
        rest = html_escape(frag.text().replace("\ufffc", ""), quote=False)
        return marker * frag.text().count("\ufffc") + rest, marker * frag.text().count("\ufffc") + frag.text().replace("\ufffc", ""), False
    text = frag.text().replace("￼", "").replace(" ", "\n").replace(" ", " ")
    if not text:
        return "", "", False
    href = fmt.anchorHref() if fmt.isAnchor() else ""
    if href.startswith(VIDEO_PREFIX):
        marker = f"[video {href[len(VIDEO_PREFIX):]}]"
        return marker, marker, False
    if href.startswith(VIEW_PREFIX):
        marker = f"[view {href[len(VIEW_PREFIX):]}]"
        return marker, marker, False
    markup = html_escape(text, quote=False)
    tagged = False
    safe = R.safe_href(href) if href else None
    if not plain_heading and fmt.fontWeight() >= 600:
        markup, tagged = f"<b>{markup}</b>", True
    if fmt.fontItalic():
        markup, tagged = f"<i>{markup}</i>", True
    if fmt.fontUnderline() and not safe:
        markup, tagged = f"<u>{markup}</u>", True
    if safe:
        markup, tagged = f'<a href="{html_escape(safe, quote=True)}">{markup}</a>', True
    return markup, text, tagged


def document_to_source(doc) -> str:
    """What the editor holds, as the text a label stores: plain text when there is nothing but text (so a plain label stays plain), else
    the little HTML of :mod:`rich_text` (bold, italic, underline, links, a title, lists; ``[img N]`` and ``[video ADDRESS]`` for what
    is not text). Paragraphs are lines; a list is its items; a nested list is flattened."""
    items: list = []                        # (kind, markup, plain); kind: p, h3, h4, ul, ol
    tagged_any = False
    block = doc.begin()
    while block.isValid():
        level = block.blockFormat().headingLevel()
        lst = block.textList()
        kind = "p"
        if lst is not None:
            kind = "ol" if lst.format().style() in _ORDERED else "ul"
        elif level:
            kind = "h3" if level <= HEADING_LEVEL else "h4"
        markup, plain = [], []
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            if frag.isValid():
                m, t, tagged = _fragment(frag, plain_heading=bool(level))
                markup.append(m)
                plain.append(t)
                tagged_any = tagged_any or tagged
            it += 1
        items.append((kind, "".join(markup), "".join(plain)))
        block = block.next()
    tagged_any = tagged_any or any(k != "p" for k, _m, _p in items)
    if not tagged_any:
        text = "\n".join(p for _k, _m, p in items)
        if not R.looks_like_html(text):
            return text.strip("\n")
    out: list = []
    prev = None
    for kind, markup, _plain in items:
        if prev in ("ul", "ol") and kind != prev:
            out.append(f"</{prev}>")
        if kind == "p":
            out.append(("\n" if prev == "p" else "") + markup)
        elif kind in ("h3", "h4"):
            out.append(f"<{kind}>{markup}</{kind}>")
        else:
            if prev != kind:
                out.append(f"<{kind}>")
            out.append(f"<li>{markup}</li>")
        prev = kind
    if prev in ("ul", "ol"):
        out.append(f"</{prev}>")
    source = "".join(out).strip("\n")
    if not tagged_any:                                   # plain text that looks like markup: keep it text with a paragraph around it
        source = f"<p>{source}</p>"
    return re.sub(r"</(b|i|u)><\1>", "", source)


# ---- the editor ------------------------------------------------------------------------------------------------
class RichEdit(QTextEdit):
    """The text of a label, edited as it will look. Pasting never brings a font, a colour or markup that a label does not admit: HTML is
    converted to what is admitted (and ``pasted_html`` says so), plain text that holds markup is taken as HTML, a picture is added to
    the label (``image_pasted``)."""

    committed = Signal()
    image_pasted = Signal(object)
    pasted_html = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._pixmaps: dict = {}                 # picture id -> pixmap, for the pictures the document holds
        self.setAcceptRichText(True)
        self.setTabChangesFocus(True)
        self.document().setDefaultStyleSheet(
            "h3 { font-size: large; } a { color: %s; } img { margin: 4px; }" % QGuiApplication.palette().link().color().name())

    # -- pictures -------------------------------------------------------------------------------------------
    def set_pixmaps(self, pixmaps: dict) -> None:
        self._pixmaps = dict(pixmaps)

    def loadResource(self, kind, name):  # noqa: N802 (Qt)
        text = name.toString() if isinstance(name, QUrl) else str(name)
        m = _IMG_NAME.fullmatch(text)
        if m and int(m.group(1)) in self._pixmaps:
            return self._pixmaps[int(m.group(1))]
        return super().loadResource(kind, name)

    # -- what comes in --------------------------------------------------------------------------------------
    def canInsertFromMimeData(self, source):  # noqa: N802 (Qt)
        return source.hasImage() or super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source):  # noqa: N802 (Qt)
        if source.hasImage() and not source.hasHtml():
            image = source.imageData()
            if isinstance(image, QImage) and not image.isNull():
                self.image_pasted.emit(image)
                return
        if source.hasHtml():
            self._insert_clean(source.html(), notice=True)
            return
        if source.hasImage():
            image = source.imageData()
            if isinstance(image, QImage) and not image.isNull():
                self.image_pasted.emit(image)
                return
        text = source.text() if source.hasText() else ""
        if text and _TAGGY.search(text):                       # HTML written out as text: it is HTML all the same
            self._insert_clean(text, notice=True)
        elif text:
            self.textCursor().insertText(text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", " "))

    def _insert_clean(self, markup: str, notice: bool = False) -> None:
        cleaned = R.sanitize_pasted(markup)
        if not cleaned:
            return
        if R.looks_like_html(cleaned):
            self.textCursor().insertHtml(editor_html(cleaned))
        else:
            self.textCursor().insertText(cleaned.replace("\n", " "))
        if notice:
            self.pasted_html.emit()

    def focusOutEvent(self, event):  # noqa: N802 (Qt)
        super().focusOutEvent(event)
        self.committed.emit()

    def keyPressEvent(self, event):  # noqa: N802 (Qt)
        heading = self.textCursor().blockFormat().headingLevel() > 0
        super().keyPressEvent(event)
        if heading and event.key() in (Qt.Key_Return, Qt.Key_Enter) and not event.modifiers() & Qt.ControlModifier:
            cur = self.textCursor()
            if not cur.block().text():                           # a new line after a title is not a title
                cur.setBlockFormat(QTextBlockFormat())
                self.setCurrentCharFormat(QTextCharFormat())


# ---- the form --------------------------------------------------------------------------------------------------
BAR_STYLE = ("QFrame#fmtbar { background: palette(alternate-base); border-radius: 6px; }"
             "QFrame#fmtbar QToolButton { border: none; border-radius: 5px; background: transparent; padding: 0px; }"
             "QFrame#fmtbar QToolButton:hover { background: rgba(128,128,128,60); }"
             "QFrame#fmtbar QToolButton:checked { background: rgba(232,116,42,70); }"
             "QFrame#fmtsep { background: rgba(128,128,128,90); }")


class LabelForm(QWidget):
    """The label's text (as it will look), the buttons of a text editor, the descriptions of its pictures and its icon.

    ``changed(text, icon, pictures)`` is emitted when the person finishes with the text (leaves it, or Ctrl+Enter), adds or removes a
    picture, or picks an icon; the owner stores it. ``set_values`` shows a label without emitting anything."""

    changed = Signal(object, object, object)   # text or None, icon or None, pictures or None
    failed = Signal(str)                       # something that could not be added (the owner says so)
    notice = Signal(str)                       # something worth telling (pasted HTML was cleaned)

    def __init__(self, parent=None, rows: int = 6) -> None:
        super().__init__(parent)
        self._loading = False
        self._normal = ""                      # the stored text as the editor writes it back: the editor is only «changed» when it differs
        self._icon = "info"
        self._images: list = []                # [{id, ref, alt, w, h}] of the label shown
        self._pending: dict = {}               # id -> data URI of a picture added and not stored yet
        #: Where the pictures of the document are (``{ref: data URI}``); the owner sets it.
        self.media_source = lambda: {}
        #: The views a button can take to: ``[(zone name, [(point id, name)])]``; the owner sets it.
        self.views_source = lambda: []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        self.buttons: dict = {}
        lay.addWidget(self._build_bar())

        self.text = RichEdit()
        self.text.setPlaceholderText(tr("What it says"))
        self.text.setToolTip(tr("Write what the label says: this is how it will look in the visit. Enter makes a new line; "
                                "Ctrl+Enter closes the window. HTML that you paste is converted to what a label admits."))
        self.text.setMinimumHeight(self.text.fontMetrics().lineSpacing() * rows + 14)
        self.text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.text.committed.connect(self._commit_text)
        self.text.image_pasted.connect(self.add_image)
        self.text.pasted_html.connect(lambda: self.notice.emit(tr("HTML pasted: only what a label admits was kept.")))
        self.text.cursorPositionChanged.connect(self._sync_buttons)
        self.text.currentCharFormatChanged.connect(lambda _f: self._sync_buttons())
        lay.addWidget(self.text, 1)
        QShortcut(QKeySequence("Ctrl+Return"), self.text, activated=self._commit_text, context=Qt.WidgetShortcut)
        QShortcut(QKeySequence("Ctrl+Enter"), self.text, activated=self._commit_text, context=Qt.WidgetShortcut)

        self.images_box = QVBoxLayout()
        self.images_box.setContentsMargins(0, 0, 0, 0)
        self.images_box.setSpacing(2)
        lay.addLayout(self.images_box)
        self._rows: list = []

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
        lay.addWidget(self.icon_box)

    # ---- the bar -----------------------------------------------------------------------------------------
    def _build_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("fmtbar")
        bar.setStyleSheet(BAR_STYLE)
        row = QHBoxLayout(bar)
        row.setContentsMargins(4, 3, 4, 3)
        row.setSpacing(2)

        def sep():
            line = QFrame()
            line.setObjectName("fmtsep")
            line.setFixedSize(1, 20)
            row.addSpacing(3)
            row.addWidget(line)
            row.addSpacing(3)

        def button(key, icon_key, tip, fn, checkable=False):
            b = QToolButton()
            b.setIcon(icons.icon(icon_key))
            b.setIconSize(QSize(18, 18))
            b.setFixedSize(28, 28)
            b.setToolTip(tr(tip))
            b.setCheckable(checkable)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _c=False, f=fn: f())
            row.addWidget(b)
            self.buttons[key] = b
        button("heading", "fmt_heading", "Title", self._heading, True)
        sep()
        button("bold", "fmt_bold", "Bold (Ctrl+B)", lambda: self._toggle("bold"), True)
        button("italic", "fmt_italic", "Italic (Ctrl+I)", lambda: self._toggle("italic"), True)
        button("underline", "fmt_underline", "Underline (Ctrl+U)", lambda: self._toggle("underline"), True)
        button("clear", "fmt_clear", "Clear the format of the selection", self._clear_format)
        sep()
        button("bullets", "fmt_list", "Bulleted list", lambda: self._list(QTextListFormat.ListDisc), True)
        button("numbers", "fmt_olist", "Numbered list", lambda: self._list(QTextListFormat.ListDecimal), True)
        sep()
        button("link", "fmt_link", "Link", self._link)
        button("view", "fmt_view", "Button to another view of the visit: choose which one. Put several and you have a lift.", self._view_menu)
        button("image", "fmt_image", "Add a picture from a file (a picture on the clipboard can be pasted with Ctrl+V).", self._pick_image)
        button("video", "fmt_video", "Video: a link to YouTube, Vimeo or a .mp4/.webm file", self._video)
        row.addStretch(1)
        self.image_button = self.buttons["image"]
        self.format_buttons = list(self.buttons.values())
        return bar

    def _sync_buttons(self) -> None:
        """The buttons show what is true where the cursor is."""
        cur = self.text.textCursor()
        fmt = self.text.currentCharFormat()
        blk = cur.block()
        lst = blk.textList()
        level = blk.blockFormat().headingLevel()
        state = {"bold": fmt.fontWeight() >= 600 and not level, "italic": fmt.fontItalic(),
                 "underline": fmt.fontUnderline() and not fmt.isAnchor(), "heading": bool(level),
                 "bullets": lst is not None and lst.format().style() not in _ORDERED,
                 "numbers": lst is not None and lst.format().style() in _ORDERED}
        for key, on in state.items():
            b = self.buttons[key]
            b.blockSignals(True)
            b.setChecked(bool(on))
            b.blockSignals(False)

    # ---- what is shown -----------------------------------------------------------------------------------
    def set_values(self, text: str, icon: str, images=()) -> None:
        self._loading = True
        try:
            self._images = [dict(i) for i in images or ()]
            self._pending = {}
            self._icon = icon
            self.icon_box.setCurrentIndex(max(0, self.icon_box.findData(icon)))
            self._load_text(text)
        finally:
            self._loading = False
        self._rebuild_rows()

    def _load_text(self, text: str) -> None:
        pix = {}
        for i in self._images:
            src = self._lookup(i)
            if src:
                pm = QPixmap()
                pm.loadFromData(base64.b64decode(src.split(",", 1)[1]))
                if not pm.isNull():
                    pix[i["id"]] = pm
        self.text.set_pixmaps(pix)
        known = [i for i in self._images if i["id"] in pix]
        self.text.setHtml(editor_html(text, known, self._views()))
        self.text.document().clearUndoRedoStacks()               # Ctrl+Z must not bring back the text of the label shown before
        self.text.setCurrentCharFormat(QTextCharFormat())        # nor must typing go on in the format the last one ended with
        self._normal = self.source()

    def source(self) -> str:
        """What the editor holds, as the text a label stores."""
        return document_to_source(self.text.document())

    def values(self) -> tuple:
        return self.source(), self.icon_box.currentData()

    # ---- the pictures ------------------------------------------------------------------------------------
    def _pick_image(self) -> None:
        path, _f = QFileDialog.getOpenFileName(self, tr("Add a picture"), "", tr("Pictures") + " (*.png *.jpg *.jpeg *.webp *.bmp *.gif)")
        if path:
            self.add_image(QImage(path))

    def add_image(self, image: QImage, alt: str = "") -> bool:
        """Scale the picture, keep it with the label and put it in the text at the cursor: ONE change."""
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
        pm = QPixmap()
        pm.loadFromData(base64.b64decode(uri.split(",", 1)[1]))
        pixmaps = dict(self.text._pixmaps)
        pixmaps[n] = pm
        self.text.set_pixmaps(pixmaps)
        fmt = QTextImageFormat()
        fmt.setName(f"{IMG_PREFIX}{n}")
        fmt.setWidth(w)
        fmt.setHeight(h)
        self.text.textCursor().insertImage(fmt)
        self._rebuild_rows()
        self._normal = self.source()
        self.changed.emit(self._normal, None, self._images_for_store())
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

    def _used_images(self, source: str | None = None) -> list:
        used = {int(n) for n in _MARKER.findall(self.source() if source is None else source)}
        return [i for i in self._images if i["id"] in used]

    def _lookup(self, image: dict):
        return self._pending.get(image["id"]) or self.media_source().get(image["ref"])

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
                self.changed.emit(None, None, self._images_for_store())

    def _remove_image(self, image_id: int) -> None:
        """Take the picture out of the label (its place in the text too): ONE change."""
        self._images = [i for i in self._images if i["id"] != image_id]
        doc = self.text.document()
        name = f"{IMG_PREFIX}{image_id}"
        cur = QTextCursor(doc)
        cur.beginEditBlock()
        block = doc.begin()
        while block.isValid():
            it = block.begin()
            spans = []
            while not it.atEnd():
                f = it.fragment()
                if f.isValid() and f.charFormat().isImageFormat() and f.charFormat().toImageFormat().name() == name:
                    spans.append((f.position(), f.length()))
                it += 1
            for pos, length in reversed(spans):
                cur.setPosition(pos)
                cur.setPosition(pos + length, QTextCursor.KeepAnchor)
                cur.removeSelectedText()
            block = block.next()
        cur.endEditBlock()
        self._rebuild_rows()
        self._normal = self.source()
        self.changed.emit(self._normal, None, self._images_for_store())

    def set_editable(self, on: bool) -> None:
        self.text.setEnabled(on)
        self.icon_box.setEnabled(on)
        for b in self.format_buttons:
            b.setEnabled(on)

    # ---- the buttons -------------------------------------------------------------------------------------
    def _toggle(self, what: str) -> None:
        fmt = QTextCharFormat()
        cur_fmt = self.text.currentCharFormat()
        if what == "bold":
            fmt.setFontWeight(QFont.Normal if cur_fmt.fontWeight() >= 600 else QFont.Bold)
        elif what == "italic":
            fmt.setFontItalic(not cur_fmt.fontItalic())
        else:
            fmt.setFontUnderline(not cur_fmt.fontUnderline())
        self.text.mergeCurrentCharFormat(fmt)
        self.text.setFocus()
        self._sync_buttons()

    def _blocks(self) -> list:
        """The paragraphs the selection touches (or the one with the cursor)."""
        cur = self.text.textCursor()
        doc = self.text.document()
        first = doc.findBlock(cur.selectionStart())
        last = doc.findBlock(cur.selectionEnd())
        out = []
        block = first
        while block.isValid():
            out.append(block)
            if block == last:
                break
            block = block.next()
        return out

    def _heading(self) -> None:
        blocks = self._blocks()
        on = not all(b.blockFormat().headingLevel() for b in blocks)
        doc = self.text.document()
        cur = self.text.textCursor()
        cur.beginEditBlock()
        for b in blocks:
            c = QTextCursor(doc)
            c.setPosition(b.position())
            c.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
            bf = QTextBlockFormat()
            bf.setHeadingLevel(HEADING_LEVEL if on else 0)
            c.mergeBlockFormat(bf)
            cf = QTextCharFormat()
            cf.setFontWeight(QFont.Bold if on else QFont.Normal)
            cf.setProperty(QTextFormat.FontSizeAdjustment, 1 if on else 0)
            c.mergeCharFormat(cf)
        cur.endEditBlock()
        cf = QTextCharFormat()
        cf.setFontWeight(QFont.Bold if on else QFont.Normal)
        cf.setProperty(QTextFormat.FontSizeAdjustment, 1 if on else 0)
        self.text.mergeCurrentCharFormat(cf)
        self.text.setFocus()
        self._sync_buttons()

    def _list(self, style) -> None:
        cur = self.text.textCursor()
        lst = cur.block().textList()
        if lst is not None and lst.format().style() == style:      # the same button again takes the list off
            cur.beginEditBlock()
            for b in self._blocks():
                inner = b.textList()
                if inner is not None:
                    inner.remove(b)
                    c = QTextCursor(b)
                    bf = c.blockFormat()
                    bf.setIndent(0)
                    c.setBlockFormat(bf)
            cur.endEditBlock()
        else:
            fmt = QTextListFormat()
            fmt.setStyle(style)
            fmt.setIndent(1)
            cur.createList(fmt)
        self.text.setFocus()
        self._sync_buttons()

    def _clear_format(self) -> None:
        """No bold, italic, underline or link in the selection (and no title or list in its paragraphs)."""
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Normal)
        fmt.setFontItalic(False)
        fmt.setFontUnderline(False)
        fmt.setAnchor(False)
        fmt.setAnchorHref("")
        fmt.setProperty(QTextFormat.FontSizeAdjustment, 0)
        cur = self.text.textCursor()
        cur.beginEditBlock()
        for b in self._blocks():
            c = QTextCursor(b)
            bf = c.blockFormat()
            bf.setHeadingLevel(0)
            c.setBlockFormat(bf)
            inner = b.textList()
            if inner is not None:
                inner.remove(b)
                bf.setIndent(0)
                c.setBlockFormat(bf)
        cur.endEditBlock()
        if cur.hasSelection():
            cur.mergeCharFormat(fmt)
        else:
            sel = QTextCursor(self.text.document())
            sel.setPosition(cur.block().position())
            sel.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
            sel.mergeCharFormat(fmt)
        self.text.mergeCurrentCharFormat(fmt)
        self.text.setFocus()
        self._sync_buttons()

    def _ask(self, title: str, label: str, value: str = "") -> tuple:
        return QInputDialog.getText(self, title, label, QLineEdit.Normal, value)

    def set_link(self, href: str) -> bool:
        """Make the selection (or, with none, the address itself) a link; an empty address takes the link off."""
        cur = self.text.textCursor()
        href = href.strip()
        if not href:
            fmt = QTextCharFormat()
            fmt.setAnchor(False)
            fmt.setAnchorHref("")
            fmt.setFontUnderline(False)
            fmt.setForeground(self.text.palette().text())
            cur.mergeCharFormat(fmt)
            return True
        if not re.match(r"(https?://|mailto:)", href, re.I):
            if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:(?!\d)", href):          # some other scheme (javascript:, data:…): never
                self.failed.emit(tr("A link must start with http://, https:// or mailto:."))
                return False
            href = ("mailto:" if "@" in href and "/" not in href else "https://") + href
        safe = R.safe_href(href)
        if safe is None:
            self.failed.emit(tr("A link must start with http://, https:// or mailto:."))
            return False
        fmt = QTextCharFormat()
        fmt.setAnchor(True)
        fmt.setAnchorHref(safe)
        fmt.setFontUnderline(True)
        fmt.setForeground(self.text.palette().link())
        if cur.hasSelection():
            cur.mergeCharFormat(fmt)
        else:
            cur.insertText(safe, fmt)
            self.text.setCurrentCharFormat(QTextCharFormat())
        return True

    def _link_at_cursor(self) -> str:
        cur = self.text.textCursor()
        fmt = cur.charFormat()
        return fmt.anchorHref() if fmt.isAnchor() and not fmt.anchorHref().startswith((VIDEO_PREFIX, VIEW_PREFIX)) else ""

    def _link(self) -> None:
        value, ok = self._ask(tr("Link"), tr("Address of the link (empty: take the link off)"), self._link_at_cursor() or "https://")
        if ok:
            self.set_link("" if value.strip() == "https://" else value)
        self.text.setFocus()

    def insert_video(self, address: str) -> bool:
        """A video, on a line of its own, at the cursor (only the link is kept: the visit shows the video from its service)."""
        info = videos.parse(address)
        if info is None:
            self.failed.emit(tr("Only https links to YouTube, Vimeo or a .mp4/.webm file can be used as a video."))
            return False
        if len(re.findall(r"\[video ", self.source())) >= videos.MAX_PER_LABEL:
            self.failed.emit(tr("A label can hold up to {n} videos.", n=videos.MAX_PER_LABEL))
            return False
        self._insert_chip(VIDEO_PREFIX + info["url"], f"▶ {videos.label_of(info)}")
        return True

    def _insert_chip(self, href: str, text: str) -> None:
        """Something that is not text (a video, a button to a view), on a line of its own at the cursor."""
        cur = self.text.textCursor()
        cur.beginEditBlock()
        if cur.block().text().strip() or cur.hasSelection():
            cur.clearSelection()
            cur.movePosition(QTextCursor.EndOfBlock)
            cur.insertBlock(QTextBlockFormat(), QTextCharFormat())
        fmt = QTextCharFormat()
        fmt.setAnchor(True)
        fmt.setAnchorHref(href)
        fmt.setBackground(QGuiApplication.palette().mid())
        fmt.setForeground(self.text.palette().text())
        fmt.setFontUnderline(False)
        cur.insertText(text, fmt)
        cur.insertBlock(QTextBlockFormat(), QTextCharFormat())
        cur.endEditBlock()
        self.text.setTextCursor(cur)
        self.text.setCurrentCharFormat(QTextCharFormat())

    def _views(self) -> dict:
        return {pid: name for _zone, points in self.views_source() for pid, name in points}

    def view_menu(self) -> QMenu:
        """The views of the visit, zone by zone; the ones that already have their button in the text are off."""
        menu = QMenu(self)
        there = R.view_refs(self.source())
        zones = [z for z in self.views_source() if z[1]]
        for zone, points in zones:
            if len(zones) > 1:
                menu.addSection(zone)
            for pid, name in points:
                menu.addAction(name, lambda p=pid: self.insert_view(p)).setEnabled(pid not in there)
        if not zones:
            menu.addAction(tr("The visit has no points yet")).setEnabled(False)
        return menu

    def _view_menu(self) -> None:
        b = self.buttons["view"]
        menu = self.view_menu()
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(b.mapToGlobal(b.rect().bottomLeft()))

    def insert_view(self, pid: str) -> bool:
        """A button that takes to the point ``pid``, on a line of its own; its text is the point's name, always the current one."""
        views = self._views()
        if pid not in views:
            return False
        self._insert_chip(VIEW_PREFIX + pid, view_text(views, pid))
        self.text.setFocus()
        return True

    def _video(self) -> None:
        value, ok = self._ask(tr("Video"), tr("Address of the video (YouTube, Vimeo or a .mp4/.webm file, https)"), "https://")
        if ok and value.strip():
            self.insert_video(value)
        self.text.setFocus()

    # ---- commits -------------------------------------------------------------------------------------------
    def _commit_text(self) -> None:
        if self._loading:
            return
        text = self.source()
        used = self._used_images(text)
        pruned = len(used) != len(self._images)             # a picture deleted by hand: its data goes too
        if text != self._normal or pruned:
            if pruned:
                self._images = used
                self._rebuild_rows()
            self._normal = text
            self.changed.emit(text, None, self._images_for_store() if (pruned or self._pending) else None)

    def _icon_picked(self, _i) -> None:
        if self._loading:
            return
        self._icon = self.icon_box.currentData()
        self.changed.emit(None, self._icon, None)


# ---- the window ------------------------------------------------------------------------------------------------
_GEOMETRY_KEY = "visita_virtual/label_window"
_DEFAULT_SIZE = QSize(440, 400)


def _read_geometry():
    try:
        x, y, w, h = (int(v) for v in str(QSettings().value(_GEOMETRY_KEY, "") or "").split(","))
        return QRect(x, y, w, h)
    except (TypeError, ValueError):
        return None


class LabelWindow(QDialog):
    """The window where a label is edited, a modal one like the extension's others (it is made like them: same frame, same buttons):
    the same window when the label is made (it opens by the click) and when it is edited from the list. It resizes and remembers its
    size and place. «OK» stores what was written as ONE undo step (text, icon and pictures together); «Cancel», Esc or its close
    button throw it away."""

    def __init__(self, on_change, on_close=None, parent=None) -> None:
        super().__init__(parent)
        from . import wheel_guard
        from .dialogs import _buttons
        from .ui import flat_style
        self.setWindowTitle(tr("Edit label"))
        self.setStyleSheet(flat_style())
        self.setSizeGripEnabled(True)
        self.on_change, self.on_close = on_change, on_close
        self.label_id = None
        self._pending_values = {}
        self._geometry = _read_geometry()
        lay = QVBoxLayout(self)
        self.form = LabelForm(rows=6)
        self.form.changed.connect(self._changed)
        lay.addWidget(self.form, 1)
        box = _buttons(self)
        self.ok_button = box.button(QDialogButtonBox.Ok)
        self.ok_button.setToolTip(tr("Store what you wrote (Ctrl+Enter)."))
        lay.addWidget(box)
        self.setMinimumSize(340, 300)
        self.resize(self._geometry.size() if self._geometry else _DEFAULT_SIZE)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.accept, context=Qt.WindowShortcut)
        wheel_guard.watch(self)

    def open_for(self, label_id: str, text: str, icon: str, global_pos: QPoint | None = None, images=()) -> None:
        if self.isVisible():
            self.accept()                             # what was written for the previous label is kept
        self.label_id = label_id
        self._pending_values = {}
        self.form.set_values(text, icon, images)
        self._place(global_pos)
        self.open()                                   # modal, but the program goes on (no nested event loop)
        QTimer.singleShot(0, self.form.text.setFocus)

    def _place(self, global_pos: QPoint | None) -> None:
        """Where it was left; the first time, by the click (with no click, where a dialog opens)."""
        if self._geometry is not None:
            for s in QGuiApplication.screens():
                if s.availableGeometry().intersects(self._geometry.adjusted(40, 40, -40, -40)):
                    self.setGeometry(self._geometry)
                    return
        if global_pos is None:
            return
        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        self.move(min(max(area.left(), global_pos.x() + 16), area.right() - self.width()),
                  min(max(area.top(), global_pos.y() + 16), area.bottom() - self.height()))

    def _changed(self, text, icon, images) -> None:
        for key, value in (("text", text), ("icon", icon), ("images", images)):
            if value is not None:
                self._pending_values[key] = value

    def _remember(self) -> None:
        if self.isVisible():
            self._geometry = self.geometry()

    def moveEvent(self, event):  # noqa: N802 (Qt)
        super().moveEvent(event)
        self._remember()

    def resizeEvent(self, event):  # noqa: N802 (Qt)
        super().resizeEvent(event)
        self._remember()

    def hideEvent(self, event):  # noqa: N802 (Qt)
        super().hideEvent(event)
        if self._geometry is not None:                # kept for the next session, too
            g = self._geometry
            QSettings().setValue(_GEOMETRY_KEY, f"{g.x()},{g.y()},{g.width()},{g.height()}")

    def accept(self) -> None:
        lid = self.label_id
        self.form._commit_text()
        values, self._pending_values = self._pending_values, {}
        self.label_id = None
        super().accept()
        if lid is not None and values:
            self.on_change(lid, values.get("text"), values.get("icon"), values.get("images"))
        self._closed()

    def reject(self) -> None:
        self._pending_values = {}
        self.label_id = None
        super().reject()
        self._closed()

    def _closed(self) -> None:
        if self.on_close is not None:
            self.on_close()

    def finish(self) -> None:
        """Close it keeping what was written (when it is open)."""
        if self.isVisible():
            self.accept()


#: The old name of the window (it used to be a smaller, different one).
LabelPopover = LabelWindow
