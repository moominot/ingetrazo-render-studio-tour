# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared plumbing for panoramas, links and the map: build a Blender job from a scene and run Blender.

Everything that touches the document (``SceneShown``, the model's export) must run on IngeTrazo's GUI thread;
:func:`run_blender` only needs the files and can run on any thread.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import types
import logging
import math
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

_log = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
#: Bump when the way a panorama is made changes: it invalidates every cached picture.
PANO_VERSION = 1


class Cancelled(Exception):
    """The user cancelled while Blender was running."""


class RenderError(RuntimeError):
    """Blender ended without the picture (the message carries the end of its log)."""


# ---- Render Studio -----------------------------------------------------------------------------

def find_render_studio():
    """The loaded Render Studio package (IngeTrazo imports extensions as ``ingetrazo_plugin_<name>``), or None.
    Its job writer is a plain function of the scene and the settings, so no panel is needed."""
    for name in ("ingetrazo_plugin_render_studio", "render_studio"):
        mod = sys.modules.get(name)
        if mod is not None:
            return mod
    try:
        return importlib.import_module("render_studio")
    except Exception:  # noqa: BLE001 - not installed: the fallback path
        return None


def _forget_lights(rs) -> None:
    """Render Studio remembers the lights by the model's ``content_version``, which showing another scene does not change: without this
    every picture would have the lights of the first scene, also the ones its own scene hides."""
    try:
        cache = getattr(importlib.import_module(rs.__name__ + ".lights"), "_ALL_CACHE", None)
        if isinstance(cache, dict):
            cache.update(ref=None, version=None, out=None)
    except Exception:  # noqa: BLE001 - another version of Render Studio: nothing to forget
        pass


def lights_digest(job: Path) -> str:
    """The lights of a job as text, for the cache key: they are not in the model's file. Empty when there are none."""
    try:
        lights = (json.loads(Path(job).read_text(encoding="utf-8")).get("studio") or {}).get("lights")
    except (OSError, ValueError, AttributeError):
        return ""
    return json.dumps(lights, sort_keys=True, default=str) if lights else ""


def _document_settings(scene):
    """The settings Render Studio keeps for the whole document (``scene.plugin_data["render_studio"]``): what its panel shows
    when a scene has none of its own."""
    block = (getattr(scene, "plugin_data", None) or {}).get("render_studio")
    raw = block.get("settings") if isinstance(block, dict) else None
    return raw if isinstance(raw, dict) and raw else None


def document_materials(scene) -> dict:
    """What Render Studio's material editor keeps in the document, by material (double-sided glass, relief, maps…). Read from the
    scene: ``app.document_data`` gives an extension its OWN data, never another one's."""
    block = (getattr(scene, "plugin_data", None) or {}).get("render_studio")
    specs = block.get("materials") if isinstance(block, dict) else None
    return json.loads(json.dumps(specs)) if isinstance(specs, dict) else {}


def _raw_settings(view, scene=None):
    """A scene's own Render Studio settings, else the document's; None when there are none."""
    own = (getattr(view, "extras", None) or {}).get("render_studio")
    if isinstance(own, dict) and own:
        return own
    return _document_settings(scene) if scene is not None else None


def studio_settings(view, scene=None):
    """The cleaned Render Studio settings of a scene (``extras["render_studio"]``); if it has none, the document's own
    (clouds, sky, light as the user left them in the panel). None without Render Studio or without any."""
    rs = find_render_studio()
    raw = _raw_settings(view, scene)
    if rs is None or not raw:
        return None
    store = importlib.import_module(rs.__name__ + ".settings_store")
    return store.clean(raw)


def settings_digest(view, scene=None) -> str:
    """Text that changes when what the scene tells Render Studio changes (for the cache key)."""
    return json.dumps([_raw_settings(view, scene) or {}, document_materials(scene)], sort_keys=True, default=str)


# ---- Cameras -----------------------------------------------------------------------------------

def eye_camera(eye, aspect: float = 2.0):
    """An ``OrbitCamera`` whose eye is exactly ``eye`` and which looks toward +Y (north of the model), horizontally:
    in an equirectangular picture the centre is what the camera looks at, so yaw 0 of the visit is +Y."""
    from core.camera import OrbitCamera
    from PySide6.QtGui import QVector3D
    cam = OrbitCamera()
    cam.perspective = True
    cam.yaw, cam.pitch, cam.distance = -math.pi / 2, 0.0, 1.0
    cam.target = QVector3D(eye[0], eye[1] + 1.0, eye[2])
    cam.aspect = aspect
    return cam


def find_view(scene, name: str):
    for v in getattr(scene, "saved_views", None) or ():
        if v.name == name:
            return v
    return None


# ---- Jobs --------------------------------------------------------------------------------------

def _studio_kwargs(app, settings: dict, width: int, height: int, output: dict, level) -> dict:
    """The arguments of Render Studio's ``write_studio_job`` from a scene's cleaned settings: the same mapping its panel makes
    (``panel._render_job``), without the panel."""
    hdri = settings.get("hdri")
    if hdri:
        hdri = {"path": hdri["path"], "rotation": hdri.get("rotation", 0.0), "strength": 2.0 ** hdri.get("brightness", 0.0),
                "height": hdri.get("height", 2.5), "light": hdri.get("light", True)}
    backdrop = settings.get("backdrop")
    if backdrop:
        backdrop = {"path": backdrop["path"], "fit": backdrop.get("fit", "fill"),
                    "strength": 2.0 ** backdrop.get("brightness", 0.0)}
    materials = document_materials(app.scene)
    win = getattr(app, "window", None)
    doc = getattr(win, "_current_path", None)
    return dict(
        engine="cycles", quality=settings.get("quality", 1) if level is None else int(level), width=width, height=height,
        hdri=hdri, backdrop=backdrop, flat=settings.get("flat"), shadows=settings.get("shadows"), fine=settings.get("fine"),
        ground=settings.get("ground", True), ground_material=settings.get("ground_material"),
        ground_look=settings.get("ground_look"), skyline=settings.get("skyline"), style=settings.get("style"),
        ground_shadow=settings.get("ground_shadow", False), materials=materials, output=output,
        doc_path=str(doc) if doc else None, section_opts=settings.get("section"),
        viewport=getattr(app, "viewport", None))


LINES_NAME = "lines.png"


def lay_lines(picture: Path, layer: Path) -> bool:
    """Lay the line layer (a transparent sRGB picture the size of ``picture``) over the picture and save it in the same file. The lines
    go over the finished picture, in sRGB, as Render Studio's window puts them in a picture it saves. False when there is no layer."""
    if not layer.is_file():
        return False
    from PySide6.QtGui import QImage, QPainter
    base, top = QImage(str(picture)), QImage(str(layer))
    if base.isNull() or top.isNull():
        return False
    base = base.convertToFormat(QImage.Format_ARGB32)
    if top.size() != base.size():
        top = top.scaled(base.size())
    painter = QPainter(base)
    painter.drawImage(0, 0, top)
    painter.end()
    return base.convertToFormat(QImage.Format_RGB32).save(str(picture), quality=92)


def outline_layer(app, rs, settings: dict, camera, width: int, height: int, path: Path):
    """The outlines of the scene's style (and the rim of its section cut) as a transparent picture to lay over the render, the way
    Render Studio's own panel makes it for a picture (a map is an ordinary picture: its style's lines belong in it). None when the style
    has none, or when anything fails: a map is never lost over its lines. Must run with the scene shown as the view."""
    try:
        outlines = importlib.import_module(rs.__name__ + ".outlines")
        store = importlib.import_module(rs.__name__ + ".settings_store")
        panel = importlib.import_module(rs.__name__ + ".panel")
        style = store.style(settings.get("style"))
        scene = app.scene
        if outlines.cut_planes(scene):
            opts = settings.get("section") or {}
            style = dict(style, cut={"on": bool(opts.get("outline", True)), "color": list(opts.get("outline_color") or (0.05, 0.05, 0.05)),
                                     "width": float(opts.get("outline_width", 2.4)), "cap": bool(opts.get("cap", True)), "srgb": True,
                                     "hand": float(opts.get("outline_hand", 0.0)), "opacity": float(opts.get("outline_opacity", 1.0))})
        if not outlines.wanted(style):
            return None
        win = getattr(app, "window", None)
        doc = getattr(win, "_current_path", None)
        shim = types.SimpleNamespace(app=app, doc_path=lambda: doc)
        try:
            geom = panel.StudioPanel.line_geometry(shim, [])
        except Exception:  # noqa: BLE001 - the 3D view's own geometry
            geom = None
        return outlines.write_layer(app.viewport, camera, width, height, style, path, geom, [],
                                    through_glass=bool(style.get("through_glass", True)))
    except Exception:  # noqa: BLE001
        return None


def write_job(app, view, camera, work: Path, width: int, height: int, *, projection: str, jpeg_quality: int = 85,
              level=None, final_name: str = "pano.jpg"):
    """Export the model as the scene ``view`` shows it and write the Blender job in ``work``.
    Returns ``(job path, script path, how)`` where ``how`` is ``"studio"`` (Render Studio's look) or ``"core"`` (no Render Studio:
    IngeTrazo's plain daylight). Must run on the GUI thread: the scene is shown as ``view`` while the model is exported."""
    from core import render_blender as rb
    work.mkdir(parents=True, exist_ok=True)
    rs = find_render_studio()
    settings = studio_settings(view, app.scene)
    with rb.SceneShown(app.scene, view):
        if rs is not None:
            panel = importlib.import_module(rs.__name__ + ".panel")
            out = dict((settings or {}).get("output") or {})
            out.update(projection=projection, format="jpeg", jpeg_quality=int(jpeg_quality), transparent=False)
            if projection == "360":
                out["size"], out["height"] = "custom", height
            kw = _studio_kwargs(app, settings or {}, width, height, out, level)
            if projection == "normal" and settings:                 # a picture (the map): the style's lines are made here and laid
                outline_layer(app, rs, settings, camera, width, height, work / LINES_NAME)    # over the picture afterwards (lay_lines)
            _forget_lights(rs)
            try:
                job, script = panel.write_studio_job(
                    app.scene, camera, work, (settings or {}).get("look", "clear"), (settings or {}).get("sliders", {}), **kw)
            finally:
                _forget_lights(rs)                                  # what the 3D view shows has its own
            data = json.loads(job.read_text(encoding="utf-8"))
            block = data.setdefault("studio", {})
            outb = block.setdefault("output", {})
            outb["path"] = str(work / final_name)
            outb.setdefault("image_settings", {}).update(file_format="JPEG", quality=int(jpeg_quality), color_mode="RGB")
            job.write_text(json.dumps(data, indent=2), encoding="utf-8")
            shutil.copyfile(rb.render_script().with_name("render_passes.py"), work / "render_passes.py")
            return job, script, "studio"
        job = rb.write_job(app.scene, camera, work, engine="cycles", quality=0 if level is None else int(level),
                           width=width, height=height, ground=True, ambience="day",
                           section=rb.section_cuts(app.scene))
    data = json.loads(job.read_text(encoding="utf-8"))
    data["visita"] = {"projection": projection, "output": str(work / final_name), "jpeg_quality": int(jpeg_quality)}
    job.write_text(json.dumps(data, indent=2), encoding="utf-8")
    script = work / "pano_bpy.py"
    shutil.copyfile(HERE / "pano_bpy.py", script)
    shutil.copyfile(rb.render_script(), work / "render_scene.py")
    shutil.copyfile(rb.render_script().with_name("render_passes.py"), work / "render_passes.py")
    return job, script, "core"


def argv_for(found, script: Path, job: Path) -> list:
    return [*found.command, "-b", "--factory-startup", "--python", str(script), "--", str(job)]


# ---- Running Blender ---------------------------------------------------------------------------

def _gui_thread() -> bool:
    try:
        from PySide6.QtCore import QCoreApplication, QThread
        app = QCoreApplication.instance()
        return app is not None and QThread.currentThread() == app.thread()
    except Exception:  # noqa: BLE001
        return False


def run_blender(argv, *, cancelled=None, on_line=None, timeout: float | None = None, env=None, cwd=None) -> list:
    """Run Blender and wait. Returns its output lines. Raises :class:`Cancelled` (and kills Blender) when ``cancelled()`` turns
    true, :class:`RenderError` on a failed exit or ``timeout``. On the GUI thread the events are pumped while waiting, so the
    window stays alive; on any other thread it only sleeps."""
    from core import render_blender as rb
    pump = None
    if _gui_thread():
        from PySide6.QtWidgets import QApplication
        pump = QApplication.processEvents
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env or rb.clean_env(), cwd=cwd,
                            creationflags=flags, text=True, encoding="utf-8", errors="replace")
    q: queue.Queue = queue.Queue()

    def reader():
        for line in proc.stdout:
            q.put(line.rstrip("\r\n"))
        q.put(None)

    threading.Thread(target=reader, daemon=True).start()
    lines: list = []
    t0 = time.monotonic()
    done = False
    try:
        while not done:
            try:
                line = q.get(timeout=0.05)
            except queue.Empty:
                line = ""
            if line is None:
                done = True
            elif line:
                lines.append(line)
                if on_line is not None:
                    on_line(line)
            if pump is not None:
                pump()
            if cancelled is not None and cancelled():
                raise Cancelled()
            if timeout is not None and time.monotonic() - t0 > timeout:
                raise RenderError(f"Blender did not finish in {timeout:.0f} s")
        code = proc.wait()
    except BaseException:
        if proc.poll() is None:
            proc.kill()
        raise
    if code != 0:
        raise RenderError(f"Blender exited with {code}: " + " | ".join(lines[-6:]))
    return lines


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def key_of(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(repr(p).encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()[:32]


def find_blender(app=None):
    """The Blender to render with: the one chosen in IngeTrazo's settings, else the usual places."""
    from core import render_blender as rb
    saved = None
    try:
        from PySide6.QtCore import QSettings
        saved = QSettings().value(rb.SETTINGS_KEY, "") or None
    except Exception:  # noqa: BLE001
        pass
    return rb.find_blender(saved)


def work_dir(tag: str) -> Path:
    """A fresh working folder under IngeTrazo's render cache (``VISITA_WORK_DIR`` moves it: the tests do)."""
    from core import render_blender as rb
    base = Path(os.environ["VISITA_WORK_DIR"]) if os.environ.get("VISITA_WORK_DIR") else rb.work_base().parent / "visita-virtual"
    p = base / f"{time.strftime('%Y%m%d-%H%M%S')}-{tag}-{os.getpid()}-{uuid.uuid4().hex[:6]}"
    p.mkdir(parents=True, exist_ok=True)
    return p
