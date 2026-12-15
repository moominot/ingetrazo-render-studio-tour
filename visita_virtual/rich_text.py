# SPDX-License-Identifier: GPL-3.0-or-later
"""The text of a label: plain, or a little HTML. No Qt here.

What the person writes (``source``) is kept as is in the document. For the page two things are derived from it:

* :func:`clean_html`: the source as HTML that is safe to put in a page, with a STRICT white list. Only ``b strong i em u br p ul ol
  li h3 h4`` and ``a`` (``href`` only ``http:``, ``https:`` or ``mailto:``) pass, and without a single attribute but that ``href``.
  Everything else is escaped (shown as the text it is): scripts, styles, frames, events, ``javascript:`` links, comments. A source
  with none of the allowed tags is plain text: it is escaped and its line breaks become ``<br>``.
* :func:`to_plain`: the same text without markup, with line breaks (the ``text`` field of the manifest, and what a list shows).
"""
from __future__ import annotations

import html
import re

#: The tags that pass, as the cleaned HTML spells them.
ALLOWED = ("b", "strong", "i", "em", "u", "br", "p", "ul", "ol", "li", "h3", "h4", "a", "img")
_VOID = {"br"}
_BREAKS = {"<br>"} | {f"<{t}>" for t in ("p", "ul", "ol", "li", "h3", "h4")} | {f"</{t}>" for t in ("p", "ul", "ol", "li", "h3", "h4")}
_BLOCK = {"p", "ul", "ol", "li", "h3", "h4"}
SCHEMES = ("http", "https", "mailto")
#: A label longer than this is cut (a label is a few lines; nothing is gained by a page worth of HTML).
MAX_SOURCE = 4000
MAX_DEPTH = 12
#: An embedded image (decoded) may weigh this much; a bigger one is dropped. The editor scales to stay well under it.
MAX_IMAGE_BYTES = 300_000
MAX_ALT = 300
_DATA_SRC = re.compile(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/]+={0,2})")
_MAGIC = {"jpeg": (b"\xff\xd8\xff",), "png": (b"\x89PNG\r\n\x1a\n",), "webp": (b"RIFF",)}
_MARKER = re.compile(r"\[img (\d+)\]")

_ANY_ALLOWED = re.compile(r"<\s*/?\s*(?:" + "|".join(ALLOWED) + r")(?![a-z0-9])[^>]*>", re.I)
_CONTROL = re.compile(r"[\x00-\x20\x7f-\x9f​-‏  ﻿]+")


def looks_like_html(source: str) -> bool:
    """True when the source holds at least one allowed tag (otherwise it is plain text, whatever else it holds)."""
    return bool(_ANY_ALLOWED.search(source or ""))


