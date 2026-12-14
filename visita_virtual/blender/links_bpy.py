# SPDX-License-Identifier: GPL-3.0-or-later
"""Ray casts for the links and the tags: the model (GLB or .blend) in, the distance of the first hit of each ray out.

    blender -b --factory-startup --python links_bpy.py -- in.json

``in.json``: ``{"model": path (.glb or .blend), "rays": [[ox, oy, oz, tx, ty, tz], ...], "out": path}``. ``out``: ``{"hits": [t or null]}``,
``t`` in metres from the origin along the ray toward the target (``null`` = nothing between origin and target).
The BVH of Blender answers in O(log n) per ray, so a model of millions of triangles costs the same few seconds as a small one.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
model = job["model"]
if model.lower().endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=model)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=model)

deps = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
for ob in bpy.data.objects:
    if ob.type != "MESH" or ob.hide_render:
        continue
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    base = len(verts)
    mw = ob.matrix_world
    verts += [mw @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    polys += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
tree = BVHTree.FromPolygons(verts, polys, epsilon=0.0)

hits = []
for ox, oy, oz, tx, ty, tz in job["rays"]:
    o, t = Vector((ox, oy, oz)), Vector((tx, ty, tz))
    d = t - o
    length = d.length
    if length < 1e-9:
        hits.append(None)
        continue
    d /= length
    loc, _n, _i, dist = tree.ray_cast(o, d, length)      # the first hit is all the callers need
    hits.append(None if loc is None else dist)
Path(job["out"]).write_text(json.dumps({"hits": hits}), encoding="utf-8")
print("[visita] rays", len(hits), flush=True)
