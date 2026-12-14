# Prototip: tour.json + imatges -> un sol HTML autònom (imatges en base64) amb el visor 360 embegut.
# Ús:  python crea_visita.py <carpeta sortida> [clar|fosc] [fitxer.html] [--carpeta]
import base64, json, sys, pathlib
here = pathlib.Path(__file__).parent; tpl = here / "plantilles"
out = pathlib.Path(sys.argv[1]); theme = sys.argv[2] if len(sys.argv) > 2 else "clar"
dest = out / (sys.argv[3] if len(sys.argv) > 3 else f"visita-{theme}.html")
tour = json.loads((out / "tour.json").read_text(encoding="utf-8"))
extra = out / "projecte.json"                       # informació del projecte i etiquetes (escrit per l'usuari)
if extra.exists():
    ex = json.loads(extra.read_text(encoding="utf-8")); tags = ex.pop("tags", {})
    tour.update(ex)
    for p in tour["points"]: p["tags"] = tags.get(p["id"], [])
b64 = lambda f: "data:image/jpeg;base64," + base64.b64encode((out / f).read_bytes()).decode()
panos = {p["id"]: b64(p["image"]) for p in tour["points"]}
if (out / "mapa.jpg").exists(): panos["__map"] = b64("mapa.jpg"); tour["map"] = True
html = (tpl / "visor.html").read_text(encoding="utf-8")
css = (tpl / f"tema-{theme}.css").read_text(encoding="utf-8") + (tpl / "base.css").read_text(encoding="utf-8")
for k, v in {"{{LANG}}": "ca", "{{TITLE}}": tour["title"], "{{CSS}}": css,
             "{{TOUR}}": json.dumps(tour, ensure_ascii=False), "{{PANOS}}": json.dumps(panos),
             "{{JS}}": (tpl / "visor.js").read_text(encoding="utf-8")}.items():
    html = html.replace(k, v)
dest.write_text(html, encoding="utf-8")
print(dest, round(dest.stat().st_size / 1e6, 2), "MB")
