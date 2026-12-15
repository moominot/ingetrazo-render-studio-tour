# SPDX-License-Identifier: GPL-3.0-or-later
"""Validation of the manifest (format in docs/FORMAT.md). Standard library only."""
from __future__ import annotations

import base64
import binascii
import math
import re
from html import unescape
from pathlib import Path

from .. import videos

LANGS = ("ca", "es", "en")
TAG_ICONS = ("info", "material", "door", "window", "light", "plant", "stairs", "star")
#: Pictures of the labels (``images``): the name, a data URI of a real JPEG/PNG/WebP, a size limit (decoded bytes).
IMAGE_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
IMAGE_URI = re.compile(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/]+={0,2})")
MAX_IMAGE_BYTES = 300_000
MAX_IMAGES = 200
_IMG_USE = re.compile(r"<img\b[^>]*?\bdata-img\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.I)
#: A link of a label's ``html`` that says it is a video (``data-video``): its address and its kind are checked (see ``videos``).
_VIDEO_USE = re.compile(r"<a\b[^>]*?\bdata-video\s*=[^>]*>", re.I)
_ATTR = re.compile(r"""\b(href|data-video)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)
_MAGIC = {"jpeg": b"\xff\xd8\xff", "png": b"\x89PNG\r\n\x1a\n", "webp": b"RIFF"}


class ManifestError(ValueError):
    """The manifest or its images are not valid. ``issues`` lists every problem found.

    Each issue is a dict ``{"code", "point", "field", "message"}``; ``code`` is stable
    (so the interface can translate it), ``message`` is in English.
    """

    def __init__(self, issues):
        self.issues = list(issues)
        super().__init__("Invalid visit manifest:\n" + "\n".join("  - " + i["message"] for i in self.issues))


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate_manifest(manifest, assets=None) -> list[dict]:
    """Return the list of issues (empty = valid). With ``assets`` it also checks the images."""
    issues: list[dict] = []

    def bad(code, message, point=None, field=None):
        issues.append({"code": code, "point": point, "field": field, "message": message})

    if not isinstance(manifest, dict):
        bad("manifest_not_object", "The manifest must be a JSON object.")
        return issues
    if not isinstance(manifest.get("title"), str) or not manifest["title"].strip():
        bad("title_missing", "'title' is required (non-empty text).", field="title")
    for k in ("subtitle", "info"):
        if k in manifest and manifest[k] is not None and not isinstance(manifest[k], str):
            bad("not_text", f"'{k}' must be text.", field=k)
    lang = manifest.get("lang", "en")
    if lang not in LANGS:
        bad("lang_unknown", f"'lang' is {lang!r}; supported: {', '.join(LANGS)}.", field="lang")

    images = manifest.get("images")
    image_ids = set()
    if images is not None:
        if not isinstance(images, dict) or len(images) > MAX_IMAGES:
            bad("images_invalid", f"'images' must be an object {{name: data URI}} with at most {MAX_IMAGES} pictures.", field="images")
        else:
            for ref, uri in images.items():
                f = f"images[{ref!r}]"
                if not isinstance(ref, str) or not IMAGE_REF.fullmatch(ref):
                    bad("image_name_invalid", f"{f}: the name must be 1-64 letters, digits, '_' or '-'.", field="images")
                    continue
                m = IMAGE_URI.fullmatch(uri) if isinstance(uri, str) else None
                data = None
                if m and len(m.group(2).rstrip("=")) % 4 != 1:
                    try:
                        data = base64.b64decode(m.group(2), validate=True)
                    except (binascii.Error, ValueError):
                        data = None
                if (data is None or not data.startswith(_MAGIC[m.group(1)])
                        or (m.group(1) == "webp" and data[8:12] != b"WEBP")):
                    bad("image_data_invalid", f"{f} must be a data:image/jpeg|png|webp;base64 URI of a real picture.", field="images")
                elif len(data) > MAX_IMAGE_BYTES:
                    bad("image_too_big", f"{f} is {len(data)} bytes; the limit is {MAX_IMAGE_BYTES}.", field="images")
                else:
                    image_ids.add(ref)

    points = manifest.get("points")
    if not isinstance(points, list) or not points:
        bad("points_missing", "'points' must be a non-empty list.", field="points")
        return issues

    ids, seen = [], set()
    for n, p in enumerate(points):
        where = f"points[{n}]"
        if not isinstance(p, dict):
            bad("point_not_object", f"{where} must be an object.", field=where)
            continue
        pid = p.get("id")
        if not isinstance(pid, str) or not pid.strip():
            bad("point_id_missing", f"{where} has no 'id' (non-empty text).", field=where)
            continue
        if pid in seen:
            bad("point_duplicate", f"Duplicate point id {pid!r}.", point=pid, field="id")
        seen.add(pid)
        ids.append(pid)

    map_cfg = manifest.get("map")
    has_map = bool(map_cfg.get("image", True)) if isinstance(map_cfg, dict) else bool(map_cfg)
    if "map" in manifest and not isinstance(map_cfg, (dict, bool, type(None))):
        bad("map_invalid", "'map' must be {\"image\": true} (or omitted).", field="map")

    floors = manifest.get("floors")
    floor_ids = []
    if floors is not None:
        if not isinstance(floors, list):
            bad("floors_invalid", "'floors' must be a list of {\"id\", \"name\"}.", field="floors")
        else:
            for n, f in enumerate(floors):
                if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not f["id"].strip():
                    bad("floors_invalid", f"floors[{n}] must be an object with a text 'id'.", field=f"floors[{n}]")
                elif f["id"] in floor_ids:
                    bad("floor_duplicate", f"Duplicate floor id {f['id']!r}.", field=f"floors[{n}]")
                else:
                    floor_ids.append(f["id"])
                    if not isinstance(f.get("name", f["id"]), str):
                        bad("not_text", f"floors[{n}]: 'name' must be text.", field=f"floors[{n}]")
                    if "north" in f and not _num(f["north"]):
                        bad("not_number", f"floors[{n}]: 'north' must be a number (degrees).", field=f"floors[{n}]")

    maps_cfg = manifest.get("maps")
    map_ids = []
    if maps_cfg is not None:
        if not isinstance(maps_cfg, list):
            bad("maps_invalid", "'maps' must be a list of {\"id\", \"name\", \"floor\"}.", field="maps")
        else:
            for n, m in enumerate(maps_cfg):
                if not isinstance(m, dict) or not isinstance(m.get("id"), str) or not m["id"].strip():
                    bad("maps_invalid", f"maps[{n}] must be an object with a text 'id'.", field=f"maps[{n}]")
                elif m["id"] in map_ids:
                    bad("map_duplicate", f"Duplicate map id {m['id']!r}.", field=f"maps[{n}]")
                else:
                    map_ids.append(m["id"])
                    if not isinstance(m.get("name", m["id"]), str):
                        bad("not_text", f"maps[{n}]: 'name' must be text.", field=f"maps[{n}]")
                    if m.get("floor") not in (None, "") and m["floor"] not in floor_ids:
                        bad("map_floor_unknown", f"maps[{n}]: floor {m['floor']!r} is not in 'floors'.", field=f"maps[{n}]")
                    if "north" in m and not _num(m["north"]):
                        bad("not_number", f"maps[{n}]: 'north' must be a number (degrees).", field=f"maps[{n}]")

    start = manifest.get("start")
    if start is not None and start not in seen:
        bad("start_unknown", f"'start' points to {start!r}, which is not a point id.", field="start")
    if "start_yaw" in manifest and not _num(manifest["start_yaw"]):
        bad("not_number", "'start_yaw' must be a number (degrees).", field="start_yaw")

    for p in points:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str):
            continue
        pid = p["id"]
        if not isinstance(p.get("name", pid), str):
            bad("not_text", f"Point {pid!r}: 'name' must be text.", point=pid, field="name")
        if not isinstance(p.get("text", ""), str):
            bad("not_text", f"Point {pid!r}: 'text' must be text.", point=pid, field="text")
        if p.get("floor") is not None and p["floor"] not in floor_ids:
            bad("floor_unknown", f"Point {pid!r}: floor {p['floor']!r} is not in 'floors'.", point=pid, field="floor")
        if "yaw" in p and not _num(p["yaw"]):
            bad("not_number", f"Point {pid!r}: 'yaw' must be a number (degrees).", point=pid, field="yaw")
        pm = p.get("map")
        if pm is not None:
            if not (isinstance(pm, (list, tuple)) and len(pm) == 2 and all(_num(c) for c in pm)):
                bad("map_pos_invalid", f"Point {pid!r}: 'map' must be [x, y] (numbers 0..1).", point=pid, field="map")
            elif not all(0 <= c <= 1 for c in pm):
                bad("map_pos_range", f"Point {pid!r}: 'map' {list(pm)} is outside 0..1.", point=pid, field="map")
        pos = p.get("pos")
        if pos is not None:
            if not isinstance(pos, dict):
                bad("pos_invalid", f"Point {pid!r}: 'pos' must be {{map id: [x, y]}}.", point=pid, field="pos")
            else:
                for mid, xy in pos.items():
                    if mid not in map_ids:
                        bad("map_unknown", f"Point {pid!r}: 'pos' names map {mid!r}, which is not in 'maps'.", point=pid, field="pos")
                    if not (isinstance(xy, (list, tuple)) and len(xy) == 2 and all(_num(c) for c in xy)):
                        bad("map_pos_invalid", f"Point {pid!r}: 'pos' of {mid!r} must be [x, y] (numbers 0..1).", point=pid, field="pos")
                    elif not all(0 <= c <= 1 for c in xy):
                        bad("map_pos_range", f"Point {pid!r}: 'pos' of {mid!r} {list(xy)} is outside 0..1.", point=pid, field="pos")
        for k, l in enumerate(p.get("links") or []):
            f = f"links[{k}]"
            if not isinstance(l, dict):
                bad("link_not_object", f"Point {pid!r}: {f} must be an object.", point=pid, field=f)
                continue
            if l.get("to") not in seen:
                bad("link_unknown", f"Point {pid!r}: {f} goes to {l.get('to')!r}, which does not exist.", point=pid, field=f)
            elif l["to"] == pid:
                bad("link_self", f"Point {pid!r}: {f} points to itself.", point=pid, field=f)
            if not _num(l.get("yaw")):
                bad("not_number", f"Point {pid!r}: {f} needs a numeric 'yaw' (degrees).", point=pid, field=f)
            if "pitch" in l and not (_num(l["pitch"]) and -90 <= l["pitch"] <= 90):
                bad("pitch_range", f"Point {pid!r}: {f} 'pitch' must be a number between -90 and 90.", point=pid, field=f)
            if "dist" in l and not _num(l["dist"]):
                bad("not_number", f"Point {pid!r}: {f} 'dist' must be a number (metres).", point=pid, field=f)
        for k, t in enumerate(p.get("tags") or []):
            f = f"tags[{k}]"
            if not isinstance(t, dict):
                bad("tag_not_object", f"Point {pid!r}: {f} must be an object.", point=pid, field=f)
                continue
            if not _num(t.get("yaw")) or not (_num(t.get("pitch")) and -90 <= t["pitch"] <= 90):
                bad("tag_angles", f"Point {pid!r}: {f} needs a numeric 'yaw' and a 'pitch' between -90 and 90.", point=pid, field=f)
            if not isinstance(t.get("text", ""), str):
                bad("not_text", f"Point {pid!r}: {f} 'text' must be text.", point=pid, field=f)
            if "html" in t and t["html"] is not None and not isinstance(t["html"], str):
                bad("tag_html", f"Point {pid!r}: {f} 'html' must be text (cleaned HTML, see docs/FORMAT.md).", point=pid, field=f)
            elif t.get("html"):
                for m in _IMG_USE.finditer(t["html"]):
                    ref = next(g for g in m.groups() if g is not None)
                    if ref not in image_ids:
                        bad("image_unknown", f"Point {pid!r}: {f} uses the picture {ref!r}, which is not (valid) in 'images'.", point=pid, field=f)
            if isinstance(t.get("html"), str):
                found = _VIDEO_USE.findall(t["html"])
                for tagtext in found:
                    attrs = {m.group(1).lower(): unescape(next(g for g in m.groups()[1:] if g is not None)) for m in _ATTR.finditer(tagtext)}
                    info = videos.parse(attrs.get("href"))
                    if info is None or info["kind"] != attrs.get("data-video"):
                        bad("video_invalid", f"Point {pid!r}: {f} has a video link that is not allowed: only https addresses of YouTube, "
                            "Vimeo or a direct .mp4/.webm/.ogv file, with a matching 'data-video'.", point=pid, field=f)
                if len(found) > videos.MAX_PER_LABEL:
                    bad("video_too_many", f"Point {pid!r}: {f} has {len(found)} videos; the limit is {videos.MAX_PER_LABEL}.", point=pid, field=f)
            if t.get("icon") is not None and t["icon"] not in TAG_ICONS:
                bad("tag_icon", f"Point {pid!r}: {f} icon {t['icon']!r} unknown; use one of {', '.join(TAG_ICONS)}.", point=pid, field=f)

    if assets is not None:
        for pid in ids:
            a = assets.get(pid)
            if a is None:
                bad("image_missing", f"Point {pid!r} has no image in 'assets'.", point=pid)
            elif not Path(a).is_file():
                bad("image_file", f"Image of point {pid!r} not found: {a}", point=pid)
        for mid in map_ids:
            a = assets.get("__map:" + mid)
            if a is None:
                bad("map_image_missing", f"Map {mid!r} has no \"__map:{mid}\" image in 'assets'.", field="maps")
            elif not Path(a).is_file():
                bad("map_image_file", f"Map image of {mid!r} not found: {a}", field="maps")
        for fid in (floor_ids if maps_cfg is None else []):          # first version: one map per floor, named like it
            a = assets.get("__map:" + fid)
            if a is None:
                bad("map_image_missing", f"Floor {fid!r} has no \"__map:{fid}\" image in 'assets'.", field="floors")
            elif not Path(a).is_file():
                bad("map_image_file", f"Map image of floor {fid!r} not found: {a}", field="floors")
        if has_map:
            a = assets.get("__map")
            if a is None:
                bad("map_image_missing", "'map' is set but 'assets' has no \"__map\" image.", field="map")
            elif not Path(a).is_file():
                bad("map_image_file", f"Map image not found: {a}", field="map")
    return issues
