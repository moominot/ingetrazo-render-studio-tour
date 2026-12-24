# SPDX-License-Identifier: GPL-3.0-or-later
"""360° panoramas: one equirectangular JPEG (2:1) per point, rendered by Blender (Cycles) through IngeTrazo's core with the
Render Studio settings kept in the point's scene. See docs/PANOS.md.

Two steps, so the window never freezes and the document is never touched from a worker thread:

* :func:`prepare_panos` (GUI thread): shows each point's scene, exports the model and writes the Blender job; a picture that
  is already up to date (same model, settings, eye, size) is not prepared again.
* :func:`run_panos` (any thread): runs Blender, one picture at a time, and keeps the JPEGs.

:func:`render_panos` does both. Called from the GUI thread it keeps the events going while Blender works.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from .blender import jobs
from .texts import tr
from .blender.jobs import Cancelled, RenderError  # noqa: F401 - re-exported

_log = logging.getLogger(__name__)

CACHE_DIR = ".panos"

#: ``{(id(scene), point id): (token, key)}``: in this session, a point whose scene and settings did not change since the last
#: picture is known up to date without exporting the model again.
_QUICK: dict = {}


class PanoResult(dict):
    """``{point id: Path}`` of the pictures that are ready (new or cached), plus what happened: ``cached`` (ids not redone),
    ``errors`` (``{id: message}``), ``timings`` (``{id: seconds of Blender}``), ``cancelled``."""

    def __init__(self):
        super().__init__()
        self.cached: list = []
        self.errors: dict = {}
        self.timings: dict = {}
        self.cancelled = False


@dataclass
class PanoJob:
    point: object
    out: Path
    key: str
    token: object = None
    work: Path | None = None
    job: Path | None = None
    script: Path | None = None
    how: str = ""
    cached: bool = False
    error: str = ""
    size: int = 2048
    meta: Path | None = None
    log: list = field(default_factory=list)


def _view_digest(view) -> str:
    d = {k: v for k, v in view.__dict__.items() if k not in ("name", "folder")}
    return json.dumps(d, sort_keys=True, default=str)


def _eye(point):
    return tuple(round(float(c), 3) for c in point.eye)


def file_stem(pid: str) -> str:
    """The point's id as a file name. The id comes from the document (or is the scene's name): one with ``/`` or ``..`` would
    write outside the folder. A plain id stays as it is; any other gets a digest, so two ids never share a file."""
    pid = str(pid)
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", pid):
        return pid
    plain = re.sub(r"[^A-Za-z0-9_-]+", "_", pid)[:40]
    return f"{plain}-{hashlib.sha256(pid.encode('utf-8', 'replace')).hexdigest()[:10]}"


def _meta_path(out_dir: Path, pid: str) -> Path:
    return out_dir / CACHE_DIR / f"{file_stem(pid)}.json"


def _is_current(job: PanoJob, key: str) -> bool:
    try:
        return job.out.is_file() and json.loads(job.meta.read_text(encoding="utf-8")).get("key") == key
    except (OSError, ValueError):
        return False


def prepare_panos(app, points, size: int = 2048, out_dir=None, quality: int = 85, cancelled=None, level=None,
                  force: bool = False, progress=None) -> list:
    """The jobs for ``points`` (GUI thread). ``level``: Cycles quality 0/1/2 (None = the one in the point's Render Studio
    settings). ``force``: redo every picture."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / CACHE_DIR).mkdir(exist_ok=True)
    scene = app.scene
    size = int(size)
    jobs_out = []
    for k, p in enumerate(points, 1):
        if progress is not None:
            progress(k, len(points), tr("Exporting the model for «{name}»…", name=getattr(p, "name", p.id)))
        j = PanoJob(point=p, out=out_dir / f"{file_stem(p.id)}.jpg", key="", size=size, meta=_meta_path(out_dir, p.id))
        jobs_out.append(j)
        if cancelled is not None and cancelled():
            j.error = "cancelled"
            continue
        view = jobs.find_view(scene, p.scene_name)
        if view is None:
            j.error = f"scene {p.scene_name!r} not found"
            continue
        common = (_eye(p), size, int(quality), level, jobs.PANO_VERSION)
        version = getattr(scene, "content_version", getattr(scene, "version", 0))
        j.token = (version, _view_digest(view), jobs.settings_digest(view, scene), *common)
        quick = _QUICK.get((id(scene), p.id))
        if not force and quick and quick[0] == j.token and _is_current(j, quick[1]):
            j.cached, j.key = True, quick[1]
            continue
        try:
            j.work = jobs.work_dir(file_stem(p.id))
            camera = jobs.eye_camera(p.eye, 2.0)
            j.job, j.script, j.how = jobs.write_job(app, view, camera, j.work, size, size // 2, projection="360",
                                                    jpeg_quality=quality, level=level)
            model = j.work / "model.glb"
            j.key = jobs.key_of(jobs.sha256_file(model), jobs.settings_digest(view, scene), j.how, *common,
                                *filter(None, [jobs.lights_digest(j.job)]))
        except Exception as exc:  # noqa: BLE001 - one point never stops the others
            _log.exception("pano job for %s not prepared", p.id)
            j.error = f"{type(exc).__name__}: {exc}"
            continue
        if not force and _is_current(j, j.key):
            j.cached = True
            _QUICK[(id(scene), p.id)] = (j.token, j.key)
            shutil.rmtree(j.work, ignore_errors=True)
            j.work = None
    return jobs_out


