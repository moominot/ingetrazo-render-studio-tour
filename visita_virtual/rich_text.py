# SPDX-License-Identifier: GPL-3.0-or-later
"""The text of a label: plain, or a little HTML. No Qt here.

What the person writes (``source``) is kept as is in the document. For the page two things are derived from it:

* :func:`clean_html`: the source as HTML that is safe to put in a page, with a STRICT white list. Only ``b strong i em u br p ul ol
  li h3 h4`` and ``a`` (``href`` only ``http:``, ``https:`` or ``mailto:``) pass, and without a single attribute but that ``href``.
  A link may carry ``data-video`` (see :mod:`videos`) when it is a video address that passes. Everything else is escaped (shown as the text it is): scripts, styles, frames, events, ``javascript:`` links, comments. A source
  with none of the allowed tags is plain text: it is escaped and its line breaks become ``<br>``.
* :func:`to_plain`: the same text without markup, with line breaks (the ``text`` field of the manifest, and what a list shows).
"""
from __future__ import annotations

import html
import re

from . import videos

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


_VIDEO_MARKER = re.compile(r"\[video[ \t]+([^\]\s]+)\]")


def expand_videos(source: str) -> str:
    """The text with each ``[video ADDRESS]`` marker replaced by a link that carries ``data-video`` (the page frames it, or shows the
    link when it cannot). An address that is not accepted (see :mod:`videos`), and any marker after the
    :data:`videos.MAX_PER_LABEL`-th, stays as the text it is."""
    count = [0]

    def one(m):
        info = videos.parse(html.unescape(m.group(1)))
        if info is None or count[0] >= videos.MAX_PER_LABEL:
            return m.group(0)
        count[0] += 1
        return f'<a href="{html.escape(info["url"], quote=True)}" data-video="{info["kind"]}">▶ {videos.label_of(info)}</a>'
    return _VIDEO_MARKER.sub(one, source)


_VIEW_MARKER = re.compile(r"\[view ([A-Za-z0-9][A-Za-z0-9_-]{0,63})\](\n?)")


def view_refs(source) -> list:
    """The ids of the points a label's text links to (``[view ID]``), in order, without repeats."""
    return list(dict.fromkeys(m.group(1) for m in _VIEW_MARKER.finditer(str(source or ""))))


def expand_views(source: str, views) -> str:
    """The text with each ``[view ID]`` marker replaced by a link that carries ``data-view`` (the page makes it a button that takes to
    that point), named as the point is named now. ``views``: ``{point id: name}``; a point that is not there is left out, with its
    line. Without ``views`` (None) the markers stay as they are."""
    if views is None:
        return source
    return _VIEW_MARKER.sub(lambda m: f'<a data-view="{m.group(1)}">{html.escape(str(views[m.group(1)]), quote=False)}</a>{m.group(2)}'
                            if m.group(1) in views else "", source)


def _expand(source: str, images=None, by_ref: bool = False, views=None) -> str:
    return expand_views(expand_videos(expand_images(source, images, by_ref)), views)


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


def _clean_tokens(text: str, views=None) -> str:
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
                if attrs.get("data-view") in (views or ()) and "a" not in stack:
                    out.append(f'<a data-view="{attrs["data-view"]}">')
                    stack.append("a")
                elif href is None or "a" in stack:       # a link that is not safe is just its text; no links in links
                    stack.append(None)
                else:
                    info = videos.parse(href) if attrs.get("data-video") else None
                    if info is not None and info["kind"] == attrs.get("data-video"):
                        out.append(f'<a href="{html.escape(info["url"], quote=True)}" data-video="{info["kind"]}">')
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
    return _clean_text(_expand(_norm(source), images))


def _clean_text(text: str, views=None) -> str:
    """:func:`clean_html` of a text that is already cut and has its pictures in."""
    if not text.strip():
        return ""
    if not looks_like_html(text):
        return html.escape(text.strip("\n"), quote=False).replace("\n", "<br>")
    return _clean_tokens(text, views).strip()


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


