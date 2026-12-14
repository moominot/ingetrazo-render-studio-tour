# Panos, enllaços i mapa (fil C) — 15-12-2026

Fitxers: `visita_virtual/panos.py`, `links.py`, `mapa.py`, `blender/` (`jobs.py` Python; `pano_bpy.py`, `links_bpy.py` els executa Blender).
Proves: `tests/test_panos.py`, `test_links.py`, `test_mapa.py` (+ `tests/house_model.py`, la casa de prova) i `tests/isolated/` (la prova dins d'IngeTrazo).

## 1. Pregunta oberta del disseny: «el lot de Render Studio accepta escenes amb projecció 360 2:1?»

**Resposta: no cal tocar Render Studio.** Es fa per la via directa pel nucli, sense el lot ni el tauler:

1. **El lot (`bulk_render.py`) no serveix tal qual.** Pilota el tauler (`panel.render(save_to=…)`), amb la finestra de previsualització, la mida/format/projecció de la pestanya *Sortida* (una sola per a tot el document) i un `QTimer` entre escenes. Per tenir panos hauríem de deixar la pestanya Sortida en «360°» i, aleshores, tots els renders normals de l'usuari sortirien 2:1. A més, no és cridable sense interfície ni cancel·lable per punt.
2. **El que sí que és reutilitzable és `render_studio.panel.write_studio_job(...)`**: una funció de mòdul, sense `self`, que fa `core.render_blender.write_job` i hi afegeix el bloc `studio` (look, cel, HDRI, ombres, estil, materials, secció…) i copia `studio_scene.py`. `studio_scene.py` ja sap la projecció: si `job["studio"]["output"]["projection"] == "360"` crida `set_panorama(scene, "360")` (càmera `PANO/EQUIRECTANGULAR` de −180°..180° × −90°..90°, a la posició de la càmera del job, sense DOF). Només cal passar-li la mateixa llista d'arguments que el tauler (`panel._render_job`) construeix **a partir de la configuració desada a l'escena** (`SavedView.extras["render_studio"]`, netejada amb `settings_store.clean`), amb `output.projection = "360"`. `blender/jobs.py:_studio_kwargs` fa aquesta traducció (mateixa que `panel.settings_dict` al revés: `hdri.brightness` → `strength = 2**brightness`, etc.).
3. **Mostrar l'escena sense moure la vista.** `core.render_blender.SceneShown(scene, view)` (el mateix que fa servir el nucli per renderitzar escenes en sèrie) aplica capes, estil, secció, ombres i objectes amagats de l'escena del punt i després ho deixa tot com estava; la càmera és una `OrbitCamera` pròpia amb l'ull = `Point.eye`, mirant cap a +Y. La vista 3D de l'usuari no es mou ni es toca el tauler de Render Studio.
4. **Cal que Render Studio estigui carregat** (és així: ve de sèrie; es troba com `sys.modules["ingetrazo_plugin_render_studio"]`). Si no hi és, un camí degradat només amb el nucli (`write_job` + `pano_bpy.py`, que executa el `render_scene.py` del nucli girant la càmera a equirectangular just abans del render): geometria correcta però llum plana de dia (un interior tancat surt fosc). Provat (`test_without_render_studio_the_core_makes_it`).
5. **Dependència real:** la signatura de `write_studio_job` (provada amb Render Studio 0.30.2 —el de sèrie— i 0.31.1). Si canvia, el test d'integració ho dirà. Petició opcional a Render Studio (no urgent, no feta): exposar una funció pública `job_from_settings(scene, camera, work, settings, …)` que faci la traducció de `_studio_kwargs`, per no duplicar-la.

Condició per a l'altra banda (A): `extras["render_studio"]` només s'omple si el tauler de Render Studio està construït quan es captura l'escena (el seu hook de `scene_extras` es registra en construir-lo; és mandrós). Sense això el pano surt amb els ajustos per defecte de RS («clear», qualitat mitjana).

## 2. API (resum; el detall, a les docstrings)

```python
panos.render_panos(app, points, size=2048, out_dir, quality=85, progress=None, cancelled=None, level=None, force=False) -> PanoResult
panos.prepare_panos(...)  -> list[PanoJob]     # fil de la GUI: mostra l'escena, exporta el model, escriu la feina
panos.run_panos(jobs, progress, cancelled, app=app) -> PanoResult   # qualsevol fil: només executa Blender
links.compute_links(points, scene_geometry_or_blend, max_dist=12.0, max_links=4) -> LinksResult   # dict[id -> [Link]] + .warnings + .proposed
links.project_tags(points, anchors, scene_geometry_or_blend=None, max_dist=None) -> {id: [{yaw, pitch, text, dist, anchor}]}
mapa.render_map(app, map_scene_name, points, out_path, width=1600) -> {id: (x, y)}   # 0..1 des de dalt-esquerra, imatge 3:2
mapa.project_points(camera, points, z=None) -> {id: (x, y)}                           # només la projecció (sense Blender)
```

Convenció d'angles (la del contracte): graus, **yaw 0 = +Y del model, creix en sentit horari vist des de dalt**; pitch 0 = horitzó, + cap amunt. El centre de l'equirectangular és +Y, la columna 0/W és yaw ±180°: `yaw = (x/W − 0.5)·360`. Comprovat amb la taula vermella de la casa de prova (`test_three_panos_with_render_studio`, ±6°).

### Panos
- JPEG 2:1 (`size` × `size/2`), Cycles, qualitat JPEG 85 per defecte, **2048 per defecte**, 4096 opcional. `quality` és la del JPEG; les mostres de Cycles surten de la qualitat de Render Studio de l'escena (esborrany 32 / mitjana 128 / alta 512), o de `level=0|1|2` per forçar-la (p. ex. `level=0` i `size=1024` per a la «vista prèvia» ràpida).
- **No bloqueja la interfície:** Blender és un procés extern; `render_panos` es crida des del fil de la GUI (cal per exportar el model amb l'escena mostrada) i mentre espera bombeja els esdeveniments (provat dins d'IngeTrazo: 376 de 511 «ticks» d'un temporitzador de 50 ms durant 25 s de render; la finestra respon i `cancelled()` funciona). Variant per a `QThread`: `prepare_panos` (GUI) + `run_panos` (fil).
- **Progrés** `progress(i, n, text)` per punt (1-based) i, dins del punt, un `Nom 37 %` (llegit de la sortida de Cycles) com a màxim cada 0,5 s; acaba amb `(n, n, "done")`.
- **Cancel·lar:** `cancelled()` es consulta cada 50 ms; mata Blender, esborra la feina a mig fer i deixa els panos ja acabats. Un punt que falla (escena no trobada, Blender que peta) no atura els altres: surt a `result.errors`.
- **Memòria cau:** clau = `hash(bytes del model exportat per a l'escena del punt, ajustos de RS de l'escena, ull (mm), mida, qualitat, versió del procediment)`, desada a `out_dir/.panos/<id>.json` al costat de `<id>.jpg`. Només es refan els punts que canvien (provat: moure l'ull d'un punt → només aquell; un altre «look» a una escena → només aquella; tocar el model → tots; una altra mida → tots; `force=True` → tots). Dues capes: (1) **ràpida**, en memòria: si `scene.content_version`, l'escena del punt i els ajustos són els de l'última vegada no s'exporta res (0,02 s per als 3 punts); (2) **exacta**: s'exporta el model i es compara el seu hash (la sessió nova, o una edició que no ha tocat la versió). Les ediciones normals passen per ordres que pugen la versió. **No entren al hash:** els fitxers externs (HDRI, textures) si canvien *sense* canviar de ruta (`force=True`).

### Enllaços (`links.py`)
Decisió: **numpy per defecte, Blender (BVH) per a models grans**, la mateixa lògica de graf per a tots dos.
- *Per què no només Blender dins l'execució d'un pano* (com deia el disseny): obligaria a esperar els panos per tenir enllaços, a exportar un GLB quan no hi ha panos per fer, i el resultat no es podria provar sense Blender. *Per què no només numpy:* a 600 000 triangles i 30 punts costa ~20 s (mesurat) i creix lineal amb el model; el BVH de Blender no depèn gairebé de la mida.
- **numpy** (Möller–Trumbore amb tall per capsa de cada raig): 3 300 triangles × 30 punts (2 610 rajos) = 0,19 s; 30 000 → 1,0 s; 150 000 → 4,7 s; 600 000 → 20 s. Per sobre de 150 000 triangles (`NUMPY_MAX_TRIS`) —o si es dona un `.glb`/`.blend`— s'exporta/llegeix el model i es llancen els rajos amb `mathutils.bvhtree` en una sola execució de Blender (~1,4 s a la casa de prova, dominat per l'arrencada). Els dos backends donen **el mateix resultat** (`test_blender_backend_matches_numpy`).
- Regles: parell a→b si `dist ≤ max_dist` i, de 3 rajos (alçada d'ull −0,5 / 0 / +0,5 m), **≥ 2 lliures** (un cop que toca a menys de 5 cm de l'objectiu no compta). Després, per cada punt: es treuen els **redundants** (un més lluny a < 25° d'un més proper ja triat; *abans* de limitar, no després, perquè el límit no gasti places en redundants), es queden els `max_links` més propers, s'afegeixen els **manuals** (`links_manual`, encara que no es vegin: escales, pisos) i es respecten els **exclosos** (`links_excluded`, de cada punt: direccionals). Els enllaços es fan **d'anada i tornada** (llevat que l'altre extrem l'hagi exclòs). Si el graf queda en trossos s'uneix **el parell més proper entre trossos** i s'avisa (`result.proposed` + `result.warnings`); si els exclosos deixen un punt inabastable des del primer, també s'avisa.
- Casa de prova: A↔B (yaw ±90°, porta de 1,2 m), A↔C (yaw 0/180°, porta), B i C no s'enllacen (parets). Una llinda baixada a 1,2 m talla el pas (només 1 de 3 rajos lliures).

### Etiquetes (`project_tags`)
Ancores 3D `{pos, text, normal?}` → yaw/pitch des de cada punt on es veuen: raig des de l'ull fins a l'ancora (la superfície on s'ha clicat s'accepta fins a 5 cm), i, si l'ancora té `normal`, que la cara miri cap a l'ull (un tros de paret vist des de l'altra banda no surt). `max_dist` limita fins on es mostra una etiqueta. Sense geometria, totes les ancores en rang compten com a vistes. Sortida llesta per al `tags` del manifest.

### Mapa (`mapa.py`)
Es renderitza l'escena del mapa (càmera isomètrica/paral·lela + secció + ajustos de RS de **aquella** escena, projecció normal 3:2) amb el mateix camí que els panos, i les coordenades surten de la **càmera de l'escena** (`projection_matrix · view_matrix` d'`OrbitCamera`, la del visor 3D), com diu el disseny §3.5, de manera que es pot refer el mapa sense refer panos. Per defecte es projecta l'ull (alçada d'ull = el pla de la secció); `z=` el canvia (marcador a terra). Verificat **numèricament**: marcadors magenta plans sota l'ull de cada punt a la casa de prova; el centroide de cada marcador a la imatge cau a < 6 px del punt projectat (a 1200 px d'ample) (`test_render_map_and_points_land_on_their_markers`). La secció s'aplica amb el cap del programa dins IngeTrazo (el viewport real dona els capçals; als tests sense viewport RS fa servir el seu fallback).

## 3. Temps (mesurats, inclouen l'arrencada de Blender, ~2–3 s)

Casa de prova (3 sales, 150 cares, CPU, Blender 5.3), dins una instància aïllada d'IngeTrazo, Render Studio 0.30.2 (el de sèrie), look «clear»:

| Què | Temps |
|---|---|
| 3 panos 2048×1024, esborrany (32 mostres + denoise) | **25,5 s** en total (9,0 / 8,2 / 8,3 s per punt) |
| 1 pano 2048×1024, qualitat mitjana (128 mostres) | 11,4 s |
| 1 pano 4096×2048, esborrany | 22,3 s |
| 1 pano 4096×2048, qualitat mitjana | 34,8 s |
| Segona crida sense canvis (3 punts) | 0,02 s |
| Enllaços (numpy, 3 punts, escena viva) | < 1 ms |
| Mapa 1600 px | 6,5 s |
| Prova sense instància (Python del sistema, 512 px, esborrany) | 3–4 s per pano |

**Això NO és el temps d'un model real:** el temps de Cycles creix amb la complexitat (textures, llums, vidres) i l'exportació del model (`write_job`, al fil de la GUI) amb les cares: a un model de 588 000 cares va costar 33 s i 4 GB només exportar-lo (nota del 20-11), **per punt**, perquè cada escena pot mostrar coses diferents. Estimació (no mesura): un pano 2048 d'un habitatge real, 1–3 min en CPU; 4096, 3–10 min. Pendent de mesurar amb un model real.

## 4. Proves i com es llancen

```powershell
$env:INGETRAZO_SRC='C:\Users\tonil\Documents\IngeTrazo\ingetrazo-src'; $env:QT_QPA_PLATFORM='offscreen'
C:\Users\tonil\AppData\Local\Python\bin\python -m pytest tests/test_links.py tests/test_mapa.py tests/test_panos.py -q    # ~1 min, 27 proves
```
- `VISITA_WORK_DIR` mou la carpeta de feina (per defecte la memòria cau de renders d'IngeTrazo: `…\cache\IngeTrazo\visita-virtual`; s'esborra en acabar).
- Les proves de Blender salten si no es troba; les de Render Studio salten si no es troba (`RENDER_STUDIO_SRC`, per defecte el repo germà).
- **Dins d'IngeTrazo, instància aïllada:** `python tests/isolated/launch.py tests/isolated/run_in_ingetrazo.py <carpeta d'scratchpad>`: crea `APPDATA/LOCALAPPDATA` propis, arrenca `ingetrazo.exe --new-window` offscreen amb un plugin d'un fitxer que fa `exec()` de l'script (que fa tot el flux amb l'`app` real i el Render Studio de sèrie) i escriu `summary.txt`; esborra el resum vell abans, i mata només el procés que ha arrencat. No toca el programa ni els documents de l'usuari.

## 5. Què no s'ha provat / límits

- Cap model real ni amb textures; cap GPU (Cycles CPU: l'«Auto» de RS es resol a EEVEE si no hi ha GPU, però els panos **sempre** forcen Cycles).
- Només Blender 5.3. EEVEE no pot fer panoràmiques.
- El camí «sense Render Studio» surt fosc als interiors tancats (només llum de dia del nucli).
- L'escena d'un punt amb capes/objectes amagats funciona via `SceneShown`, però no s'ha provat amb una escena que amagui objectes (només capes per defecte).
- Els fitxers externs (HDRI) no entren a la clau de memòria cau si canvien de contingut sense canviar de ruta.
- `prepare_panos` exporta el model al fil de la GUI: a un model enorme congela la finestra uns segons *per punt*; el fil de la interfície només s'allibera mentre Blender renderitza. Millora possible: un únic export per a escenes que només canvien la càmera (no fet: cal que RS accepti reutilitzar el GLB per escena).
- Els enllaços entre plantes (escala) no es troben sols si no hi ha visibilitat: cal afegir-los a mà (`links_manual`).
- WebXR, giroscopi i visor: fora de l'abast d'aquest fil (B).
