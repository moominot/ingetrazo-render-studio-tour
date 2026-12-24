# Visita virtual 360 per a IngeTrazo — disseny i prototip (14-12-2026)

## Decisions de l'usuari (14-12, vespre)
1. **Nom: «Visita virtual».**
2. **Lligada a la vista prèvia de Render Studio**: la il·luminació, l'entorn (cel, sol, hora), l'estil i l'exposició dels panos es defineixen amb la vista prèvia i els ajustos de Render Studio. El tauler té un botó «Defineix la llum» que obre la vista prèvia des del punt triat. Els panos es fan **cridant el nucli directament** (`core.render_blender.write_job` + `command`) amb els ajustos de Render Studio del document (el seu `studio` de la feina), perquè Render Studio ja ve de sèrie amb el programa: no cal cap API nova a Render Studio. Aquest punt s'ha revisat després: els punts són escenes (3.1), de manera que es fa servir el render per lots de Render Studio (3.3 queda substituïda per 3.1 i 3.8).
3. **Un sol HTML** (no carpeta). Format d'imatge: **JPEG** per defecte. *(WebP és un altre format d'imatge, uns 30 % més petit que el JPEG amb la mateixa qualitat, que tots els navegadors moderns llegeixen; es deixa al mode expert, només per si l'HTML pesa massa.)*
4. **VR i giroscopi**: sí (secció 3.7). L'usuari no té ulleres VR, però sí que pot provar-ho amb mòbil i unes Cardboard; cal trobar algú amb ulleres reals per a WebXR.


Estat: **estudi + prototip fora del programa**. Res instal·lat a l'IngeTrazo de l'usuari, cap repositori creat.
Prototip: aquesta carpeta (`blender_panos.py`, `crea_visita.py`, `plantilles/`, `sortida/visita-clar.html` i `visita-fosc.html`).

## 1. Recomanació en una frase

Extensió separada **«Visita»** (nom provisional) amb un tauler de tres targetes (Punts · Mapa · Exportar), que guarda els punts com a **escenes en una carpeta «Visita virtual»** amb dades pròpies a `scene_extras` (revisat el 14-12; vegeu 3.1), fa els panos 360 amb el **Blender/Cycles que Render Studio ja sap fer servir** (ja té la projecció «360° panorama», 2:1), calcula els enllaços per **visibilitat + distància** i exporta **un sol HTML** amb un **visor WebGL mínim propi** (~9 KB, sense dependències, funciona des de `file://`).

## 2. Què hi ha ja (fase A)

**Render Studio ja fa el pano.** `output.py`: `projection: "360"` (equirectangular 2:1, Cycles). `blender/studio_scene.py:set_panorama()` posa una càmera `PANO/EQUIRECTANGULAR` de −180°..180° × −90°..90° a la posició de la càmera de la vista. `bulk_render.py` ja renderitza en sèrie les escenes marcades (recorda cada escena, renderitza, restaura la vista). Falta: càmeres que no són escenes, i un nom de fitxer/dades per punt.