def _norm(source) -> str:
    text = str(source or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    return text[:MAX_SOURCE]


def safe_href(value) -> str | None:
    """The link when it is an ``http``, ``https`` or ``mailto`` address (tricks such as ``java\\tscript:`` or an entity-hidden colon
    included), else None."""
    raw = _CONTROL.sub("", html.unescape(str(value or "")))
    m = re.match(r"([A-Za-z][A-Za-z0-9+.-]*):", raw)
    if not m or m.group(1).lower() not in SCHEMES or len(raw) <= len(m.group(0)):
        return None
    return raw


def safe_image_src(value) -> str | None:
    """The ``src`` of an image when it is a ``data:image/jpeg|png|webp;base64,…`` URI that really holds that kind of image and is
    not bigger than :data:`MAX_IMAGE_BYTES`; else None (a web address, a path, an SVG, a script: all dropped)."""
    import base64
    import binascii
    raw = str(value or "").strip()
    if len(raw) > MAX_IMAGE_BYTES * 4 // 3 + 64:
        return None
    m = _DATA_SRC.fullmatch(raw)
    if not m or len(m.group(2).rstrip("=")) % 4 == 1:
        return None
    try:
        data = base64.b64decode(m.group(2), validate=True)
    except (binascii.Error, ValueError):
        return None
    kind = m.group(1)
    if len(data) > MAX_IMAGE_BYTES or not data.startswith(_MAGIC[kind][0]) or (kind == "webp" and data[8:12] != b"WEBP"):
        return None
    return raw


#: The name a picture has in the page's ``images`` dictionary (``data-img``): letters, digits, «_» and «-».
_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def _img_tag(attrs: dict) -> str:
    ref = html.unescape(attrs.get("data-img", "")).strip()
    if ref:
        # a picture kept once in the manifest's ``images`` (the page resolves it); a bad name drops the picture
        if _REF.fullmatch(ref) is None:
            return ""
        head = f'<img data-img="{ref}"'
    else:
        src = safe_image_src(html.unescape(attrs.get("src", "")))
        if src is None:
            return ""
        head = f'<img src="{src}"'
    alt = html.unescape(attrs.get("alt", ""))[:MAX_ALT]
    size = ""
    w, h = attrs.get("width", ""), attrs.get("height", "")
    if w.isdigit() and h.isdigit() and 0 < int(w) <= 4096 and 0 < int(h) <= 4096:
        size = f' width="{int(w)}" height="{int(h)}"'
    return f'{head} alt="{html.escape(alt, quote=True)}"{size}>'


def expand_images(source: str, images, by_ref: bool = False) -> str:
    """The text with each ``[img N]`` marker replaced by the ``<img>`` of the image number N in ``images``
    (``[{"id", "src", "alt", "w", "h"}]``); a marker with no such image stays as it is.
    ``by_ref``: the ``<img>`` names the picture (``data-img="ref"``, from the image's ``ref``) instead of carrying its data: for the
    page, where each picture is written once in the manifest's ``images``."""
    by_id = {int(i["id"]): i for i in (images or ()) if isinstance(i, dict) and str(i.get("id", "")).isdigit() and i.get("src")}
    if not by_id:
        return source

    def one(m):
        i = by_id.get(int(m.group(1)))
        if i is None:
            return m.group(0)
        size = f' width="{int(i["w"])}" height="{int(i["h"])}"' if i.get("w") and i.get("h") else ""
        if by_ref and _REF.fullmatch(str(i.get("ref") or "")):
            return f'<img data-img="{i["ref"]}" alt="{html.escape(str(i.get("alt") or "")[:MAX_ALT], quote=True)}"{size}>'
        return f'<img src="{i["src"]}" alt="{html.escape(str(i.get("alt") or "")[:MAX_ALT], quote=True)}"{size}>'
    return _MARKER.sub(one, source)


_TOKEN = re.compile(r"""
    (?P<comment><!--.*?(?:-->|\Z))
  | <\s*(?P<close>/)?\s*(?P<name>[A-Za-z][A-Za-z0-9]*)(?P<attrs>(?:[^>"']|"[^"]*"|'[^']*')*)>
  | (?P<decl><[!?][^>]*>)
""", re.X | re.S)
#: Line breaks written just before a block (a list on its own line) are only layout.
_BR_BEFORE_BLOCK = re.compile(r"(?:<br>)+(?=<(?:ul|ol|p|h3|h4|li)>|</(?:ul|ol|li|p|h3|h4)>)")
_ATTR = re.compile(r"""([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")


def _tokens(text: str):
    """``("text", s)``, ``("start", name, attrs, raw, self_closing)``, ``("end", name, raw)`` or ``("other", raw)`` (a comment or a
    declaration). Hand-made on purpose: the program's bundled Python has no ``html.parser``. Anything that is not a complete tag
    (a lone «<», a tag cut short) is text."""
    pos = 0
    for m in _TOKEN.finditer(text):
        if m.start() > pos:
            yield ("text", text[pos:m.start()])
        pos = m.end()
        if m.group("comment") is not None or m.group("decl") is not None:
            yield ("other", m.group(0))
        elif m.group("close"):
            yield ("end", m.group("name").lower(), m.group(0))
        else:
            attrs = {}
            for am in _ATTR.finditer(m.group("attrs") or ""):
                val = am.group(2) if am.group(2) is not None else am.group(3) if am.group(3) is not None else am.group(4) or ""
                attrs.setdefault(am.group(1).lower(), val)
            yield ("start", m.group("name").lower(), attrs, m.group(0), m.group(0).endswith("/>"))
    if pos < len(text):
        yield ("text", text[pos:])


def _escape(text: str) -> str:
    return html.escape(text, quote=False)


def _clean_tokens(text: str) -> str:
    out: list = []
    stack: list = []                       # the allowed tags open now (None: one that was dropped but has a closer to swallow)

    def data(raw):
        raw = html.unescape(raw)
        if out and out[-1] in _BREAKS:      # a line break written after a block or a «<br>» is only layout
            raw = raw.lstrip("\n ") if raw.strip() == "" else raw.lstrip("\n")
        elif not out and not raw.strip():
            return
        if raw:
            out.append(_escape(raw).replace("\n", "<br>"))

    for tok in _tokens(text):
        kind = tok[0]
        if kind == "text":
            data(tok[1])
        elif kind == "other":
            out.append(_escape(tok[1]))
        elif kind == "start":
            _k, tag, attrs, raw, selfclosing = tok
            if tag not in ALLOWED:
                out.append(_escape(raw))
            elif tag == "img":
                out.append(_img_tag(attrs))          # no end tag; an image with an unsafe source is simply dropped
            elif tag in _VOID:
                out.append("<br>")
            elif selfclosing:
                pass                         # «<b/>»: nothing to wrap
            elif tag == "a":
                href = safe_href(attrs.get("href"))
                if href is None or "a" in stack:       # a link that is not safe is just its text; no links in links
                    stack.append(None)
                else:
                    out.append(f'<a href="{html.escape(href, quote=True)}">')
                    stack.append("a")
            elif len(stack) >= MAX_DEPTH:
                stack.append(None)
            else:
                out.append(f"<{tag}>")
                stack.append(tag)
        else:
            _k, tag, raw = tok
            if tag not in ALLOWED:
                out.append(_escape(raw))
            elif tag in _VOID:
                out.append("<br>")           # «</br>» is a line break to a browser
            elif tag in stack or (tag == "a" and None in stack):
                while stack:                 # close what is open down to this tag (a stray closer with no opener is dropped)
                    top = stack.pop()
                    if top is not None:
                        out.append(f"</{top}>")
                    if top == tag:
                        break
    while stack:
        top = stack.pop()
        if top is not None:
            out.append(f"</{top}>")
    return _BR_BEFORE_BLOCK.sub("", "".join(out))


def clean_html(source, images=None) -> str:
    """The label's text as safe HTML (see the module's docstring). Empty text gives ''. ``images``: see :func:`expand_images`."""
    return _clean_text(expand_images(_norm(source), images))


def _clean_text(text: str) -> str:
    """:func:`clean_html` of a text that is already cut and has its pictures in."""
    if not text.strip():
        return ""
    if not looks_like_html(text):
        return html.escape(text.strip("\n"), quote=False).replace("\n", "<br>")
    return _clean_tokens(text).strip()


def _plain_from_clean(cleaned: str) -> str:
    out: list = []

    def newline(n=1):
        text = "".join(out)
        have = len(text) - len(text.rstrip("\n"))
        if text and have < n:
            out.append("\n" * (n - have))

    for tok in _tokens(cleaned):
        if tok[0] == "text":
            out.append(html.unescape(tok[1]))
        elif tok[0] == "start":
            tag = tok[1]
            if tag == "br":
                out.append("\n")
            elif tag == "img":
                alt = html.unescape(re.search(r'alt="([^"]*)"', tok[3]).group(1)) if re.search(r'alt="([^"]*)"', tok[3]) else ""
                out.append(f"[{alt}]" if alt else "")
            elif tag in _BLOCK:
                newline(2 if tag in ("p", "h3", "h4") else 1)
                if tag == "li":
                    out.append("• ")
        elif tok[0] == "end":
            tag = tok[1]
            if tag in ("p", "h3", "h4"):
                newline(2)
            elif tag in ("li", "ul", "ol"):
                newline(1)
    return "".join(out)


def to_plain(source, images=None) -> str:
    """The label's text without markup: line breaks kept, list items as «• …», tags and entities gone; an image is its description
    between brackets."""
    text = expand_images(_norm(source), images)
    if not text.strip():
        return ""
    if looks_like_html(text):
        text = _plain_from_clean(_clean_text(text))
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def first_line(source, limit: int = 60) -> str:
    """One short line of plain text, for a list row or a warning."""
    line = to_plain(source).split("\n", 1)[0].strip()
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def needs_html(source, images=None, by_ref: bool = False) -> bool:
    """Whether the page needs the ``html`` field for this text (markup or more than one line); else ``text`` alone does."""
    text = expand_images(_norm(source), images, by_ref).strip()
    return looks_like_html(text) or "\n" in text


def export_fields(source, images=None, by_ref: bool = False) -> dict:
    """``{"text": plain}`` plus ``"html": cleaned`` when the text has markup, an image or several lines. The pictures are named
    (``<img data-img="ref">``) with ``by_ref``: the page gets each one once, see :func:`image_refs`. Without it they carry their data
    (what the editor's preview shows)."""
    out = {"text": to_plain(source, images)}
    if needs_html(source, images, by_ref):
        cleaned = _clean_text(expand_images(_norm(source), images, by_ref))
        if cleaned:
            out["html"] = cleaned
    return out


_DATA_IMG = re.compile(r'<img data-img="([A-Za-z0-9][A-Za-z0-9_-]{0,63})"')


def image_refs(html_text) -> list:
    """The picture names (``data-img``) a cleaned ``html`` uses, in order, without repeats."""
    return list(dict.fromkeys(_DATA_IMG.findall(str(html_text or ""))))
