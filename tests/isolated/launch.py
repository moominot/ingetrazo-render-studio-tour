# SPDX-License-Identifier: GPL-3.0-or-later
"""Run a script inside an ISOLATED IngeTrazo (never the user's running program): own APPDATA / LOCALAPPDATA, offscreen Qt, a
one-file probe plugin that exec()s the script, the process killed at the end. The old summary is deleted first.

    python launch.py <script.py> <scratch dir> [timeout seconds]

Environment: INGETRAZO_EXE (default C:\\Program Files\\IngeTrazo\\ingetrazo.exe), INGETRAZO_SRC (for the visita_virtual import path).
Prints the summary. Exit code 0 when it says DONE."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    script, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 900.0
    exe = os.environ.get("INGETRAZO_EXE", r"C:\Program Files\IngeTrazo\ingetrazo.exe")
    iso = scratch / "iso"
    plugins = iso / "Roaming" / "ingetrazo" / "plugins"
    plugins.mkdir(parents=True, exist_ok=True)
    (iso / "Local").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(__file__).with_name("probe_plugin.py"), plugins / "visita_probe.py")
    summary = scratch / "summary.txt"
    summary.unlink(missing_ok=True)                       # a stale DONE has misled before
    env = dict(os.environ, APPDATA=str(iso / "Roaming"), LOCALAPPDATA=str(iso / "Local"), QT_QPA_PLATFORM="offscreen",
               VISITA_PROBE_SCRIPT=str(script), VISITA_PROBE_SUMMARY=str(summary), VISITA_WORK_DIR=str(scratch / "work"),
               VISITA_REPO=str(Path(__file__).resolve().parents[2]))
    proc = subprocess.Popen([exe, "--new-window"], env=env, stdout=open(scratch / "ingetrazo.log", "w"), stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL)
    try:
        t0 = time.time()
        while time.time() - t0 < timeout and not summary.exists() and proc.poll() is None:
            time.sleep(1.0)
        time.sleep(0.5)
    finally:
        if proc.poll() is None:
            proc.kill()                                   # only the one we started
    text = summary.read_text(encoding="utf-8") if summary.exists() else "NO SUMMARY (timeout or crash); see ingetrazo.log"
    print(text)
    return 0 if text.startswith("DONE") else 1


if __name__ == "__main__":
    sys.exit(main())
