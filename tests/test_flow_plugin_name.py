"""The extension is loaded by IngeTrazo under another package name; nothing may import it by its own name."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import importlib.util, sys
spec = importlib.util.spec_from_file_location("ingetrazo_plugin_visita_virtual", sys.argv[1] + "/visita_virtual/__init__.py",
                                              submodule_search_locations=[sys.argv[1] + "/visita_virtual"])
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)
flow = importlib.import_module(spec.name + ".flow")
assert "visita_virtual" not in sys.modules
d = flow.Deps()
for name in ("render_panos", "compute_links", "render_map", "build_html"):
    assert callable(getattr(d, name)), name
print("ok")
"""


def test_deps_resolve_under_the_plugin_package_name(tmp_path):
    out = subprocess.run([sys.executable, "-I", "-c", SCRIPT, str(ROOT)], capture_output=True, text=True, cwd=tmp_path)
    assert out.stdout.strip() == "ok", out.stderr[-1500:]
