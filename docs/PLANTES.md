# Plantes, mapes i punts — pla (15-12-2026)

Punt de partida: la primera versió de plantes (commit e59c3ba). Aquest pla recull el que es va veure en provar-la.

## 1. Idea: tres coses, tres relacions visuals

- **Planta**: una carpeta d'escenes amb **nom i color**. El color és la clau visual de tot el tauler (xip a la llista de plantes, als punts, als mapes).
- **Punt**: pertany a **una** planta (o a cap). Ordre del visit = ordre de plantes i, dins de la planta, ordre del punt.
- **Mapa**: una escena guardada qualsevol (isomètrica, secció, translúcida…). Pertany a una planta (la «seva») però **mostra els punts que se li marquen**, de qualsevol planta. Una planta pot tenir més d'un mapa.

Decisió de disseny (diferent de la proposta inicial): els mapes tenen **la seva targeta** («Mapes») en lloc de ser una fila de la planta. Com que un mapa pot mostrar punts de moltes plantes, penjar-lo d'una planta ho amagaria. La relació es veu pel color: la targeta «Plantes» diu «3 punts · 1 mapa», la targeta «Mapes» llista els mapes amb xip de la planta i, en seleccionar-ne un, una llista de punts amb casella, agrupada per planta amb els mateixos colors.

## 2. Dades al document

Escena de punt (`extras["ingetrazo_visita"]`): sense canvis (`planta`, `id`, …).

Escena de mapa: `mapa: true`, `planta` (id o «»), nou `mid` (id del mapa, `m1`, `m2`…; els antics sense `mid` fan servir l'id de la planta o `main`), nou `punts`: llista d'ids o absent, nou `tots: true`.
Punts que surten en un mapa: `tots` → tots; `punts` → aquests (els que existeixen); sinó **per defecte** els de la seva planta (mapa sense planta: tots, com abans).

`plugin_data["ingetrazo_visita"]["floors"][i]` guanya `color` (`#rrggbb`; per defecte una paleta per ordre).

`Visit` guanya `maps` (`MapDef(id, name, scene, floor, point_ids)`), `Floor.color`.

## 3. Generació

- Abans de generar, si hi ha plantes amb punts i **sense cap mapa**, el tauler en fa un per planta (`points.ensure_floor_maps`): isomètric, tallat a l'alçada mitjana dels ulls d'aquella planta, **un sol pas d'undo**, i ho diu al missatge final.
- El flux renderitza **cada mapa** amb els seus punts. El mapa que falla s'omet amb avís.
- Un visit sense plantes i amb un sol mapa genera el manifest de sempre (`map`, `__map`).

## 4. Manifest ampliat (compatible)

Es mantenen `map`, `floors`, `__map`, `__map:<idPlanta>`, `points[].map`, `points[].floor`. Nou:

```json
"floors": [{"id": "f1", "name": "Baixa", "color": "#3b82c4"}],
"maps":   [{"id": "m1", "name": "Planta baixa", "floor": "f1", "north": 0}],
"points": [{"id": "p1", "floor": "f1", "pos": {"m1": [0.3, 0.4], "m2": [0.1, 0.2]}}]
```

- `maps[i]`: asset `__map:<id>`. Amb `maps`, les plantes ja no necessiten el seu `__map:<id>`.
- `points[].pos`: posició per mapa (0..1). Un punt sense entrada per a un mapa no hi surt.
- El visor, sense `maps`, deriva els mapes dels `floors`/`map` de sempre (mateix resultat que abans).
- Visor: en anar a un punt, canvia al mapa de **la planta del punt** si el mapa actual no és d'ella (o no el conté); un clic en un punt del mapa no el canvia. Clicar la capçalera d'una planta de la llista mostra el seu primer mapa. Pestanyes = mapes, amb una ratlla del color de la planta.
- Validació nova: `maps_invalid`, `map_duplicate`, `map_floor_unknown`, `pos_invalid`, `map_unknown`; els codis antics no canvien.

## 5. Tauler

Targeta **Punts**: llista agrupada per planta (capçaleres no seleccionables, xip de color), botons amunt/avall (dins la planta; `points.move_in_order`), formulari amb **un** desplegable «Planta». Llista d'**enllaços** nova: cada fila un altre punt, icona + «Automàtic / Sempre / Mai»; clic a la fila (nom inclòs) fa el cicle Automàtic → Sempre → Mai; un pas d'undo per canvi; llegenda al quadre d'ajuda.

Targeta **Plantes**: llista (xip + nom + «N punts · M mapes»), nom editable, color (clic = següent de la paleta), Nova / Treure.
Targeta **Mapes**: llista de mapes, Fer mapa (a la planta triada) / Fes servir una altra escena / Mostra / Deixa de ser mapa, i els punts amb caselles.

## 6. Modal

La X i Esc **amaguen** el modal (la feina continua; el tauler té barra + missatge amb percentatge i estimació; clicar-hi el torna a mostrar). Botons «Amaga» i «Cancel·la» (confirma si fa més d'un minut).

Edició durant l'exportació: el model s'exporta al fil de la interfície (amb `processEvents`), així que una edició seria una cursa. No es pot deshabilitar «el document» sense bloquejar el tauler, però sí el que l'edita: mentre dura el flux es **desactiven la vista 3D (giny central), la barra de menús i les barres d'eines** de la finestra (el tauler continua actiu per a Cancel i el progrés). Límit: les altres pestanyes del tauler d'IngeTrazo (escenes, materials…) segueixen actives; per això el text del modal avisa «no toquis el model mentrestant».
