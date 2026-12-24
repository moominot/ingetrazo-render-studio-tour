# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Generate» flow: panoramas → links → map → one HTML.

No Qt here. The panel runs :func:`generate` in the interface's thread (``panos`` exports the model and pumps
the events while Blender works, see docs/PETICIONS.md), and ``progress`` moves its bar. The other modules (``panos``, ``links``,
``mapa``, ``export.build``) are imported when needed, so this one loads
while they are still being written, and the tests give it fakes
(``deps=``).

The contract is in ``docs/CONTRACTE.md``.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .model import MapDef


class Cancelled(Exception):
    """The user cancelled."""


class FlowError(Exception):
    """A failure with a message the panel can translate: ``key`` is the English text
    (with ``{name}`` holes) and ``values`` fills them."""

    def __init__(self, key: str, **values) -> None:
        super().__init__(key.format(**values))
        self.key, self.values = key, values


@dataclass
class Options:
    out_dir: Path
    file_name: str = "visita.html"
    size: int = 2048
    theme: str = "clar"                  # "clar" | "fosc" | "custom"
    css_extra: Path | None = None
    quality: int = 85
    max_dist: float = 12.0
    max_links: int = 4
    open_layers: list | None = None      # layers (tags) the links see through; None: the ones named like a door
    lang: str = "ca"
    mode: str = "single"


@dataclass
class Result:
    html: Path | None = None
    warnings: list = field(default_factory=list)      # [(English text, values)]
    panos: dict = field(default_factory=dict)


class Deps:
    """The functions of the other modules, found when first used."""

    def __init__(self, **fakes) -> None:
        self._fakes = fakes

    def _get(self, name, module, attr):
        if name in self._fakes:
            return self._fakes[name]
        import importlib
        # relative to this package: IngeTrazo loads the extension as «ingetrazo_plugin_visita_virtual», not «visita_virtual»
        return getattr(importlib.import_module(f".{module}", package=__package__), attr)

    @property
    def render_panos(self):
        return self._get("render_panos", "panos", "render_panos")

    @property
    def compute_links(self):
        return self._get("compute_links", "links", "compute_links")

    @property
    def project_labels(self):
        return self._get("project_labels", "labels", "project")

    @property
    def render_map(self):
        return self._get("render_map", "mapa", "render_map")

    @property
    def build_html(self):
        return self._get("build_html", "export.build", "build_html")


#: Where each stage of the bar ends: panoramas, links, maps (the page takes the rest). The panel's modal names the stage by it.
STAGES = (("Panoramas", 0.55), ("Links", 0.70), ("Maps", 0.95), ("Page", 1.0))


def safe_file_name(name: str, default: str = "visita") -> str:
    """A file name (with ``.html``) with nothing the file system dislikes."""
    stem = re.sub(r"\.html?$", "", str(name or "").strip(), flags=re.I)
    stem = unicodedata.normalize("NFC", stem)
    stem = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", stem)).strip(" .")
    return (stem or default) + ".html"


