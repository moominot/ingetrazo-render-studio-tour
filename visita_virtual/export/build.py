# SPDX-License-Identifier: GPL-3.0-or-later
"""Builds the visit: ONE html (images in base64) or html + panos/*.js. Standard library only.

Pillow is optional: it is only used to convert/recompress images (``image_format`` different from
the source, or ``recompress=True``). Without Pillow the images are embedded as they are.
"""
from __future__ import annotations

import base64
import copy
import io
import json
import re
import warnings
from pathlib import Path

from .manifest import ManifestError, validate_manifest

TEMPLATES = Path(__file__).with_name("templates")
THEMES = ("clar", "fosc", "custom")
_PH = re.compile(r"\{\{([A-Z_]+)\}\}")
_FORMATS = {"jpeg": ("JPEG", "image/jpeg"), "jpg": ("JPEG", "image/jpeg"), "webp": ("WEBP", "image/webp")}


def _sniff(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def _encode(path: Path, image_format: str, quality: int, recompress: bool) -> tuple[str, bytes]:
    """Return (mime, bytes) of an image, converting only when needed and possible."""
    data = Path(path).read_bytes()
    mime = _sniff(data)
    if mime == "application/octet-stream":
        raise ManifestError([{"code": "image_format", "point": None, "field": None,
                              "message": f"Image {path} is not JPEG, PNG or WebP."}])
    pil_name, want = _FORMATS[image_format]
    if mime == want and not recompress:
        return mime, data
    try:
        from PIL import Image
    except ImportError:
        if image_format == "webp" and mime != want:
            warnings.warn(f"Pillow is not installed: {Path(path).name} stays {mime} (wanted {want}).", stacklevel=3)
        return mime, data
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGB")
        out = io.BytesIO()
        im.save(out, pil_name, quality=int(quality), **({"optimize": True} if pil_name == "JPEG" else {}))
    return want, out.getvalue()


def _uri(mime: str, data: bytes) -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _js_json(obj) -> str:
    """JSON that is safe inside <script> (no '</script>' or '<!--')."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "\\u003c!--")


def _safe_name(pid: str, n: int) -> str:
    return f"{n:03d}-" + (re.sub(r"[^A-Za-z0-9_-]+", "_", pid).strip("_")[:40] or "pano")


def _fill(template: str, values: dict) -> str:
    """One pass: text that gets inserted is never searched for placeholders again."""
    return _PH.sub(lambda m: values[m.group(1)] if m.group(1) in values else m.group(0), template)


def _css(theme: str, css_extra) -> str:
    if theme not in THEMES:
        raise ValueError(f"theme must be one of {THEMES}, not {theme!r}")
    if theme == "custom" and css_extra is None:
        raise ValueError("theme 'custom' needs css_extra (path of the .css file).")
    base = (TEMPLATES / f"tema-{'fosc' if theme == 'fosc' else 'clar'}.css").read_text(encoding="utf-8")
    base += (TEMPLATES / "base.css").read_text(encoding="utf-8")
    if css_extra is not None:
        extra = Path(css_extra)
        if not extra.is_file():
            raise FileNotFoundError(f"css_extra not found: {extra}")
        base += "\n" + extra.read_text(encoding="utf-8")
    return base.replace("</style", "<\\/style")


def build_html(manifest: dict, assets: dict, out_path, theme: str = "clar", css_extra=None,
               image_format: str = "jpeg", quality: int = 85, mode: str = "single",
               recompress: bool = False) -> Path:
    """Write the visit and return ``out_path``.

    manifest: see docs/FORMAT.md. assets: ``{point_id: image path, "__map": map image path}``.
    mode "single": one html with everything in base64. mode "folder": html + ``panos/NNN-id.js``
    next to it (each image loaded on demand; works from file://).
    Raises ManifestError (all problems at once) if manifest or images are not valid.
    """
    if mode not in ("single", "folder"):
        raise ValueError("mode must be 'single' or 'folder'")
    if image_format not in _FORMATS:
        raise ValueError("image_format must be 'jpeg' or 'webp'")
    issues = validate_manifest(manifest, assets)
    if issues:
        raise ManifestError(issues)
    css = _css(theme, css_extra)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tour = copy.deepcopy(manifest)
    if tour.get("map") is True:
        tour["map"] = {"image": True}
    if not (isinstance(tour.get("map"), dict) and tour["map"].get("image", True)):
        tour.pop("map", None)
    tour.setdefault("lang", "en")
    if "images" in tour:                                   # only the pictures a tag names are sent (each one once)
        from .manifest import _IMG_USE
        used = {next(g for g in m.groups() if g is not None) for p in tour["points"] for t in p.get("tags") or []
                if isinstance(t.get("html"), str) for m in _IMG_USE.finditer(t["html"])}
        tour["images"] = {k: v for k, v in tour["images"].items() if k in used}
        if not tour["images"]:
            del tour["images"]
    for p in tour["points"]:
        p.setdefault("name", p["id"])
        p.pop("image", None)
    views = dict.fromkeys(v["id"] for p in tour["points"] for v in p.get("views") or [])        # (an option's picture, once)
    wanted = ([p["id"] for p in tour["points"]] + list(views) + (["__map"] if tour.get("map") else [])
              + (["__map:" + m["id"] for m in tour["maps"]] if tour.get("maps") is not None
                 else ["__map:" + f["id"] for f in tour.get("floors") or []]))

    panos_js = ""
    if mode == "single":
        data = {k: _uri(*_encode(assets[k], image_format, quality, recompress)) for k in wanted}
        panos_js = "window.PANOS=" + _js_json(data) + ";"
    else:
        folder = out_path.parent / "panos"
        folder.mkdir(exist_ok=True)
        src = {}
        for n, k in enumerate(wanted):
            name = _safe_name(k, n) + ".js"
            uri = _uri(*_encode(assets[k], image_format, quality, recompress))
            (folder / name).write_text(f"window.__pano({_js_json(k)},{_js_json(uri)});", encoding="utf-8")
            src[k] = "panos/" + name
        tour["_src"] = src

    html = _fill((TEMPLATES / "visor.html").read_text(encoding="utf-8"), {
        "LANG": tour["lang"],
        "TITLE": _esc(tour["title"]),
        "CSS": css,
        "TOUR": _js_json(tour),
        "PANOS": panos_js,
        "JS": (TEMPLATES / "visor.js").read_text(encoding="utf-8").replace("</script", "<\\/script"),
    })
    out_path.write_text(html, encoding="utf-8")
    return out_path


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
