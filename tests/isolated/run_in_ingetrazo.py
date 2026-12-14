# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs INSIDE an isolated IngeTrazo (launch.py): the real extension handle ``app``, the program's own Render Studio, a house of three
rooms with three points -> 3 panoramas, the links, the tags and the map, with the times. Writes the pictures and ``tour.json`` (the
prototype's manifest) next to the summary. ``RESULT`` is the summary text."""
import json
import os
import sys
import time
from pathlib import Path

repo = Path(os.environ["VISITA_REPO"])
sys.path[:0] = [str(repo), str(repo / "tests")]
out = Path(os.environ["VISITA_PROBE_SUMMARY"]).parent / "out"
out.mkdir(parents=True, exist_ok=True)

import house_model as H  # noqa: E402
from PySide6.QtCore import QTimer  # noqa: E402

from visita_virtual import links, mapa, panos  # noqa: E402
from visita_virtual.blender import jobs  # noqa: E402

lines = []


def say(*a):
    lines.append(" ".join(str(x) for x in a))


scene = app.scene
rs = jobs.find_render_studio()
say("render studio:", getattr(rs, "__name__", None), getattr(rs, "__version__", None))
say("blender:", jobs.find_blender(app).where)
H.build_house(scene)
scene.version += 1
settings = {"look": "clear", "quality": 0}
points = H.add_point_scenes(scene, settings)
H.add_map_scene(scene).extras["render_studio"] = dict(settings)
say("viewport:", type(app.viewport).__name__, "| scene faces:", len(scene.mesh.faces))

# the window must stay alive while Blender works (the event loop is pumped): count the ticks of a timer
ticks = [0]
timer = QTimer()
timer.timeout.connect(lambda: ticks.__setitem__(0, ticks[0] + 1))
timer.start(50)

progress = []
t0 = time.monotonic()
res = panos.render_panos(app, points, size=2048, out_dir=out / "panos", quality=85,
                         progress=lambda i, n, t: progress.append((i, n, t)))
total = time.monotonic() - t0
say(f"3 panos 2048x1024 (Cycles draft, 32 samples): {total:.1f} s in all; Blender per point {res.timings}; errors {res.errors}")
say(f"UI ticks during the render (50 ms timer): {ticks[0]} (a frozen window gives ~0; {total / 0.05:.0f} would be perfect)")
say("progress:", progress[:3], "...", progress[-1])

t0 = time.monotonic()
again = panos.render_panos(app, points, size=2048, out_dir=out / "panos")
say(f"second call, nothing changed: {time.monotonic() - t0:.2f} s, cached {again.cached}, rendered {list(again.timings)}")

t0 = time.monotonic()
big = panos.render_panos(app, points[:1], size=4096, out_dir=out / "panos4k", level=0)
say(f"1 pano 4096x2048 draft: {time.monotonic() - t0:.1f} s (Blender {big.timings})")
t0 = time.monotonic()
med = panos.render_panos(app, points[:1], size=2048, out_dir=out / "panos_q1", level=1)
say(f"1 pano 2048x1024 medium quality (128 samples): {time.monotonic() - t0:.1f} s (Blender {med.timings})")
t0 = time.monotonic()
hi = panos.render_panos(app, points[:1], size=4096, out_dir=out / "panos4k_q1", level=1)
say(f"1 pano 4096x2048 medium quality (128 samples): {time.monotonic() - t0:.1f} s (Blender {hi.timings})")

t0 = time.monotonic()
lk = links.compute_links(points, scene)
say(f"links from the live scene (numpy rays): {time.monotonic() - t0:.3f} s ->", {k: [(l.to, l.yaw, l.dist) for l in v] for k, v in lk.items()},
    "warnings", lk.warnings)
tags = links.project_tags(points, [{"pos": (4.0, 0.4, 0.75), "text": "table"}, {"pos": (7.5, 1.0, 0.5), "text": "chest"}], scene)
say("tags:", {k: [(t["text"], t["yaw"], t["pitch"]) for t in v] for k, v in tags.items()})

t0 = time.monotonic()
xy = mapa.render_map(app, "Mapa", points, out / "mapa.jpg", width=1600)
say(f"map 1600 px: {time.monotonic() - t0:.1f} s ->", xy)

tour = {"title": "Casa de prova", "subtitle": "Visita virtual (proba aillada)", "north": 0,
        "points": [{"id": p.id, "name": p.name, "text": "", "map": list(xy[p.id]), "image": f"panos/{p.id}.jpg",
                    "links": [{"to": l.to, "yaw": l.yaw, "pitch": l.pitch, "dist": l.dist} for l in lk[p.id]],
                    "tags": [{"yaw": t["yaw"], "pitch": t["pitch"], "text": t["text"]} for t in tags[p.id]]} for p in points]}
(out / "tour.json").write_text(json.dumps(tour, indent=1, ensure_ascii=False), encoding="utf-8")
timer.stop()
RESULT = "\n".join(lines)