def to_plain(source, images=None, views=None) -> str:
    """The label's text without markup: line breaks kept, list items as «• …», tags and entities gone; an image is its description
    between brackets."""
    text = _expand(_norm(source), images, views=views)
    if not text.strip():
        return ""
    if looks_like_html(text):
        text = _plain_from_clean(_clean_text(text, views))
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def first_line(source, limit: int = 60, views=None) -> str:
    """One short line of plain text, for a list row or a warning."""
    line = to_plain(source, views=views or {}).split("\n", 1)[0].strip()
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def needs_html(source, images=None, by_ref: bool = False, views=None) -> bool:
    """Whether the page needs the ``html`` field for this text (markup or more than one line); else ``text`` alone does."""
    text = _expand(_norm(source), images, by_ref, views).strip()
    return looks_like_html(text) or "\n" in text


def export_fields(source, images=None, by_ref: bool = False, views=None) -> dict:
    """``{"text": plain}`` plus ``"html": cleaned`` when the text has markup, an image or several lines. The pictures are named
    (``<img data-img="ref">``) with ``by_ref``: the page gets each one once, see :func:`image_refs`. Without it they carry their data
    (what the editor's preview shows)."""
    out = {"text": to_plain(source, images, views)}
    if needs_html(source, images, by_ref, views):
        cleaned = _clean_text(_expand(_norm(source), images, by_ref, views), views)
        if cleaned:
            out["html"] = cleaned
    return out


_DATA_IMG = re.compile(r'<img data-img="([A-Za-z0-9][A-Za-z0-9_-]{0,63})"')


def image_refs(html_text) -> list:
    """The picture names (``data-img``) a cleaned ``html`` uses, in order, without repeats."""
    return list(dict.fromkeys(_DATA_IMG.findall(str(html_text or ""))))


# ---- HTML pasted from elsewhere (a web page, a word processor) -------------------------------------------
_DROP_CONTENT = {"head", "style", "script", "title", "iframe", "object", "embed", "svg", "template", "noscript", "textarea", "select",
                 "math", "canvas", "audio", "video", "applet"}
_LINE_BLOCKS = {"div", "section", "article", "header", "footer", "blockquote", "pre", "tr", "table", "figure", "figcaption", "dd", "dt", "aside",
                "main", "nav", "form", "fieldset", "address"}
_HEAD_MAP = {"h1": "h3", "h2": "h3", "h3": "h3", "h4": "h4", "h5": "h4", "h6": "h4"}
_STYLE = re.compile(r"([a-z-]+)\s*:\s*([^;]+)", re.I)


def _span_marks(style: str) -> list:
    """The ``b``/``i``/``u`` a ``style`` attribute asks for (word processors say bold that way)."""
    marks = []
    for prop, value in _STYLE.findall(style or ""):
        prop, value = prop.lower(), value.strip().lower()
        if prop == "font-weight" and (value in ("bold", "bolder") or (value.isdigit() and int(value) >= 600)):
            marks.append("b")
        elif prop == "font-style" and value in ("italic", "oblique"):
            marks.append("i")
        elif prop in ("text-decoration", "text-decoration-line") and "underline" in value:
            marks.append("u")
    return marks


