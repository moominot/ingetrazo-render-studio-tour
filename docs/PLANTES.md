# Zones, mapes i punts — pla (15-12-2026; zones i arbre: 16-12-2026)

> **Vocabulari:** a la interfície (ca/es/en) les «plantes» es diuen **zones**. Al format (`floors`, `floor`), al manifest i al codi intern es manté `floor`. On aquest document diu «planta», llegiu «zona».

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

## 5. Tauler (arbre de zones, 16-12)

Una sola targeta **Zones** amb un **arbre** (`zone_tree.py`): cada zona és una fila de primer nivell (xip de color, nom en negreta) i els seus punts pengen de la zona. Una zona implícita **«Sense zona»** hi surt només quan hi ha punts orfes (no es pot reanomenar, treure ni arrossegar; sí que s'hi pot deixar un punt i té botó de mapa: el mapa de la visita sense zones).

- **Columna del mapa** (la de la dreta). A una **zona** és el botó de mapa: obre un menú (mostra el mapa, «fes un mapa isomètric» tallat a l'alçada d'ull dels punts de la zona, «fes servir una escena» existent, mapa amb tots els punts / només els de la zona, deixa de ser mapa); fer o triar un mapa també el mostra al 3D. A un **punt** és la icona de mapa **encesa o apagada**: diu si surt al mapa de **la zona amb què es treballa** (la seleccionada, o la del punt triat). Els punts de la pròpia zona surten per defecte; un clic en la icona d'un punt d'una altra zona l'encén (isomètrica translúcida amb tots, una secció…). És `toggle_map_point` i les dades de sempre (`punts` de l'escena de mapa): un clic, un pas d'undo, sense canviar la selecció. Un punt que entra en una zona surt als mapes d'aquella zona que llisten els punts un a un.
- **Etiquetes dins l'arbre:** cada punt té com a fills les etiquetes que el veuen (`SeenIndex`, en segon pla); files de tipus `label` amb id `punt|etiqueta`, i el grup `unseen` per a les que cap punt veu. La columna de la dreta d'una etiqueta és l'ull (`MAP_STATE` `show`/`hide`; camp `visible` de l'etiqueta, només es desa quan és `false`; `labels.set_visible` = un pas d'undo; `flow` i el 3D només fan servir `labels.visible_labels`). No es poden arrossegar.
- **Botons** sota l'arbre (només icones, amb quadre d'ajuda): fila gran (nova zona, nou punt, nova etiqueta) i fila petita (actualitza el punt, només visible amb un punt seleccionat; edita, vés-hi, marcadors al 3D, elimina). «Edita» i el doble clic obren el modal que toca (`PointDialog`, `ZoneDialog`; l'etiqueta, la finestra única `LabelWindow`). Menú del mapa: «Fes servir una escena» llista tot el que no és un punt; «Manual…» obre `MapPointsDialog` (un sol pas d'undo). Peu: només *Vista prèvia* (`CentredButton` de 42 px com Render Studio; obre la vista prèvia de Render Studio, des de l'ull del punt si n'hi ha un de seleccionat o des de la vista 3D si no; mai genera la visita). Amb l'API d'amfitrió de Render Studio (`host_api_version >= 1`, RS 0.33.0) la finestra és la mateixa amb els botons estàndard amagats i «Desa els ajustos del punt» (`panel.save_point_settings` → `points.update_point_from_host`: càmera de la finestra només si `camera_changed`, ajustos de `ctx.settings()`, un `VisitCommand`, torna `False` si falla); el punt s'aplica a la càmera d'una vegada abans d'obrir (un lliscament es capturaria a mig camí i la finestra naixeria «amb canvis»); `_leave_session` fa la pregunta en canviar de punt. Sense l'API, camí antic + «Actualitza el punt» i *Genera*. Targeta Exporta compacta: el subtítol i el text són a `VisitDialog`; el botó «i» obre `InfoDialog` (https per a giroscopi/Cardboard/VR).
- **Edita** (o doble clic en un punt) obre un **modal** amb tot el que abans eren camps escampats: nom, zona (desplegable), alçada d'ull, text, llista d'enllaços des del punt (clic: Automàtic → Sempre → Mai) i portes (ajust de tota la visita). Res no canvia fins a «D'acord», i llavors és **un sol pas d'undo** (`points.edit_point`). La zona té el seu modal (nom i color; `points.edit_floor`); el nom també s'edita en tros amb doble clic.
- **Arrossegar i deixar anar** (substitueix amunt/avall; Alt+Amunt/Avall continuen movent la selecció): un punt dins la seva zona, a una altra zona (en canvia la zona i en mou l'escena a la carpeta de la zona nova) o a «Sense zona»; una zona sencera (canvia l'ordre de zones i, per tant, de punts, de mapes, de pestanyes a l'HTML i del manifest). Cada drop és **un pas d'undo** (`points.move_point`, `points.move_floor`). L'arbre **mai no mou files per si sol**: el drop només diu «aquest node, a aquella zona, en aquest lloc»; el tauler canvia el document i torna a mostrar l'arbre des d'ell (`ZoneTree.moved`), de manera que no hi ha dades ressincronitzades ni files que desapareguin. La mateixa regla (`ZoneTree.drop_target`) decideix on cau i dibuixa la ratlla que ho diu.
- **Etiquetes:** `labels_panel.py` ja no és una targeta: és el controlador de l'eina, del recompte i dels marcadors (`panel.labels`); la llista és a l'arbre i l'edició a `LabelWindow` (`label_editor.py`).

## 6. Modal

La X i Esc **amaguen** el modal (la feina continua; el tauler té barra + missatge amb percentatge i estimació; clicar-hi el torna a mostrar). Botons «Amaga» i «Cancel·la» (confirma si fa més d'un minut).

Edició durant l'exportació: el model s'exporta al fil de la interfície (amb `processEvents`), així que una edició seria una cursa. No es pot deshabilitar «el document» sense bloquejar el tauler, però sí el que l'edita: mentre dura el flux es **desactiven la vista 3D (giny central), la barra de menús i les barres d'eines** de la finestra (el tauler continua actiu per a Cancel i el progrés). Límit: les altres pestanyes del tauler d'IngeTrazo (escenes, materials…) segueixen actives; per això el text del modal avisa «no toquis el model mentrestant».
