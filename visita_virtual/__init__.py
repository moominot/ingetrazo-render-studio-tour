# SPDX-License-Identifier: GPL-3.0-or-later
"""Render Studio 360 Tour: 360° panoramas from points marked on the 3D model, exported as one HTML.

An extension for IngeTrazo (setup(app), docs/plugins.md). The points are
scenes in the folder «Visita virtual»; the light, the sky and the landscape of
each panorama are Render Studio's settings in that scene.

Install: copy the ``visita_virtual`` folder into IngeTrazo's plugins folder
(Extensions ▸ Open plugins folder) and restart IngeTrazo.
"""
from __future__ import annotations

__version__ = "0.6.0"


def _language() -> str:
    from core.i18n import current_language
    return current_language()


def setup(app) -> None:
    from . import icons, texts
    texts.LANGUAGE = _language
    from .panel import VisitPanel
    panel = VisitPanel(app)
    dock = app.add_panel(texts.tr("Render Studio 360 Tour"), panel, **icons.panel_icon(app, "visit"))
    app.add_menu_action(texts.tr("Render Studio 360 Tour…"), lambda: app.show_panel(dock),
                        tip=texts.tr("Show the tab: 360° points of view of the model, exported as one web page."))
    from . import ai
    ai.register(app, panel)