def build_manifest(visit, links: dict, map_pos: dict | None, lang: str, default_title: str = "", drawn=None, tags=None, images=None,
                   switches=None) -> dict:
    """The ``manifest`` that ``export.build.build_html`` takes (docs/FORMAT.md).

    ``map_pos``: ``{map id: {point id: (x, y)}}``, the maps that were drawn. A visit without floors and with one map keeps the
    first version's shape (``map``, ``points[].map``, asset ``__map``); any other gets ``maps`` and ``points[].pos`` (asset
    ``__map:<id>``). ``drawn``: the :class:`MapDef` of those maps (name, floor); a bare id is named after itself.
    ``tags``: ``{point id: [tag]}`` (the labels projected, plus the hand-made ones); by default ``visit.tags``.
    ``images``: ``{name: data URI}``, the pictures the tags' ``html`` names with ``data-img`` (each one written once).
    ``switches``: ``{point id: {"actions", "views"}}`` (``actions.manifest_fields``)."""
    tags = visit.tags if tags is None else tags
    map_pos = {k: v for k, v in (map_pos or {}).items() if v}
    by_id = {m.id: m for m in (drawn or ())}
    legacy = not visit.floors and len(map_pos) == 1
    floors = {f.id: f for f in visit.floors}
    pts = []
    for p in visit.points:
        item = {"id": p.id, "name": p.name, "text": p.text,
                "links": [{"to": k.to, "yaw": round(float(k.yaw), 2), "pitch": round(float(k.pitch), 2),
                           "dist": round(float(k.dist), 2)} for k in links.get(p.id, [])],
                "tags": list((tags or {}).get(p.id, []))}
        item.update((switches or {}).get(p.id, {}))
        if getattr(p, "yaw", 0.0):
            item["yaw"] = round(float(p.yaw), 1)               # where the page looks when it enters the point on its own
        if p.floor in floors:
            item["floor"] = p.floor
        here = {mid: [round(float(pos[p.id][0]), 4), round(float(pos[p.id][1]), 4)]
                for mid, pos in map_pos.items() if pos.get(p.id)}
        # A point the map's frame does not reach (the map shows only part of the model) is not drawn on that map: the page
        # would have no place for it, and the manifest only takes positions inside the picture.
        here = {mid: xy for mid, xy in here.items() if 0.0 <= xy[0] <= 1.0 and 0.0 <= xy[1] <= 1.0}
        if legacy and here:
            item["map"] = next(iter(here.values()))
        elif here:
            item["pos"] = here
        pts.append(item)
    manifest = {"title": visit.title.strip() or default_title or "Virtual visit",     # the page needs a title
                "subtitle": visit.subtitle, "info": visit.info,
                "lang": lang if lang in ("ca", "es", "en") else "en", "points": pts}
    if images:
        manifest["images"] = dict(images)
    if floors:
        manifest["floors"] = [{"id": f.id, "name": f.name, "north": 0, **({"color": f.color} if f.color else {})}
                              for f in floors.values()]
    if legacy:
        manifest["map"] = {"image": True, "north": 0}          # «map» asks for the «__map» image: only with a map
    elif floors or map_pos:
        manifest["maps"] = [{"id": mid, "name": getattr(by_id.get(mid), "name", mid) or mid,
                             "floor": getattr(by_id.get(mid), "floor", "") if getattr(by_id.get(mid), "floor", "") in floors else "",
                             "north": 0} for mid in map_pos]
    return manifest


def _maps_to_draw(visit) -> list:
    """The maps of the visit (a hand-made visit with only ``map_scene`` has one that shows everything)."""
    if visit.maps:
        return list(visit.maps)
    if visit.map_scene:
        return [MapDef(id="main", name=visit.map_scene, scene=visit.map_scene, point_ids=[p.id for p in visit.points])]
    return []


