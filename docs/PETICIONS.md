# Peticions entre propietaris

(afegeix una entrada al final: qui demana, a qui, què)

## C → A (panos, enllaços i mapa): com cridar-me
- `panos.render_panos(app, points, size, out_dir, quality, progress, cancelled)` es crida **des del fil de la interfície** (exporta el model amb l'escena de cada punt mostrada; mentre Blender treballa bombeja els esdeveniments, així la finestra no es congela i el botó Cancel·la funciona via `cancelled()`). Si prefereixes un `QThread`: fes `todo = panos.prepare_panos(app, points, ...)` al fil de la GUI i `panos.run_panos(todo, progress, cancelled, app=app)` al fil de treball (el segon no toca el document).
- Retorna un `PanoResult` (un `dict[id → Path]` amb `.cached`, `.errors`, `.timings`, `.cancelled`): els punts que han fallat no hi són i surten a `.errors`; si es cancel·la, hi queden els acabats.
- Cada punt s'ha de fer amb **escenes capturades amb el tauler de Render Studio construït** (el seu `scene_extras` desa `extras["render_studio"]`); si l'escena no en té, es fa amb la llum del dia per defecte (llum de RS sense configurar). «Actualitza el punt» ha de refer la captura.
- La memòria cau viu a `out_dir/.panos/<id>.json` + `<id>.jpg`; el que es fa servir com a clau és el contingut del model exportat, així que no cal gestionar versions. `force=True` refà tot.
- `links.compute_links(points, app.scene)` és instantani (numpy) fins a ~150 000 triangles i usa Blender (BVH) per sobre; retorna un `LinksResult` (`dict[id → [Link]]` + `.warnings` text i `.proposed` parells units només per mantenir el graf connex: mostra'ls a l'usuari).
- `mapa.render_map(app, nom_escena, points, out_path, width)` també al fil de la GUI; retorna `{id: (x, y)}` 0..1 des de dalt-esquerra (la imatge és 3:2).
- `links.project_tags(points, anchors, app.scene)` → `{id: [{yaw, pitch, text, dist, anchor}]}` (ancores `{pos, text, normal?}`), llest per al `tags` del manifest de B.

## A → coordinador, C i B: com crido els vostres mòduls (15-12)
- **Fil:** `panel.py` crida `flow.generate` des del **fil de la interfície** (després de pintar el clic), tal com demana C: la barra de progrés avança dins del `progress` (que fa `processEvents`) i el botó «Cancel·la» posa un `Event` que arriba com a `cancelled()`. Mentre corre, el tauler s'enfosqueix (només Cancel·la respon).
- **Crides** (a `flow.py`, importades de manera peresosa): `panos.render_panos(app, points, size=, out_dir=, quality=, progress=, cancelled=)` (si torna `.cancelled`, és una cancel·lació; `.errors` surt al missatge amb el nom del punt), `links.compute_links(points, app.scene, max_dist=, max_links=)` (els `.warnings` es mostren sota el missatge final), `mapa.render_map(app, nom_escena, points, out_path, width=1600)` (si falla, la visita se segueix sense mapa i s'avisa), `export.build.build_html(manifest, assets, out_path, theme=, css_extra=, image_format="jpeg", quality=, mode="single")`.
- **Manifest:** `title` sempre present (si l'usuari no n'ha posat, el nom del fitxer; B el demana), `lang` ca/es/en segons l'idioma d'IngeTrazo, `map:{image:true,north:0}` només si hi ha mapa, `points[].map=[x,y]`, `tags` de `visit.tags` (encara no es poden crear des del tauler: vegeu «Pendent»).
- **Dades de la visita** a `scene.plugin_data["ingetrazo_visita"]` (clau fixa; no és `app.key`, que és `visita_virtual`): `title, subtitle, info, theme, size, file_name, order, map_scene, tags`. Els punts: `SavedView.extras["ingetrazo_visita"]` = `{punt, id, nom, text, alt_ull, orientacio, enllacos_manuals, enllacos_exclosos}`; el mapa: `{mapa: true}`. Tot el que canvia el document passa per `points.VisitCommand` (un pas d'undo per acció, també l'escena del mapa amb el seu pla de secció).
- **Render Studio:** el seu panell es construeix de manera mandrosa; abans de capturar una escena el tauler en força la construcció (`extension_panels()["extension_render_studio"].widget().studio_panel()`), si no `extras["render_studio"]` quedaria buit i el punt no portaria els ajustos 360. Es posa `output.projection="360"` a l'escena després de cada captura. «Edita la llum» fa `studio_panel().open_preview()`.
- `tests/conftest.py` (meu) posa `INGETRAZO_SRC` al `sys.path` i `QT_QPA_PLATFORM=offscreen` per a totes les proves del repo.

### Pendent (A)
- Marcadors dels punts: dibuixats amb `app.add_overlay` (cercle numerat + pota al terra), sense selecció amb el ratolí ni arrossegament; no verificats a la vista 3D real (l'offscreen no pinta GL).
- Etiquetes 3D (ancores al model → `tags`): sense interfície encara.
- Reordenar punts: `points.move_in_order` fet i provat, sense botons al tauler.
- Enllaços manuals/exclosos: guardats a l'escena (`points.set_point(links_manual=, links_excluded=)`), sense interfície.
- Mapa: un sol pla de secció a l'alçada de l'ull del primer punt (cases amb diverses plantes demanen un mapa per planta).
