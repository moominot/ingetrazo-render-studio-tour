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
class Point:
    id: str
    name: str
    scene_name: str
    eye: tuple = (0.0, 0.0, 0.0)          # metres
    text: str = ""
    links_manual: list = field(default_factory=list)
    links_excluded: list = field(default_factory=list)


@dataclass
class Visit:
    title: str = ""
    subtitle: str = ""
    info: str = ""
    theme: str = "clar"
    map_scene: str = ""
    points: list = field(default_factory=list)
    tags: dict = field(default_factory=dict)   # point id -> [{"yaw","pitch","text"}]
