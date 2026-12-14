# SPDX-License-Identifier: GPL-3.0-or-later
"""Fallback panorama script (no Render Studio): runs IngeTrazo's own ``render_scene.py`` on the job, with the camera turned into an
equirectangular one just before the render, and saves the result as a JPEG.

    blender -b --factory-startup --python pano_bpy.py -- job.json
"""
import json
import math
import sys
from pathlib import Path

import bpy

job_path = Path(sys.argv[sys.argv.index("--") + 1])
job = json.loads(job_path.read_text(encoding="utf-8"))
visita = job.get("visita") or {}


def to_panorama(*_a):
    cam = bpy.context.scene.camera
    if cam is None or visita.get("projection") != "360":
        return
    d = cam.data
    d.type = "PANO"
    d.dof.use_dof = False
    d.panorama_type = "EQUIRECTANGULAR"
    d.longitude_min, d.longitude_max = -math.pi, math.pi
    d.latitude_min, d.latitude_max = -math.pi / 2, math.pi / 2


def render(*args, **kwargs):
    to_panorama()
    return bpy.ops.render.render(*args, **kwargs)


# render_scene.py builds the scene and renders at import: every render call of it goes through ``render`` above, which turns the camera first.
script = job_path.parent / "render_scene.py"
source = script.read_text(encoding="utf-8").replace("bpy.ops.render.render(", "_visita_render(")
exec(compile(source, str(script), "exec"), {"__name__": "__main__", "__file__": str(script), "_visita_render": render})
if visita.get("output"):
    scene = bpy.context.scene
    st = scene.render.image_settings
    st.file_format, st.quality, st.color_mode = "JPEG", int(visita.get("jpeg_quality", 85)), "RGB"
    bpy.data.images["Render Result"].save_render(filepath=visita["output"], scene=scene)
    print("[visita] saved", visita["output"], flush=True)
