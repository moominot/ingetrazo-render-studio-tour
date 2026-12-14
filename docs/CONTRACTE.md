# Contracte entre mòduls (14-12-2026)

Tres propietaris, fitxers separats. No toquis fitxers d'un altre propietari; si necessites un canvi, descriu-lo a `docs/PETICIONS.md` (afegeix una entrada al final, no en reescriguis cap).

| Propietari | Fitxers |
|---|---|
| **A · interfície i dades** | `visita_virtual/__init__.py`, `model.py`, `points.py`, `panel.py`, `tool.py`, `ui.py`, `settings.py`, `texts.py`, `icons.py`, `wheel_guard.py`, `tests/test_points*.py`, `tests/test_panel*.py` |
| **B · exportador i visor** | `visita_virtual/export/**` (`build.py`, `templates/**`), `tests/test_export*.py`, `docs/FORMAT.md` |
| **C · panos, enllaços i mapa** | `visita_virtual/panos.py`, `links.py`, `mapa.py`, `blender/**`, `tests/test_panos*.py`, `tests/test_links*.py`, `tests/test_mapa*.py` |

## Dades (`model.py`, de A; ja escrit com a esquelet)
`Point(id, name, text, eye=(x,y,z) en metres, scene_name, links_manual=[ids], links_excluded=[ids])` i `Link(to, yaw, pitch, dist)` (graus, yaw 0 = +Y del model, creix en sentit horari vist des de dalt; mateixa convenció que el prototip). `Visit(title, subtitle, info, theme, points, map_scene, tags)`.
Els punts viuen com a **escenes** (SavedView) a la carpeta «Visita virtual»; dades pròpies a `SavedView.extras["ingetrazo_visita"]`; dades de tota la visita a `scene.plugin_data["ingetrazo_visita"]` (vegeu `docs/DISSENY.md` §3.1).

## API que A consumeix de C
- `panos.render_panos(app, points, size=2048, out_dir, quality=85, progress=None, cancelled=None) -> dict[str, Path]` : un JPEG equirectangular 2:1 per punt (clau = `point.id`), via `core.render_blender` (Cycles) amb els ajustos de Render Studio de l'escena del punt; memòria cau per hash (model, ajustos, posició, mida): només refà els canviats. `progress(i, n, text)`. Sense bloquejar la interfície (fil o procés). 
- `links.compute_links(points, scene_geometry_or_blend, max_dist=12.0, max_links=4) -> dict[str, list[Link]]` per visibilitat (rajos), respectant `links_manual`/`links_excluded`.
- `mapa.render_map(app, map_scene_name, points, out_path, width=1600) -> dict[str, tuple[float,float]]` (coordenades normalitzades 0..1 de cada punt sobre la imatge, projecció de la càmera de l'escena del mapa).

## API que A consumeix de B
- `export.build.build_html(manifest: dict, assets: dict[str, Path], out_path: Path, theme="clar"|"fosc"|"custom", css_extra: Path|None=None, image_format="jpeg", quality=85, mode="single"|"folder") -> Path`
- `manifest` (JSON, definit a `docs/FORMAT.md`): parteix del `tour.json` del prototip (`title, subtitle, info, north, points[{id,name,text,map,links[{to,yaw,pitch,dist}],tags[{yaw,pitch,text}]}]`) i hi afegeix `map:{image:true}`, `lang`. `assets` = `{point_id: pano.jpg, "__map": mapa.jpg}`.
- B no depèn d'IngeTrazo ni de Blender: Python estàndard + els fitxers. Ha de ser provable sol.

## Etiquetes 3D → yaw/pitch
`tags` del manifest ja són angles per punt (yaw/pitch). Passar d'ancores 3D a angles ho fa C (`links.project_tags(points, anchors)`), amb visibilitat per raig.
