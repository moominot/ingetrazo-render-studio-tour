# Builds the example HTMLs (clar + fosc, single file) from the folder made by genera_exemple.py.
# Usage: python construeix.py <folder with manifest.json and the images> <output folder>
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from visita_virtual.export.build import build_html

src, out = Path(sys.argv[1]), Path(sys.argv[2])
m = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
assets = {p["id"]: src / f"{p['id']}.jpg" for p in m["points"]}
assets["__map"] = src / "mapa.jpg"
for theme in ("clar", "fosc"):
    f = build_html(m, assets, out / f"visita-{theme}.html", theme=theme)
    print(f, round(f.stat().st_size / 1e6, 2), "MB")