def generate(app, visit, opts: Options, progress=None, cancelled=None, deps: Deps | None = None) -> Result:
    """Run the whole flow. ``progress(fraction 0..1, text)``;
    ``cancelled()`` → True stops it between steps (``Cancelled`` is raised).
    Raises ``FlowError`` with a plain message when there is nothing to do."""
    deps = deps or Deps()
    say = progress or (lambda f, t: None)
    stop = cancelled or (lambda: False)

    def check():
        if stop():
            raise Cancelled()

    if not visit.points:
        raise FlowError("There are no points yet.")
    out_dir = Path(opts.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "panos"
    work.mkdir(exist_ok=True)
    result = Result()
    n = len(visit.points)

    # panoramas: 0 .. 0.55 of the bar (the model's export, then Blender, point by point)
    say(0.0, "Rendering panoramas…")

    def pano_progress(i, total, text=""):
        say(STAGES[0][1] * (i / max(1, total)), "Working out the links…" if text == "done" else (text or "Rendering panoramas…"))

    check()
    from . import actions as A
    acts = list(getattr(visit, "actions", None) or [])
    extra, notes = A.plan(app.scene, visit.points, acts) if acts else ([], [])      # the options of the actions: same eye, other scene
    result.warnings += notes
    panos = deps.render_panos(app, [*visit.points, *extra], size=opts.size, out_dir=work, quality=opts.quality,
                              progress=pano_progress, cancelled=stop)
    check()
    if getattr(panos, "cancelled", False):
        raise Cancelled()
    errors = getattr(panos, "errors", None) or {}
    missing = [f"{p.name} ({errors[p.id]})" if p.id in errors else p.name for p in visit.points if p.id not in panos]
    if missing:
        raise FlowError("No panorama came back for: {names}", names=", ".join(missing))
    result.panos = dict(panos)
    result.warnings += [("No panorama came back for: {names}", {"names": f"{x.name} ({errors[x.id]})" if x.id in errors else x.name})
                        for x in extra if x.id not in panos]
    switches, notes = A.manifest_fields(visit.points, acts, [x.id for x in extra if x.id in panos])
    result.warnings += notes

    # links: 0.55 .. 0.70
    say(STAGES[0][1], "Working out the links…")
    links = deps.compute_links(visit.points, getattr(app, "scene", None),
                               max_dist=opts.max_dist, max_links=opts.max_links, open_layers=opts.open_layers)
    check()
    if hasattr(links, "notes"):                       # the links module says it itself; here its ids become the points' names
        names = {p.id: p.name or p.id for p in visit.points}
        result.warnings += [(key, {k: names.get(i, i) for k, i in ids.items()}) for key, ids in links.notes]
    elif hasattr(links, "warnings"):
        result.warnings += [("{text}", {"text": str(w)}) for w in links.warnings]
    else:
        islands = _unreachable(visit.points, links)
        if n > 1 and islands:
            result.warnings.append(("Not linked to the rest: {names}", {"names": ", ".join(islands)}))

    # labels: the 3D anchors, as angles from each point that sees them
    tags, images = dict(visit.tags or {}), {}
    from . import labels as _L
    anchors = _L.visible_labels(list(getattr(visit, "labels", None) or []))      # a hidden label is not in the page
    if anchors:
        say(STAGES[0][1] + 0.1 * (STAGES[1][1] - STAGES[0][1]), "Placing the labels…")
        from . import labels as L
        scene = getattr(app, "scene", None)
        anchors = L.with_media(scene, anchors) if scene is not None else anchors      # their pictures, for the page
        projected, seen = deps.project_labels(visit.points, anchors, scene)
        tags = L.merge_manual(projected, tags)
        result.warnings += L.warnings_for(anchors, seen, {p.id: p.name or p.id for p in visit.points})
        images = L.used_images(scene, anchors, tags)                  # each picture once, only if a panorama shows it
        weight = L.tags_weight(tags, images)
        if weight > L.WEIGHT_WARN:
            result.warnings.append(("The labels weigh {mb} MB in the page. Use fewer or smaller pictures.", {"mb": f"{weight / 1e6:.1f}"}))
        check()

    if switches:
        result.warnings += A.warnings_for(visit.points, [a for a in acts if a["point"] in switches], getattr(app, "scene", None),
                                          deps.project_labels)
        check()

    # maps (every map scene, with the points it shows): 0.70 .. 0.95
    map_pos, assets, made = {}, {p.id: Path(panos[p.id]) for p in [*visit.points, *extra] if p.id in panos}, []
    jobs_map = [m for m in _maps_to_draw(visit) if any(i in {p.id for p in visit.points} for i in m.point_ids)]
    for k, m in enumerate(jobs_map):
        say(STAGES[1][1] + (STAGES[2][1] - STAGES[1][1]) * k / len(jobs_map), "Drawing the map…")
        shown = set(m.point_ids)
        map_path = work / f"mapa-{_slug(m.id)}.jpg"
        try:
            pos = deps.render_map(app, m.scene, [p for p in visit.points if p.id in shown], map_path, width=1600)
        except Exception as exc:  # noqa: BLE001 - the visit goes on without this map
            result.warnings.append(("The map {name} could not be drawn: {error}", {"name": m.name, "error": str(exc)}))
            pos = None
        if pos:
            map_pos[m.id] = {pid: xy for pid, xy in pos.items() if xy is not None}
            outside = [p.name for p in visit.points
                       if p.id in map_pos[m.id] and not all(0.0 <= c <= 1.0 for c in map_pos[m.id][p.id])]
            if outside:
                result.warnings.append(("On the map {name} these points are outside its view and are left off it: {names}. "
                                        "Widen the map's view to show them.", {"name": m.name, "names": ", ".join(outside)}))
            assets["__map:" + m.id] = map_path
            made.append(m)
        check()
    if not visit.floors and len(map_pos) == 1:                  # the first version's shape: one map, «__map»
        assets["__map"] = assets.pop("__map:" + next(iter(map_pos)))

    # the page: 0.95 .. 1
    say(STAGES[2][1], "Writing the page…")
    out_path = out_dir / safe_file_name(opts.file_name)
    manifest = build_manifest(visit, links, map_pos, opts.lang, default_title=out_path.stem, drawn=made, tags=tags, images=images,
                              switches=switches)
    result.html = Path(deps.build_html(manifest, assets, out_path, theme=opts.theme, css_extra=opts.css_extra,
                                       image_format="jpeg", quality=opts.quality, mode=opts.mode))
    say(1.0, "Done.")
    return result


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(text)) or "main"


def _unreachable(points, links: dict) -> list:
    """The names of the points that cannot be reached from the first one by
    links (either direction counts: a visitor can walk back)."""
    ids = [p.id for p in points]
    if not ids:
        return []
    graph = {i: set() for i in ids}
    for a, ls in (links or {}).items():
        for k in ls:
            if a in graph and k.to in graph:
                graph[a].add(k.to)
                graph[k.to].add(a)
    seen, todo = {ids[0]}, [ids[0]]
    while todo:
        for b in graph[todo.pop()]:
            if b not in seen:
                seen.add(b)
                todo.append(b)
    return [p.name for p in points if p.id not in seen]