**On guardar dades.** El nucli ofereix tres llocs:
- `scene.plugin_data[clau]` via `app.set_document_data` (un pas d'undo, viatja al `.igz`) — és el que fa servir Render Studio (`studio_data.write`).
- `core.scene_extras` (dades per escena dins cada `SavedView`).
- Escenes pures (`SavedView`): només càmera + capes + estil + secció + ombres.

**Visor.** Valorats (llicències de memòria, **no verificades en línia**): Pannellum (MIT, ~80 KB, multiescena i hotspots, maduríssim); Photo Sphere Viewer (MIT, però arrossega three.js, >1 MB); visor propi. Tots tres topen amb el mateix: **a `file://` Chrome no deixa fer servir imatges com a textura WebGL si no són base64** (canvas «tainted»). Per això el format és una sola pàgina amb imatges en `data:` (provat al navegador del programa: funciona).

## 3. Decisions de disseny (fase B)

### 3.1 Punts: una escena per punt, en una carpeta «Visita virtual» (revisat 14-12 a proposta de l'usuari)
**Canvi respecte de la primera versió** (que proposava dada pròpia): és millor fer servir escenes, perquè així **cada punt hereta gratis tot el que una escena ja recorda** i el render per lots de Render Studio ja serveix.
- Cada punt és una **escena** a la carpeta «Visita virtual» (les carpetes d'escenes ja existeixen: `SavedView.folder`). L'escena guarda la càmera (la posició de l'ull), les capes, els objectes amagats, l'estil, les ombres/hora i, via `scene_extras`, **tots els ajustos de Render Studio**: cel/HDRI, paisatge de fons, looks, llums, exposició. Per tant **es pot canviar el cel o el paisatge a cada 360** sense res més, amb la vista prèvia de sempre.
- La carpeta evita l'embrut de la pestanya Escenes (els 10-30 punts hi queden plegats).
- Les dades pròpies del punt van a **`SavedView.extras["ingetrazo_visita"]`** (`core.scene_extras.register`, igual que fa Render Studio): `{"punt": true, "nom": "Sala 1", "text": "", "alt_ull": 1.6, "orientacio": 0, "enllacos_manuals": [], "enllacos_exclosos": []}`. Una escena marcada `punt: true` és un punt encara que l'usuari la reanomeni o la mogui de carpeta.
- L'escena del **mapa** és una escena més (iso + secció), marcada `{"mapa": true}`.
- Les dades de tota la visita (títol, subtítol, text, tema, ordre, etiquetes 3D) van a `plugin_data["ingetrazo_visita"]`.
- **Etiquetes:** ancores 3D (clic sobre el model: posició + nom del material) que es projecten en exportar sobre cada pano on són visibles (raig). Sobreviuen a moure un punt.
  - **Fet (`labels.py`, `label_tool.py`, `labels_panel.py`):** dades a `plugin_data[...]["labels"] = [{id, pos, normal, text, icon}]` (un pas d'undo per canvi, via `points.run`); l'eina fa `pick_face_any` i hi posa el nom del material (`attrs["mat"]`, amb la pintura del grup) o res; la projecció reutilitza `links.project_tags` (raig fins a l'ull amb tolerància de 5 cm, cara endarrere descartada amb la `normal`, màx. 15 m, mín. 0,4 m). A la targeta, el recompte «es veu des de N punts» el fa `labels.SeenIndex` **en segon pla i a trossos de ~10 ms** (un `QTimer`, sense fils: l'escena no es llegeix mai des d'un altre fil): primer els triangles del model, que es recullen en començar l'eina i es **guarden** (clau `scene.version`; les edicions pròpies de la targeta en diuen `adopt` i no els invaliden), després un raig per parell (etiqueta, punt), només de les etiquetes o punts que han canviat. Si el model en té més de 600 000 no es calcula al tauler (en generar sí). Abans: ~2,5 s de tauler congelat després de cada etiqueta en un model de 300 000 triangles; ara el clic és immediat (~3 ms) i cap tros passa de ~50 ms.
  - **Edició (`label_editor.py`):** **una sola finestra** (`LabelWindow`, la mateixa en fer una etiqueta —s'obre al costat del clic— i en editar-la des de l'arbre): un **diàleg modal** com els altres de l'extensió (mateix marc, mateixos botons D'acord/Cancel·la, penjat de la finestra del programa; s'obre amb `open()`, sense bucle imbricat), que es redimensiona i en recorda la mida i la posició (`QSettings`, clau `visita_virtual/label_window`; la primera vegada, al costat del clic; després, on s'ha deixat). No hi ha edició d'HTML: el text s'edita **tal com es veurà al visor** (WYSIWYG, un `QTextEdit`) amb la barra d'un editor de text, amb icones pròpies a `icons.py` (`fmt_*`): títol (h3), negreta, cursiva, subratllat, netejar format, llista de punts, llista numerada, enllaç, imatge, vídeo; l'alineació no hi és perquè el visor no pot respectar-la (no admet estils). El que es desa no canvia: text pla o una mica d'HTML (`document_to_source` el torna a escriure des del document; en carregar-ne un i sortir-ne sense tocar res no hi ha cap canvi ni pas d'undo, `_normal`). **Enganxar:** `RichEdit.insertFromMimeData` converteix l'HTML enganxat (pàgines web, processadors de text) amb `rich_text.sanitize_pasted` a la llista blanca (b/i/u, títols, llistes, enllaços segurs; `strong`→`b`, `h1-h3`→`h3`, `span` en negreta→`b`, `div`→salt de línia; estils, scripts, imatges i comentaris fora) i diu «HTML enganxat…» al tauler; un text pla que conté etiquetes (`<b>…</b>`) també es tracta com a HTML; una imatge del porta-retalls s'afegeix a l'etiqueta. D'acord (o Ctrl+Retorn) desa text, icona i imatges com **un sol pas d'undo** (`labels.set_label`); Cancel·la, Esc o la creu ho descarten.
  - **Vídeos a les etiquetes:** botó de vídeo → adreça (YouTube, Vimeo o enllaç directe https a `.mp4/.webm/.ogv`; `videos.parse` en valida l'adreça). Al text es desa com a `[video ADREÇA]` en una línia pròpia (màx. 4 per etiqueta) i a l'editor es veu com un quadret «▶ YouTube». En exportar, `rich_text.expand_videos` el converteix en `<a href=canònic data-video=tipus>`; el manifest el valida (`video_invalid`, `video_too_many`) i el visor el converteix en un reproductor només quan la persona prem «reprodueix» (llista blanca de dominis, `iframe` amb `sandbox`/`allow`/`referrerpolicy` mínims; des de `file://` només l'enllaç). Detalls i raons a `FORMAT.md`, «Vídeos enllaçats».
  - **Neteja (`rich_text.py`, sense Qt):** llista blanca `b strong i em u br p ul ol li h3 h4 a[href http/https/mailto]`, cap altre atribut; tot el que no hi és s'escapa (es veu com a text), els enllaços no segurs perden l'`href`, es tanquen les etiquetes obertes, text pla → escapat amb `<br>`. A l'exportació cada `tags[]` porta `text` (pla derivat) i, si hi ha marques o diverses línies, `html` (netejat). El visor ho torna a netejar (vegeu FORMAT.md).
  - **Imatges a les etiquetes:** `LabelForm.add_image` (botó o Ctrl+V) les escala a 480 px i les desa com a JPEG q80 (≤ 300 KB; es baixa qualitat i mida fins que hi cap). Al document, la dada de l'etiqueta només porta `images: [{id, ref, alt, w, h}]` i el text un marcador `[img id]`; els bytes (data URI) són a part, a `plugin_data["ingetrazo_visita_media"]` (`{sha1: uri}`, només creix: així cada pas d'undo no copia megabytes i l'undo sempre troba la imatge). En exportar, `flow.py` en diu `labels.with_media` i `rich_text.expand_images(…, by_ref=True)` substitueix el marcador per `<img data-img="ref" alt width height>` (sense dades: `labels.used_images` recull `{ref: data URI}` només de les imatges que algun pano fa servir i el manifest les porta una sola vegada a `images`; el visor les resol des d'aquest diccionari). `rich_text` només deixa passar `img` amb `data-img` (nom vàlid) o, per compatibilitat, `src` `data:image/jpeg|png|webp;base64` vàlid (descodifica, mira els bytes màgics i la mida) i reconstrueix l'etiqueta amb només `src`, `alt` (≤ 300, escapat) i `width`+`height` (tots dos o cap). El pes (tots els `html` projectats + el diccionari, cada imatge un cop) passa de 2 MB → avís al diàleg. Neteja d'òrfenes: `labels.prune_media` (`PruneMedia`, una `Command` pròpia que desa el que treu i ho retorna en desfer) s'executa en tancar l'eina; com que és un pas apilat al damunt, desfer un pas antic sempre troba la imatge. Les etiquetes no veuen a través de portes tancades (a diferència dels enllaços): una etiqueta darrere d'una porta tancada no surt des de l'altra banda.
  - **Botons cap a una vista:** el botó «vista» de l'editor obre el menú dels punts, per zones, i hi posa `[view ID]` en una línia pròpia (`rich_text.expand_views`). Les etiquetes informen i porten; les accions canvien el que es veu.
- **Accions (`actions.py`, `actions_panel.py`):** botons posats sobre una superfície, com les etiquetes, que canvien el panorama d'UN punt sense
  moure l'ull (llums, hora, mobiliari). Cada opció, tret de la primera (el que ja es veu), és una escena pròpia (`extras.sid`), renderitzada
  des de l'ull del punt com un punt més (`p5__s1`). Un punt pot tenir diverses accions: **no es combinen** (triar-ne una torna les altres
  al començament), però es poden **encadenar** (`when`): «Llums» només quan es mostra «Sense mobles». Al panell: branca del punt,
  amb les opcions a sota; «actualitza» desa a l'escena de l'opció el que es veu a la vista 3D.
- **Panos:** l'escena del punt porta `output.projection = "360"` i mida 2:1 en els seus ajustos de Render Studio; el render per lots (`bulk_render.py`) de la carpeta ja fa la feina, sense codi nou de render. La «Visita virtual» només ha de forçar-ho en crear/actualitzar el punt, i filtrar el lot per la carpeta.
- **Contra, i com es compensa:** (1) una escena té càmera orbital: la posició de l'ull es llegeix amb `camera.eye()`, l'orientació del pano s'ignora; (2) editar un punt = actualitzar l'escena (eina «Mou el punt aquí» del tauler); (3) si l'usuari esborra una escena, desapareix el punt (avís al tauler); (4) cal vigilar que el lot normal de Render Studio no es barregi amb els panos (el filtre per carpeta ho evita).

### 3.2 Flux a la interfície (sense finestra pròpia)
Tauler a la safata, estil de la GUIA (targetes, peu 2×2, missatges sota). Tres targetes:
1. **Punts** — botó «Afegeix punt» (eina: clic al terra → punt a alçada d'ull; arrossegable), llista amb nom, alçada, «Mira» (la vista 3D salta al punt), «Elimina». Marcadors al viewport.
2. **Mapa** — tria l'escena del mapa (o «Crea-la»: iso + secció a l'alçada d'ull) i previsualitza amb els punts clicables.
3. **Exportar** — tema (clar/fosc/CSS propi), resolució (2048/4096), format (JPEG/WebP), títol i text del projecte. Peu: **Vista prèvia** (HTML amb panos de baixa resolució, ràpid) i **Genera** (panos finals + HTML).
Mode expert: distància màxima d'enllaç, nombre màxim d'enllaços, mostres, plantilla CSS, ordre de punts.

### 3.3 Panos
Per punt: càmera a `pos + alt_ull`, orientació 0 = nord del model (+Y), 2:1, Cycles. Reutilitza el pipeline de Render Studio (la mateixa feina amb `studio.output.projection="360"`). Dues vies, a decidir amb l'usuari: **(a)** demanar a Render Studio una petita API `render_cameres([...], overrides)` (acoblament, però reutilitza llums/looks/exposició); **(b)** cridar `core.render_blender.write_job` + `command` directament (independent, però sense els «looks»). Recomano (a), proposada com a PR a Render Studio.
Sortida: JPEG q82–85 o WebP.

### 3.4 Enllaços automàtics
Dins la mateixa execució de Blender (sense dependències noves): per cada parell A→B, distància ≤ D (def. 12 m) i **3 rajos** (alçada d'ull −0,5 / 0 / +0,5 m) amb ≥ 2 lliures → enllaç; direcció = yaw/pitch d'A cap a B. Després: (1) els k més propers (def. 4); (2) treure els redundants (A→C si hi ha B visible gairebé a la mateixa direcció, < 25°, i més a prop); (3) si el graf queda desconnectat, proposar el parell més proper entre components i **avisar**. L'usuari pot afegir enllaços manuals (escales, pisos) i excloure'n. Al prototip: Sala 1 ↔ Sala 2 per la porta, trobat sol (yaw ±90°).

### 3.5 Mapa
Escena isomètrica amb secció renderitzada (Render Studio). Les posicions dels punts sobre la imatge es calculen **amb la càmera de l'escena en exportar** (projecció ortogonal → coordenades normalitzades), així es pot refer el mapa sense tornar a fer els panos. Cada punt és un botó clicable; el punt actual s'ressalta.

### 3.6 HTML
- **Un sol fitxer** (`visita.html`): visor + CSS + JSON + imatges en base64. Mida real esperada: 4096×2048 JPEG ≈ 0,8–2,5 MB/pano (+33 % del base64); 15 punts ≈ 20–40 MB. WebP ~−30 %.
- Opció «carpeta»: HTML + `panos/*.js` (cada imatge com a `data:` dins un `<script>`, que sí carrega a `file://`). Evita fitxers de 40 MB.
- **Executable: no cal.** Un HTML obre a qualsevol ordinador i mòbil; un `.exe` demana empaquetar un navegador (pywebview/Electron), signatura i mantenir-lo. Es pot lliurar el ZIP.
- **Plantilles CSS:** tot l'aspecte surt de variables (`--bg --fg --accent --panel --radius --font --side`). `tema-clar.css`, `tema-fosc.css`, i un tercer fitxer `.css` de l'usuari que es concatena.
- Contingut: capçalera del projecte, text, mapa clicable, text per vista, enllaços (fletxes al terra amb el nom), etiquetes (punt + text a l'ull), pantalla completa, tecles, tàctil i pessic.

### 3.7 Giroscopi, Cardboard i VR (afegit al prototip)
- **Giroscopi (mòbil):** botó ⟳. Mou el mòbil per mirar al voltant; arrossegar el dit ajusta l'orientació. A iOS demana permís. **Etiquetes i fletxes giren amb l'horitzó** (`rollOf`): amb la rotació de pantalla bloquejada, el mòbil de costat les mostra dretes. **Navegació automàtica** (`autoGaze`), sempre activa i junt amb el tacte: el que queda 1,4 s sota el centre (una etiqueta, 2,6 s) es prem (fletxa, etiqueta, botó del seu text, acció), un cop per mirada; en arribar a un punt no es prem res fins que es mira a un altre lloc. S'atura amb un dit a la pantalla o amb una targeta o el mapa a sobre.
- **Cardboard (CB):** pantalla partida en dos ulls amb distorsió de lent, pantalla completa horitzontal, giroscopi, **retícula**: mirar una fletxa d'enllaç 1,4 s (o tocar la pantalla) hi viatja. Un vídeo `.mp4` propi es pinta als dos ulls; si el mòbil no deixa començar-lo amb so, comença mut i un toc li torna el so. El vídeo omple cada ull i va amb el cap; els botons són a sota, en una sola fila, i surten en baixar-lo. En tancar-lo o acabar es torna a la mateixa vista (`faceAgain`). Sense ulleres, `bigVideo` obre sempre el vídeo a tota la pantalla, també els de YouTube i Vimeo; on no hi ha pantalla completa (iPhone) omple la finestra.
- **VR (WebXR, Quest o similar):** botó «VR» que **només surt si el navegador detecta unes ulleres**. Usa la postura del cap i la projecció de cada ull; el gallet o mirar 1,4 s viatja.
- **Límit important:** el panorama és una imatge, no 3D: **no hi ha paral·laxi ni estèreo real** (el mateix pano als dos ulls; s'hi pot girar el cap però no moure'l). És el normal d'una visita 360 i no marejat per rotació, però no és «estar-hi».
- **Risc d'accés al mòbil:** el giroscopi i WebXR exigeixen «context segur» (HTTPS). Obrir el `.html` des del mòbil com a fitxer local pot no funcionar (sobretot iOS). Cal **penjar-lo en un servidor HTTPS** (GitHub Pages, hosting propi…). Es pot incloure al tauler una guia «Com publicar-la». A provar amb un mòbil real.

### 3.8 Ajustos de Render Studio per a cada 360 (revisat)
Es guarden **a la pròpia escena del punt** (`extras["render_studio"]`, ja existent). Resultat:
- Cada pano pot tenir el seu cel, paisatge, hora, llums, look i exposició.
- **Flux:** «Edita el punt» recorda l'escena (com un clic a la pestanya) i obre la vista prèvia de Render Studio des d'aquell ull; l'usuari ajusta; «Actualitza el punt» fa l'`update` de l'escena (ja existeix al nucli) i hi queda desat.
- **Coherència entre panos:** acció «Copia l'entorn d'aquest punt a tots» (copia només cel/HDRI/sol/hora, no la resta) i, a l'inrevés, «Fes servir l'entorn del primer punt» en crear-ne de nous.
- **Memòria cau:** clau d'un pano = hash(model, ajustos de l'escena, posició, mida). Només es refan els panos canviats; l'HTML s'afegeix amb els que ja hi són.
- Ja no cal cap capa de «base + diferències» ni conversió pròpia ajustos → feina: ho resol Render Studio.
- Es desa tot al `.igz`; els fitxers externs (HDRI, textures) van per ruta, com ja fa Render Studio.

## 4. Prototip (fase C) — què s'ha provat

| Peça | Resultat |
|---|---|
| Model de prova (2 sales, porta de 1,2 m, taula, pilar) | creat per script a Blender 5.3 |
| 2 panos 2048×1024, Cycles CPU, 32 mostres amb denoise | **≈ 24 s cadascun** (inclou arrencada de Blender) |
| Mapa isomètric ortogonal amb parets tallades a 1 m | 2 s; punts projectats |
| Enllaços per visibilitat | Sala 1 → Sala 2 (yaw 90°) i tornada (−90°), trobats sols |
| HTML autònom | 0,23 MB; clar i fosc; funciona des de `file://` |
| Verificat al navegador | el pano es veu amb l'orientació correcta; la fletxa «Sala 2» cau sobre la porta; clic → gir, fos, arribada a Sala 2 **mirant endavant**; mapa amb punt actiu; 1 etiqueta visible |

**No verificat:** giroscopi i VR amb dispositius reals (només he simulat els esdeveniments d'orientació al navegador: la matemàtica de guinyada i inclinació surt bé, i el mode Cardboard es veu partit en dos ulls); **WebXR no s'ha pogut provar de cap manera** (no hi ha ulleres ni emulador), el codi és escrit però sense executar; execució a través del pipeline real de Render Studio (la projecció 360 hi és, però no l'he executada); model real amb textures (el temps d'un pano de 4096 en un model real serà de l'ordre de 1–3 min per punt en CPU, menys amb GPU: estimació, no mesura); tàctil i pessic (codi escrit, no provat); mòbils antics amb límit de textura de 4096; Safari/Firefox; WebP.

## 5. Riscos

1. **Temps de render:** 15 punts × 4096 ≈ 15–45 min en CPU. Mitigació: vista prèvia a 1024, cua en segon pla, reutilitzar l'export incremental (1,6 s) i desar només els punts canviats (clau = hash de model + punt).
2. **Acoblament amb Render Studio (menys que abans, ara pel lot d'escenes):** es llegeixen els seus ajustos del document (`plugin_data`) i es crida el nucli; si Render Studio en canvia el format, cal seguir-lo (proves automàtiques de contracte).
3. **Qualitat vs. mida de l'HTML** (40 MB): JPEG/WebP, mode carpeta.
4. **Visor propi:** sense mipmaps/inèrcia/giroscopi; textura màx. 4096 a mòbils antics. Si apareix un problema seriós, Pannellum és el pla B (MIT).
5. **Enllaços incorrectes** en models amb vidre/obertures sense geometria: l'usuari pot excloure/afegir; avís de graf desconnectat.
6. **Interfície no investigada a fons:** com registra un tauler/eina amb marcadors 3D la safata (cal mirar Plant Studio/CTE abans de començar).
7. Pano a l'**exterior**: cel/exposició, i l'«hora» de les ombres: depèn de `escena_pano`.

## 6. Estimació (sessions de treball amb IA, ordre de magnitud)

| Fase | Contingut | Sessions |
|---|---|---|
| 1 | dades + eina punts + marcadors + tauler bàsic | 3–4 |
| 2 | render per lots a través de Render Studio, cua i caché, enllaços | 3 |
| 3 | mapa des d'escena, etiquetes 3D, plantilles, HTML pulit, ajuda | 3 |
| 3b | giroscopi/Cardboard/WebXR ajustats amb dispositius reals i publicació HTTPS | 1–2 |
| 4 | proves amb model real, mòbil, publicació al catàleg | 2 |
| **Total** | | **≈ 11–14** |

## 7. Decisions que cal que prengui l'usuari
1. Nom (Visita? Tour? Visita 360?) i si va com a extensió separada ara i es fon amb Render Studio després.
2. Via (a) API a Render Studio o (b) directe.
3. HTML únic o amb carpeta per defecte; JPEG o WebP.
4. Si cal VR/giroscopi (aleshores Pannellum).
5. Si es vol repo públic (`ingetrazo-visita`).

## 8. Com refer el prototip
```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python blender_panos.py -- <carpeta sortida>
python crea_visita.py <carpeta sortida> clar|fosc
```
