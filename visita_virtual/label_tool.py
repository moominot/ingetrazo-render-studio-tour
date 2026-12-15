# SPDX-License-Identifier: GPL-3.0-or-later
"""The «Add label» tool: click the model and an anchor is made at the point hit. A face with a material gives its name and the
«material» icon; any other starts empty with the «info» icon. A small window opens by the click to write the text and pick the icon. It stays on for the next one; Esc leaves it."""
from __future__ import annotations

from PySide6.QtGui import QVector3D

from tools.base import Tool, ToolContext

from . import labels as L
from .texts import tr


class AddLabelTool(Tool):
    name = "Add label"
    description = "Add a label to the model: click what you want to tell about."
    vcb_label = None
    wireframe_color = (0.91, 0.45, 0.16, 1.0)

    def __init__(self, on_add, on_state=None, on_exit=None, on_miss=None) -> None:
        self.on_add = on_add          # on_add(viewport, pos, normal, text, icon, screen position of the click)
        self.on_state = on_state
        self.on_exit = on_exit
        self.on_miss = on_miss        # on_miss(): the click hit no face
        self._hover = None

    def on_activate(self, viewport) -> None:
        self.name = tr("Add label")
        self._hover = None
        if self.on_state is not None:
            self.on_state(True)

    def on_deactivate(self, viewport) -> None:
        self._hover = None
        if self.on_state is not None:
            self.on_state(False)

    def on_cancel(self, viewport) -> None:
        if self.on_exit is not None:
            self.on_exit()

    def drag_plane(self, viewport):
        return None                    # a click needs a real point of the model

    def on_hover(self, ctx: ToolContext) -> None:
        self._hover = QVector3D(ctx.world)
        ctx.viewport.update()

    def on_click(self, ctx: ToolContext) -> None:
        vp = ctx.viewport
        try:
            face, group = vp.pick_face_any(ctx.screen.x(), ctx.screen.y())
        except Exception:  # noqa: BLE001 - nothing to pick in this viewport
            face, group = None, None
        if face is None:
            if self.on_miss is not None:
                self.on_miss()
            return
        text, icon = L.defaults_for(face, group)
        w = ctx.world
        ray = None
        try:
            _origin, direction = vp._pixel_to_ray(ctx.screen.x(), ctx.screen.y())
            if direction is not None:
                ray = (direction.x(), direction.y(), direction.z())
        except Exception:  # noqa: BLE001 - a viewport without a pick ray: the face's own normal
            ray = None
        self.on_add(vp, (w.x(), w.y(), w.z()), L.world_normal(face, group, ray), text, icon, ctx.screen)
        vp.update()

    def status_clause(self) -> str:
        return tr("Click the model to put a label · Esc = done")