def sanitize_pasted(source) -> str:
    """HTML that comes from elsewhere (the clipboard of a web page or a word processor), brought to what a label admits.

    Bold, italic, underline, headings (two levels), lists, paragraphs, line breaks and safe links are kept (``<strong>`` is ``<b>``;
    ``<h1>``–``<h3>`` are ``<h3>``, the rest ``<h4>``; a bold ``<span style>`` is ``<b>``; a block such as ``<div>`` is a line break);
    everything else loses its tag and keeps its text; styles, scripts, frames, comments and pictures are dropped with what they hold.
    The result goes through the strict cleaner, so it is always safe. Without any markup the text is returned as it is."""
    text = str(source or "").replace("\x00", "")
    if "<" not in text:
        return _norm(text)
    out: list = []
    marks: list = []                    # per open tag we looked at: the closers to write when it ends (a list), in order
    skip = [None, 0]                    # the tag whose content is being dropped, and how deep inside it we are
    pre = 0

    def brk():
        if out and out[-1] not in ("<br>", "<p>", "</p>", "<ul>", "<ol>", "</ul>", "</ol>", "<li>", "</li>", "<h3>", "<h4>"):
            out.append("<br>")

    for tok in _tokens(text):
        kind = tok[0]
        if kind == "other":
            continue
        if skip[0] is not None:
            if kind == "start" and tok[1] == skip[0] and not tok[4]:
                skip[1] += 1
            elif kind == "end" and tok[1] == skip[0]:
                skip[1] -= 1
                if skip[1] == 0:
                    skip[0] = None
            continue
        if kind == "text":
            raw = html.unescape(tok[1])
            if not pre:
                raw = re.sub(r"\s+", " ", raw)
                if not out or out[-1] in ("<br>", "<p>", "</p>", "<ul>", "<ol>", "</ul>", "</ol>", "<li>", "</li>", "<h3>", "<h4>"):
                    raw = raw.lstrip()
            if raw:
                out.append(html.escape(raw, quote=False).replace("\n", "<br>"))
            continue
        if kind == "start":
            _k, tag, attrs, _raw, selfclosing = tok
            if tag in _DROP_CONTENT:
                if not selfclosing:
                    skip[:] = [tag, 1]
                continue
            closers: list = []
            if tag in ("b", "strong"):
                if "font-weight" not in (attrs.get("style") or "").lower() or "b" in _span_marks(attrs.get("style")):
                    out.append("<b>")
                    closers = ["</b>"]
            elif tag in ("i", "em"):
                out.append("<i>")
                closers = ["</i>"]
            elif tag == "u":
                out.append("<u>")
                closers = ["</u>"]
            elif tag in ("span", "font", "mark", "small", "big", "label", "code", "tt", "var", "kbd", "samp"):
                for m in _span_marks(attrs.get("style")):
                    out.append(f"<{m}>")
                    closers.insert(0, f"</{m}>")
            elif tag in _HEAD_MAP:
                brk()
                out.append(f"<{_HEAD_MAP[tag]}>")
                closers = [f"</{_HEAD_MAP[tag]}>"]
            elif tag in ("ul", "ol", "li", "p"):
                if tag == "p":
                    brk()
                out.append(f"<{tag}>")
                closers = [f"</{tag}>"]
            elif tag == "br":
                out.append("<br>")
            elif tag == "a":
                href = safe_href(attrs.get("href"))
                if href is not None:
                    out.append(f'<a href="{html.escape(href, quote=True)}">')
                    closers = ["</a>"]
            elif tag in _LINE_BLOCKS:
                brk()
                closers = ["<br>"]
                pre += 1 if tag == "pre" else 0
            if not selfclosing and tag not in ("br", "img", "hr", "input", "meta", "link"):
                marks.append((tag, closers))
        else:
            tag = tok[1]
            for k in range(len(marks) - 1, -1, -1):
                if marks[k][0] == tag:
                    for _t, closers in marks[k:][::-1]:
                        for c in closers:
                            if c == "<br>":
                                brk()
                            else:
                                out.append(c)
                    if tag == "pre":
                        pre = max(0, pre - 1)
                    del marks[k:]
                    break
    for _t, closers in reversed(marks):
        out.extend(c for c in closers if c != "<br>")
    while out and out[-1] == "<br>":                       # the break a closing block leaves at the very end is only layout
        out.pop()
    joined = "".join(out)
    if not looks_like_html(joined):                       # no markup survived: it is plain text (a stray «<» included)
        return _norm(html.unescape(joined.replace("<br>", "\n"))).strip()
    return _clean_text(_norm(joined))
