# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Add point» tool: click the floor and a point of the visit is made
with the eye at eye height; drag from there to say where it looks. It stays
on, to make the next one; Esc leaves it."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF
from PySide6.QtGui import QVector3D

from tools.base import Tool, ToolContext

from .texts import tr

#: Further than this (pixels) from the press, it was a drag.
DRAG_PX = 6.0


class AddPointTool(Tool):
    name = "Add point"
    description = "Add a point of the virtual visit: click the floor."
    vcb_label = None
    wireframe_color = (0.91, 0.45, 0.16, 1.0)

    def __init__(self, settings, on_add, on_state=None, on_exit=None) -> None:
        self.settings = settings
        self.on_add = on_add          # on_add(viewport, base, look_at or None)
        self.on_state = on_state
        self.on_exit = on_exit
        self._press = None
        self._press_px = None
        self._look_at = None
        self._dragged = False
        self._hover = None

    # ---- lifecycle ----
    def on_activate(self, viewport) -> None:
        self.name = tr("Add point")
        self._forget()
        if self.on_state is not None:
            self.on_state(True)

    def on_deactivate(self, viewport) -> None:
        self._forget()
        if self.on_state is not None:
            self.on_state(False)

    def _forget(self) -> None:
        self._press = self._press_px = self._look_at = self._hover = None
        self._dragged = False

    def on_cancel(self, viewport) -> None:
        if self._press is not None:
            self._forget()
            viewport.update()
            return
        if self.on_exit is not None:
            self.on_exit()

    # ---- the mouse ----
    def drag_plane(self, viewport):
        return None                    # a click needs a real point to stand on

    def on_click(self, ctx: ToolContext) -> None:
        self._press = QVector3D(ctx.world)
        self._press_px = QPointF(ctx.screen)
        self._look_at = None
        self._dragged = False

    def on_hover(self, ctx: ToolContext) -> None:
        self._hover = QVector3D(ctx.world)
        if self._press is not None and self._press_px is not None:
            if not self._dragged and math.hypot(ctx.screen.x() - self._press_px.x(),
                                                ctx.screen.y() - self._press_px.y()) > DRAG_PX:
                self._dragged = True
            if self._dragged:
                self._look_at = QVector3D(ctx.world)
        ctx.viewport.update()

    def on_release(self, viewport) -> None:
        if self._press is None:
            return
        base, look, dragged = self._press, self._look_at, self._dragged
        self._forget()
        self.on_add(viewport, (base.x(), base.y(), base.z()),
                    (look.x(), look.y(), look.z()) if (dragged and look is not None) else None)
        viewport.update()

    # ---- what is drawn ----
    def rubber_band_lines(self):
        base = self._press if self._press is not None else self._hover
        if base is None:
            return []
        eye = base + QVector3D(0, 0, self.settings.eye_height)
        lines = [(base, eye)]
        if self._look_at is not None:
            lines.append((eye, self._look_at))
        return lines

    def value_label(self):
        base = self._press if self._press is not None else self._hover
        if base is None:
            return None
        from core.units import fmt_len
        return (fmt_len(self.settings.eye_height), base + QVector3D(0, 0, self.settings.eye_height))

    def status_clause(self) -> str:
        return tr("Click the floor to put a point · drag to say where it looks · Esc = done")
