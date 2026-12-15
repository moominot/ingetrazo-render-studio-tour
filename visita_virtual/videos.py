# SPDX-License-Identifier: GPL-3.0-or-later
"""Videos linked from a label: which addresses are accepted. Standard library only (the manifest check and the text cleaner use it).

Only the LINK is kept: nothing is downloaded. Three kinds, all over ``https`` and nothing else:

* ``youtube``: ``youtube.com/watch?v=ID``, ``youtu.be/ID``, ``/embed/ID``, ``/shorts/ID`` (``www.``, ``m.`` and ``youtube-nocookie.com`` too);
* ``vimeo``: ``vimeo.com/ID`` and ``player.vimeo.com/video/ID``;
* ``file``: a direct address ending in ``.mp4``, ``.webm`` or ``.ogv`` (a ``<video>`` element; any host: a media file runs no code).

:func:`parse` gives the canonical page address (what the page links to as a fallback) and, for the two services, the id the page
builds the embed address from: the embed address is NEVER taken from the label, so the page only ever frames those two hosts.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

KINDS = ("youtube", "vimeo", "file")
#: What the page may frame, and where from (the page builds these itself from the id).
EMBED = {"youtube": "https://www.youtube-nocookie.com/embed/{id}", "vimeo": "https://player.vimeo.com/video/{id}"}
FILE_EXT = (".mp4", ".webm", ".ogv")
MAX_URL = 600
MAX_PER_LABEL = 4

_YT_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}
_YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
_VIMEO_HOSTS = {"vimeo.com", "www.vimeo.com", "player.vimeo.com"}
_VIMEO_ID = re.compile(r"[0-9]{1,12}")
_BAD_CHARS = re.compile(r"[\x00-\x20\x7f-\x9f\"'<>\\`]")


def parse(url) -> dict | None:
    """``{"kind", "id", "url"}`` for an accepted address (``id`` is '' for a file; ``url`` is the canonical address), else None."""
    raw = str(url or "").strip()
    if not raw or len(raw) > MAX_URL or _BAD_CHARS.search(raw):
        return None
    try:
        u = urlsplit(raw)
        host = (u.hostname or "").lower()
        port = u.port
    except ValueError:
        return None
    if u.scheme.lower() != "https" or not host or u.username or u.password or port not in (None, 443):
        return None
    parts = [p for p in u.path.split("/") if p]
    if host in _YT_HOSTS:
        vid = None
        if parts[:1] == ["watch"]:
            vid = (parse_qs(u.query).get("v") or [""])[0]
        elif len(parts) == 2 and parts[0] in ("embed", "shorts", "live", "v"):
            vid = parts[1]
        if vid and _YT_ID.fullmatch(vid):
            return {"kind": "youtube", "id": vid, "url": f"https://www.youtube.com/watch?v={vid}"}
        return None
    if host == "youtu.be":
        if len(parts) == 1 and _YT_ID.fullmatch(parts[0]):
            return {"kind": "youtube", "id": parts[0], "url": f"https://www.youtube.com/watch?v={parts[0]}"}
        return None
    if host in _VIMEO_HOSTS:
        vid = parts[1] if host == "player.vimeo.com" and len(parts) == 2 and parts[0] == "video" else (
            parts[0] if host != "player.vimeo.com" and len(parts) == 1 else "")
        if vid and _VIMEO_ID.fullmatch(vid):
            return {"kind": "vimeo", "id": vid, "url": f"https://vimeo.com/{vid}"}
        return None
    if u.path.lower().endswith(FILE_EXT) and "." in host:
        return {"kind": "file", "id": "", "url": raw}
    return None


def label_of(info: dict) -> str:
    """A short name for the video as the editor shows it (the service, or the file's name)."""
    if info["kind"] == "youtube":
        return "YouTube"
    if info["kind"] == "vimeo":
        return "Vimeo"
    name = urlsplit(info["url"]).path.rsplit("/", 1)[-1]
    return name[:40] or "video"
