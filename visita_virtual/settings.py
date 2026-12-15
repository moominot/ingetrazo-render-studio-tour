# SPDX-License-Identifier: GPL-3.0-or-later
"""What the panel remembers between sessions (not the document's data)."""
from __future__ import annotations

import json

from .points import DEFAULT_EYE

_STORE = "visita_virtual/settings"

SIZES = (1024, 2048, 4096)
THEMES = ("clar", "fosc", "custom")


class Settings:
    SAVED = ("eye_height", "quality", "css_path", "max_dist", "max_links", "out_dir", "show_markers")

    def __init__(self) -> None:
        self.eye_height = DEFAULT_EYE      # metres above the floor
        self.quality = 85                  # JPEG quality of the HTML
        self.css_path = ""                 # the user's own CSS (theme «custom»)
        self.max_dist = 12.0               # longest link, metres
        self.max_links = 4
        self.out_dir = ""                  # where the last visit went
        self.show_markers = True           # the points drawn over the 3D view

    def load(self) -> None:
        from PySide6.QtCore import QSettings
        try:
            data = json.loads(str(QSettings().value(_STORE, "") or "{}"))
        except (TypeError, ValueError):
            return
        for key in self.SAVED:
            if key in data and isinstance(data[key], (bool, int, float, str)):
                setattr(self, key, data[key])
        self.eye_height = min(5.0, max(0.3, float(self.eye_height)))

    def save(self) -> None:
        from PySide6.QtCore import QSettings
        QSettings().setValue(_STORE, json.dumps({k: getattr(self, k) for k in self.SAVED}))
