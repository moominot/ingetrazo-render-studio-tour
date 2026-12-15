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
ALLOWED = ("b", "strong", "i", "em", "u", "br", "p", "ul", "ol", "li", "h3", "h4", "a")
_VOID = {"br"}
_BREAKS = {"<br>"} | {f"<{t}>" for t in ("p", "ul", "ol", "li", "h3", "h4")} | {f"</{t}>" for t in ("p", "ul", "ol", "li", "h3", "h4")}
_BLOCK = {"p", "ul", "ol", "li", "h3", "h4"}
SCHEMES = ("http", "https", "mailto")
#: A label longer than this is cut (a label is a few lines; nothing is gained by a page worth of HTML).
MAX_SOURCE = 4000
MAX_DEPTH = 12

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


def clean_html(source) -> str:
    """The label's text as safe HTML (see the module's docstring). Empty text gives ''."""
    text = _norm(source)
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


def to_plain(source) -> str:
    """The label's text without markup: line breaks kept, list items as «• …», tags and entities gone."""
    text = _norm(source)
    if not text.strip():
        return ""
    if looks_like_html(text):
        text = _plain_from_clean(clean_html(text))
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def first_line(source, limit: int = 60) -> str:
    """One short line of plain text, for a list row or a warning."""
    line = to_plain(source).split("\n", 1)[0].strip()
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def needs_html(source) -> bool:
    """Whether the page needs the ``html`` field for this text (markup or more than one line); else ``text`` alone does."""
    text = _norm(source).strip()
    return looks_like_html(text) or "\n" in text


def export_fields(source) -> dict:
    """``{"text": plain}`` plus ``"html": cleaned`` when the text has markup or several lines."""
    out = {"text": to_plain(source)}
    if needs_html(source):
        cleaned = clean_html(source)
        if cleaned:
            out["html"] = cleaned
    return out