def run_panos(jobs_list, progress=None, cancelled=None, found=None, app=None, timeout: float | None = 3600.0) -> PanoResult:
    """Run the jobs of :func:`prepare_panos` (any thread). Blender runs one picture at a time (each uses every core)."""
    from core import render_blender as rb
    result = PanoResult()
    n = len(jobs_list)
    found = found or jobs.find_blender(app)
    pending = [j for j in jobs_list if not j.cached and not j.error]
    if pending and found is None:
        for j in pending:
            j.error = "Blender was not found"
    for i, j in enumerate(jobs_list, 1):
        pid = j.point.id
        name = getattr(j.point, "name", pid)
        if cancelled is not None and cancelled():
            result.cancelled = True
            break
        if j.error:
            result.errors[pid] = j.error
            if progress:
                progress(i, n, f"{name}: {j.error}")
            continue
        if j.cached:
            result.cached.append(pid)
            result[pid] = j.out
            if progress:
                progress(i, n, f"{name} (up to date)")
            continue
        label = tr("Panorama {i} of {n}: {name}", i=i, n=n, name=name)
        if progress:
            progress(i, n, label)
        last = [0.0]

        def on_line(line, i=i, name=name):
            frac = rb.progress_of(line)
            if frac is not None and progress and time.monotonic() - last[0] > 0.5:
                last[0] = time.monotonic()
                progress(i, n, f"{label} {frac * 100:.0f} %")

        t0 = time.monotonic()
        try:
            j.log = jobs.run_blender(jobs.argv_for(found, j.script, j.job), cancelled=cancelled, on_line=on_line,
                                     timeout=timeout)
            made = j.work / "pano.jpg"
            if not made.is_file():
                raise RenderError("Blender ended without the picture: " + " | ".join(j.log[-6:]))
            tmp = j.out.with_suffix(".jpg.part")
            shutil.copyfile(made, tmp)
            tmp.replace(j.out)
            j.meta.write_text(json.dumps({"key": j.key, "size": j.size, "eye": list(_eye(j.point)), "how": j.how}),
                              encoding="utf-8")
            result[pid] = j.out
            result.timings[pid] = round(time.monotonic() - t0, 2)
            if j.token is not None and app is not None:
                _QUICK[(id(app.scene), pid)] = (j.token, j.key)
            shutil.rmtree(j.work, ignore_errors=True)
        except Cancelled:
            result.cancelled = True
            shutil.rmtree(j.work, ignore_errors=True)
            break
        except Exception as exc:  # noqa: BLE001 - say it, go on with the next point
            _log.exception("pano %s failed", pid)
            result.errors[pid] = f"{type(exc).__name__}: {exc}"
    for j in jobs_list:                                # jobs prepared and never run (cancelled): nothing is left behind
        if j.work is not None and j.point.id not in result.errors:
            shutil.rmtree(j.work, ignore_errors=True)
    if progress and not result.cancelled:
        progress(n, n, "done")
    return result


def render_panos(app, points, size: int = 2048, out_dir=None, quality: int = 85, progress=None, cancelled=None,
                 level=None, force: bool = False) -> PanoResult:
    """The pictures of ``points`` as ``{point.id: Path}`` (JPEG, ``size`` × ``size / 2``, in ``out_dir``). Only the points whose
    model, Render Studio settings, eye or size changed are rendered again. ``progress(i, n, text)``; ``cancelled()`` is asked while
    Blender works (Blender is stopped at once; what was finished stays). Returns what is ready; see :class:`PanoResult`."""
    if out_dir is None:
        raise ValueError("out_dir is required")
    def exporting(k, total, text):                     # the model's export: the first 30 % of the panoramas' share
        if progress:
            progress(round(0.3 * (k - 1), 6), total, text)

    def rendering(i, total, text):                     # Blender's work: the rest
        if progress:
            progress(round(0.3 * total + 0.7 * i, 6), total, text)

    todo = prepare_panos(app, points, size, out_dir, quality, cancelled, level, force, progress=exporting)
    return run_panos(todo, rendering, cancelled, app=app)
