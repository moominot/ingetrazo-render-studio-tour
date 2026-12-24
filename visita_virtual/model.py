# SPDX-License-Identifier: GPL-3.0-or-later
"""Data model of a virtual visit (see docs/CONTRACTE.md)."""
from __future__ import annotations

from dataclasses import dataclass, field

FOLDER = "Visita virtual"
EXTRAS_KEY = "ingetrazo_visita"


@dataclass
class Link:
    to: str
    yaw: float      # degrees, 0 = +Y of the model, clockwise seen from above
    pitch: float = 0.0
    dist: float = 0.0


@dataclass
class Floor:
    """A floor (planta): a group of scenes, a sub-folder of «Visita virtual», with its own map scene."""
    id: str
    name: str
    map_scene: str = ""             # the scene of its first map
    folder: str = ""
    color: str = ""                 # "#rrggbb"


@dataclass
class MapDef:
    """A map: a saved scene that shows the listed points (of any floor)."""
    id: str
    name: str                       # the map's own name (= its scene's)
    scene: str
    floor: str = ""
    point_ids: list = field(default_factory=list)


@dataclass
class Point:
    id: str
    name: str
    scene_name: str
    eye: tuple = (0.0, 0.0, 0.0)          # metres
    text: str = ""
    links_manual: list = field(default_factory=list)
    links_excluded: list = field(default_factory=list)
    floor: str = ""                       # id of its Floor ("" = no floors)
    yaw: float = 0.0                      # where its saved camera looks (page convention, degrees)


@dataclass
class Visit:
    title: str = ""
    subtitle: str = ""
    info: str = ""
    theme: str = "clar"
    map_scene: str = ""
    points: list = field(default_factory=list)
    floors: list = field(default_factory=list)   # Floor objects; empty = one map (map_scene) for all
    maps: list = field(default_factory=list)     # MapDef objects, floor by floor
    tags: dict = field(default_factory=dict)   # point id -> [{"yaw","pitch","text"}]: hand-made, already projected
    labels: list = field(default_factory=list)  # 3D anchors {"id","pos","normal","text","icon"}: projected on export (labels.py)
    actions: list = field(default_factory=list)  # buttons that change a point's panorama (actions.py)
