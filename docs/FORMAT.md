# Format de la visita (manifest) i del visor

El manifest és un JSON que descriu la visita. `visita_virtual.export.build.build_html(manifest, assets, out_path, theme, css_extra, image_format, quality, mode)` el valida i genera el visor. El visor només necessita aquest format: no depèn d'IngeTrazo ni de Blender.

## 1. Manifest

```json
{
  "lang": "ca",
  "title": "Casa d'exemple",
  "subtitle": "Visita virtual",
  "info": "Text del projecte, en una o més línies.",
  "start": "p1",
  "start_yaw": 0,
  "map": {"image": true, "north": 0},
  "points": [
    {"id": "p1", "name": "Entrada", "text": "Text d'aquesta vista.",
     "map": [0.38, 0.36],
     "links": [{"to": "p2", "yaw": 90, "pitch": 0, "dist": 5.0}],
     "tags":  [{"yaw": 0, "pitch": 4, "text": "Pintura plàstica", "icon": "material"}]}
  ]
}
```

| Camp | Tipus | Obligatori | Notes |
|---|---|---|---|
| `title` | text | **sí** | Títol del projecte (també `<title>` de la pàgina). |
| `lang` | `"ca"`, `"es"`, `"en"` | no (def. `en`) | Idioma dels textos **del visor** (botons, llistes). Els textos de l'usuari van tal com els escriu. |
| `subtitle`, `info` | text | no | Sota el títol, a la targeta d'informació. |
| `start` | id de punt | no | Punt inicial (def. el primer). Un `#id` a l'adreça de l'HTML també l'obre (enllaç directe). |
| `start_yaw` | graus | no | Orientació inicial del primer punt. |
| `map` | `{"image": true, "north": graus}` | no | Si és present, cal l'asset `"__map"`. `north` (opcional): mostra una brúixola «N» girada aquests graus (horari, 0 = amunt a la imatge). `true` també s'accepta. |
| `floors` | llista | no | Plantes: `[{"id", "name", "color"?, "north"?}]`. `color` (`#rrggbb`) tenyeix els punts del mapa, les pestanyes i la llista. Sense `maps` (primera versió), cada planta necessita l'asset `"__map:<id>"` (la seva isomètrica) i el visor fa una pestanya per planta; amb `maps` no cal. Sense `floors` va el `map` únic de sempre. |
| `maps` | llista | no | Mapes: `[{"id", "name"?, "floor"?, "north"?}]`. Un mapa és una imatge qualsevol (isomètrica, secció, translúcida…) que pot mostrar punts de **qualsevol** planta; `floor` és la seva planta (la que el visor prefereix en anar a un punt d'ella). Cada mapa necessita l'asset `"__map:<id>"`. Una planta pot tenir-ne més d'un. Pestanyes del visor = mapes. Amb `maps` present (fins i tot buida) s'ignora el `map` únic i els `__map:<idPlanta>` antics. |
| `points` | llista | **sí**, no buida | Ordre = ordre de la llista de punts. |

### Punt (`points[i]`)

| Camp | Tipus | Obligatori | Notes |
|---|---|---|---|
| `id` | text | **sí** | Únic. Clau dels `assets` i dels enllaços. |
| `name` | text | no (def. `id`) | Nom visible (barra, mapa, fletxes). |
| `text` | text | no | Text de la vista (targeta d'informació). |
| `yaw` | graus | no | Cap on mira el visor en entrar al punt **sense** enllaç (llista, mapa, inici, enllaç directe `#id`): la direcció de la càmera desada del punt (0 = +Y, horari des de dalt). En viatjar per un enllaç mana el `yaw` de l'enllaç. Sense `yaw`, el visor manté l'orientació actual (com abans). `start_yaw` encara mana en el primer punt. |
| `floor` | id de planta | no | La planta del punt (ha d'existir a `floors`). El `map` del punt és sobre la imatge del mapa d'aquesta planta. |
| `map` | `[x, y]` | no | Primera versió: posició sobre el mapa de la seva planta (o l'únic `map`), **normalitzada 0..1** (0,0 = cantonada superior esquerra). Sense `map` ni `pos` el punt no surt al mapa però sí a la llista. |
| `pos` | `{id de mapa: [x, y]}` | no | Amb `maps`: la posició del punt **a cada mapa on surt** (0..1). Un mapa que no hi és nomenat no mostra el punt. |
| `links` | llista | no | Fletxes cap a altres punts. |
| `tags` | llista | no | Etiquetes sobre el pano. |
| `actions` | llista | no | Accions: botons que canvien el pano sense moure el punt de vista. |
| `views` | llista | no | Els altres panos d'aquest punt, els que ensenyen les accions. |

**Enllaç** `{"to", "yaw", "pitch"?, "dist"?}`: `to` = id existent (no el mateix punt); `yaw`/`pitch` = direcció de l'altre punt vista des d'aquest; `dist` = metres (informatiu). La fletxa es dibuixa uns 8° per sota de la direcció (al terra). En arribar a l'altre punt, la mirada surt orientada com `yaw` (mirant endavant).

**Etiqueta** `{"yaw", "pitch", "text", "html"?, "icon"?}`: un punt sobre el pano amb text (es veu en clicar-lo o tocar-lo, mai tot sol). `icon` opcional: `info`, `material`, `door`, `window`, `light`, `plant`, `stairs`, `star`, `lift`, `arrow`, `place`, `furniture`, `bed`, `bath`, `kitchen`, `water`. Per a l'etiqueta d'un material, `icon: "material"` i `text` amb el nom. El manifest només porta angles: l'extensió desa les etiquetes com a **ancores 3D** (`plugin_data["ingetrazo_visita"]["labels"] = [{id, pos:[x,y,z], normal, text, icon}]`) i les projecta en generar (`labels.project`: yaw/pitch des de l'ull de cada punt que la veu). `text` és el **text pla** (admet salts de línia): serveix de títol/accessibilitat/cerca i es mostra tal qual (amb els salts de línia conservats) quan no hi ha `html`. `html` és opcional: el contingut formatat **ja netejat per l'exportador** (vegeu «HTML de les etiquetes» més avall); si hi és i no és buit, el visor el mostra en lloc de `text`. El camp antic `tags` per punt (`{id de punt: [etiqueta]}`) s'accepta i s'afegeix després de les projectades. Al visor, el text es plega a l'altra banda de la icona prop de la vora i s'adapta a l'amplada (no es talla); en tocar-ne una se'n tanquen les altres, i tocar el pano les tanca totes.

**Acció** `{"id", "yaw", "pitch", "name", "icon", "options": [{"id", "name"}, …], "when"?: [acció, opció]}`: la primera opció és el que ja es
veu (el pano del punt o, amb `when`, el de l'opció d'on penja). Amb `when` només surt mentre es mostra aquella opció. `icon`: `light`, `sun`,
`furniture`, `material`, `plant`, o `swap`.

**Vista** `{"id", "scene", "set": {acció: opció, …}}`: la imatge (`assets[id]`) que es mostra quan les opcions triades són exactament `set` (les
primeres opcions no s'hi diuen). Les accions no es combinen: triar-ne una torna les altres al començament, tret de les que formen la cadena.
`scene` diu quin escenari és: en anar a un altre punt que té la mateixa escena, es manté.

### HTML de les etiquetes (`tags[].html`)

Subconjunt segur: `b`, `strong`, `i`, `em`, `u`, `br`, `p`, `ul`, `ol`, `li`, `h3`, `h4`, `a` i `img`. **Cap atribut** excepte `href` a `a` (només amb esquema `http:`, `https:` o `mailto:`), `data-video` a `a` (vegeu «Vídeos») i, a `img`, `src`, `alt`, `width` i `height` (vegeu «Imatges»; `data-img` també). Res d'estils, classes, `script`, `style`, `iframe`, `svg`, esdeveniments (`onclick`, `onerror`…) ni `javascript:`; `data:` només com a `src` d'una imatge (vegeu «Imatges»). Exemple:

```json
{"yaw": 30, "pitch": 5, "icon": "material",
 "text": "Gres porcel·lànic\nFormat 60×60\nMés informació",
 "html": "<h3>Gres porcel·lànic</h3><p>Format <b>60×60</b>, <i>mat</i>.</p><ul><li>Rectificat</li><li>Classe 3</li></ul><p><a href=\"https://exemple.cat/gres\">Més informació</a></p>"}
```

**Imatges (`img`) i el diccionari `images`.** L'exportador les **incrusta**, però **cada imatge s'escriu una sola vegada**: el manifest porta, a nivell arrel, un diccionari `images` i l'`html` de les etiquetes només la **nomena**:

```json
{"images": {"3f9a0c…": "data:image/jpeg;base64,/9j/4AAQ…"},
 "points": [{"id": "a", "tags": [{"yaw": 30, "pitch": 5, "text": "[Façana]", "html": "<img data-img=\"3f9a0c…\" alt=\"Façana\" width=\"480\" height=\"320\">"}]}]}
```

- Una etiqueta amb imatge visible des de 4 panoramas porta 4 vegades `<img data-img="…">` (uns 80 bytes cadascun) i **una sola** còpia de les dades a `images`: el pes és ~1 còpia de la imatge, no 4. Només s'exporten les imatges que algun `html` fa servir.
- **Nom** (`data-img`): 1–64 caràcters, lletres, xifres, `_` i `-`, començant per lletra o xifra (l'extensió fa servir el sha-1 de les dades, 20 caràcters). `__proto__`, espais, cometes… no són noms.
- **Valor**: `data:image/jpeg|png|webp;base64,…` que descodifiqui de debò i comenci amb els bytes d'aquest format; màx. **300 000 bytes** descodificats per imatge; màx. 200 imatges.
- Escalat: uns 480 px d'ample (JPEG, q~80). Pes habitual 30–60 KB per imatge.
- **El visor** resol `data-img` **només** des de `images` (propietat pròpia, nom amb la forma de dalt) i torna a comprovar el valor amb la llista blanca (`data:image/jpeg|png|webp;base64`); un nom desconegut o un valor no vàlid fa que la imatge es descarti. **Mai** es fa servir un `src` de l'etiqueta si hi ha `data-img`, i **mai** es demana res a la xarxa (així ningú no pot rastrejar qui obre la visita).
- **Compatibilitat**: un manifest antic amb `<img src="data:image/…;base64,…">` dins l'`html` continua funcionant (el visor accepta aquest `src` si és un `data:` de jpeg/png/webp; qualsevol altra font — `http(s):`, `svg+xml`, rutes, `javascript:` — fa que la imatge es descarti).
- `alt` com a text (màx. 300 caràcters); `width` i `height` només si tots dos són enters positius (reserven la forma de la imatge mentre carrega). Estil: `max-width:100%`. Un toc sobre una imatge d'una etiqueta oberta l'amplia a pantalla completa (un toc o `Esc` la tanca).
- **Validació** (`validate_manifest`, codis estables): `images_invalid` (no és un objecte o en té més de 200), `image_name_invalid` (nom no permès), `image_data_invalid` (no és un `data:image/jpeg|png|webp;base64` d'una imatge real), `image_too_big` (supera els 300 000 bytes), `image_unknown` (un `html` nomena una imatge que no hi és o no és vàlida). `build_html` treu del diccionari les imatges que cap `html` no fa servir.

**Vídeos enllaçats (`<a href="…" data-video="youtube|vimeo|file">`).** Una etiqueta pot portar vídeos **per enllaç**: no es descarrega ni s'incrusta cap dada, només l'adreça. L'`html` ho escriu com un enllaç normal amb `data-video` (el tipus), que el visor transforma en un reproductor; sense JavaScript, o on el visor no pot reproduir-lo, **continua sent un enllaç** (mai un quadre buit). Llista blanca (`visita_virtual/videos.py`; el visor porta la mateixa a `parseVideo`):

| `data-video` | Adreces acceptades (només `https`, sense usuari/contrasenya, port 443) | Què fa el visor |
|---|---|---|
| `youtube` | `youtube.com/watch?v=ID`, `youtu.be/ID`, `/embed/ID`, `/shorts/ID` (també `www.`, `m.`, `music.` i `youtube-nocookie.com`); `ID` = 11 caràcters `[A-Za-z0-9_-]` | `iframe` de `https://www.youtube-nocookie.com/embed/ID` |
| `vimeo` | `vimeo.com/ID`, `player.vimeo.com/video/ID` (`ID` = xifres) | `iframe` de `https://player.vimeo.com/video/ID` |
| `file` | qualsevol adreça `https` que acabi en `.mp4`, `.webm` o `.ogv` (un fitxer multimèdia no executa codi) | `<video controls preload="metadata" playsinline>` |

L'`href` de l'`html` és l'adreça **canònica** (`https://www.youtube.com/watch?v=ID`, `https://vimeo.com/ID`, o la del fitxer); l'adreça del marc **no es llegeix mai de l'etiqueta**: el visor la construeix ell mateix a partir de l'identificador, així que un `html` no pot fer-li enquadrar res més que aquests dos serveis. Màxim 4 per etiqueta.

- **Seguretat del marc:** `sandbox="allow-scripts allow-same-origin allow-presentation"` (sense `allow-top-navigation`, `allow-forms`, `allow-popups`), `allow="autoplay; fullscreen; picture-in-picture"`, `referrerpolicy="strict-origin-when-cross-origin"`. Els enllaços `a` s'obren amb `target="_blank" rel="noopener noreferrer"`.
- **Privadesa:** el visor **no demana res a la xarxa fins que la persona prem «reprodueix»** (es veu un quadre negre amb un botó, i a sota l'enllaç al vídeo); el visor continua sense rastrejar qui l'obre. En tancar l'etiqueta o canviar de pano, el vídeo s'atura i es treu.
- **On no es pot reproduir:** en obrir-lo des de `file://` YouTube i Vimeo no deixen ser enquadrats (no hi ha *referrer*): el visor mostra **només l'enllaç** (s'obre en una pestanya nova). Un fitxer `.mp4/.webm` sí que es reprodueix des de `file://`. Si el fitxer falla en carregar-se (error de xarxa, format), el quadre desapareix i queda l'enllaç.
- Un `data-video` amb una adreça no admesa, o amb un tipus que no coincideix amb l'adreça, **perd el `data-video`** (és un enllaç normal si el seu `href` és segur); el netejador de l'exportador fa el mateix.
- **Validació** (`validate_manifest`, codis estables): `video_invalid` (un enllaç amb `data-video` la llista blanca del qual no passa: adreça no `https`, domini no admès, identificador mal format, o tipus que no coincideix) i `video_too_many` (més de 4 en una etiqueta).
- **A l'extensió**, el text de l'etiqueta porta el vídeo com a marcador `[video ADREÇA]` (com `[img N]` per a les imatges); `rich_text.expand_videos` el converteix en l'enllaç de dalt. Una adreça no admesa deixa el marcador com a text.

**Botons cap a una altra vista (`<a data-view="ID">Nom</a>`).** `ID` és el d'un punt de la visita; el visor en fa un botó que hi porta (el del punt on s'és surt marcat i no es pot prémer). Amb diversos botons, una etiqueta fa d'ascensor. En Cardboard surten sota el text de la targeta. Al document és el marcador `[view ID]`; el nom és sempre l'actual del punt. Un punt esborrat: el botó queda fora i s'avisa. Validació: `view_unknown`.

**Defensa en profunditat:** l'exportador neteja, però el visor **torna a netejar** sempre: analitza l'`html` amb `DOMParser` (inert), i reconstrueix l'arbre node a node amb aquesta llista blanca (un element desconegut perd l'etiqueta i conserva el text; `script`, `style`, `iframe`, `svg`… es descarten amb el contingut; un `a` amb `href` no permès perd l'enllaç). Els `a` s'obren en pestanya nova amb `target="_blank" rel="noopener noreferrer"`. `html` ha de ser text (`tag_html` si no); no es valida el contingut, el visor no es refia de res.

Al visor, el text d'una etiqueta no es talla: només se'n veu la icona; en clicar-la o tocar-la (o, amb giroscopi i en Cardboard, després de mirar-la 2,6 s mentre el cercle s'omple) s'obre sencer i, si és llarg, es pot desplaçar. El text obert queda davant de tot: el que taparia (`.under`) s'amaga fins que es tanca. Les marques que caurien juntes se separen (`spread`), segons el zoom i la pantalla, mai segons on es mira. En tocar el pano es tanca. Al mòbil un toc obre/tanca.

### Convenció d'angles
- **yaw** en graus: 0 = +Y del model (el «nord»), creix en sentit horari vist des de dalt (90 = +X). Qualsevol valor; es normalitza.
- **pitch** en graus: 0 = horitzó, + amunt, −90..90.
- El **pano** és equirectangular 2:1; el centre de la imatge és yaw 0 / pitch 0 i el yaw creix cap a la dreta (mateix resultat que la càmera `PANO/EQUIRECTANGULAR` de Blender/Render Studio amb la càmera mirant a +Y).

## 2. Assets

`assets = {point_id: ruta_imatge, "__map": ruta_mapa}`. JPEG, PNG o WebP (es detecta pel contingut). Una imatge de punt que falta, o el mapa si `map` hi és, és un error.

- `image_format="jpeg"|"webp"`, `quality=85`: si la imatge ja té aquest format s'incrusta **tal com és** (no es torna a comprimir). Només es converteix si cal i hi ha **Pillow** (opcional); sense Pillow s'incrusta tal com és (i avisa si es demanava WebP). `recompress=True` força tornar a comprimir amb `quality`.
- Mida de l'HTML ≈ 1,33 × suma dels JPEG (base64). El visor redueix la textura si el dispositiu no suporta imatges tan grans.

## 3. Sortida

- `mode="single"` (per defecte): **un sol `.html`** amb visor, CSS, manifest i imatges (`data:`). S'obre des de `file://`.
- `mode="folder"`: l'HTML + `panos/NNN-id.js` (cada imatge dins un script que es carrega quan cal: més àgil amb visites grans). El `panos/` ha d'anar al costat de l'HTML.

## 4. Validació

`build_html` llança `ManifestError` (subclasse de `ValueError`) **amb tots els problemes alhora**, sense escriure res. `error.issues` és una llista de `{"code","point","field","message"}` (el `code` és estable i es pot traduir; el missatge és en anglès). `validate_manifest(manifest, assets=None)` torna només la llista. Codis: `manifest_not_object`, `title_missing`, `lang_unknown`, `points_missing`, `point_not_object`, `point_id_missing`, `point_duplicate`, `start_unknown`, `map_invalid`, `floors_invalid`, `floor_duplicate`, `floor_unknown`, `maps_invalid`, `map_duplicate`, `map_floor_unknown`, `pos_invalid`, `map_unknown`, `map_pos_invalid`, `map_pos_range`, `link_not_object`, `link_unknown`, `link_self`, `not_number`, `not_text`, `pitch_range`, `tag_not_object`, `tag_angles`, `tag_icon`, `tag_html`, `images_invalid`, `image_name_invalid`, `image_data_invalid`, `image_too_big`, `image_unknown`, `video_invalid`, `video_too_many`, `image_missing`, `image_file`, `image_format`, `map_image_missing`, `map_image_file`.

## 5. Temes i CSS propi

`theme="clar"` o `"fosc"` (fitxers `export/templates/tema-clar.css|tema-fosc.css`). `theme="custom"` parteix del clar i afegeix el teu CSS (`css_extra`); `css_extra` també es pot donar amb clar/fosc. El teu CSS va **al final**, així que guanya.

Tot l'aspecte surt de variables a `:root`:

| Variable | Què és | Clar per defecte |
|---|---|---|
| `--bg` | fons de la pàgina i de les targetes al mòbil | `#f4f2ee` |
| `--fg` | color del text | `#24211d` |
| `--muted` | text secundari (subtítol, encapçalaments) | `#6f6a63` |
| `--accent` | color destacat: fletxes, punts del mapa, botons actius | `#b4521e` |
| `--on-accent` | text/icona sobre l'accent | `#fff` |
| `--panel` | fons de les barres i etiquetes sobre el pano (admet transparència) | `#fffffff0` |
| `--border` | línies divisòries | `#8883` |
| `--radius` | arrodoniment | `10px` |
| `--font` | tipus de lletra | `system-ui, …` |
| `--side` | amplada de les targetes | `300px` |

Exemple de tema propi (`mi-tema.css`):

```css
:root{ --bg:#0f2a1f; --fg:#eef5ef; --muted:#9db8a6; --accent:#7bd389; --on-accent:#0f2a1f;
       --panel:#14382af0; --radius:4px; --font:Georgia,serif; --side:340px }
```

Els ids principals que es poden retocar amb CSS: `.card`, `#bar`, `#map`, `.dot`, `.link`, `.tag`, `#plist`. La llista completa de selectors, com s'aplica un CSS propi i com fer un tema nou: `docs/ESTIL-CSS.md` (exemple: `docs/exemples/tema-exemple.css`). Una visita de mostra (2 zones, mapes, etiquetes riques i vídeo): `docs/exemples/pavello-mies/pavello-mies.html`.

## 6. Visor

Navegació: arrossegar (ratolí/dit, amb una mica d'inèrcia), roda o pessic (zoom), fletxes del teclat, `+`/`−`, `F` (pantalla completa), `M` (panell). Fletxes d'enllaç al terra amb el nom → clic = gir, túnel i arribada mirant endavant. Mapa clicable amb el punt actual ressaltat i amb el color de la seva planta. En anar a un punt, el visor mostra el mapa de **la seva planta** (si el mapa actual no és d'ella); un clic en un punt del mapa no el canvia, i clicar una pestanya o el nom d'una planta a la llista mostra el seu mapa. La llista de punts va planta per planta. **Mapa a pantalla completa:** un botó a la barra (icona de mapa) i un altre sobre el mapa petit el fan créixer fins a omplir la pantalla (escalat per GPU, ~420 ms; amb `prefers-reduced-motion`, només un fos curt). Es veu el mapa de la vista activa amb **tots** els seus punts clicables, el punt actual ressaltat (amb el nom) i la brúixola; les pestanyes de mapa són una tira desplaçable. En pitjar un punt el mapa es redueix cap al mapa petit (o cap al botó de la barra si el panell és amagat) i el visor hi viatja amb l'efecte túnel, orientat pel `yaw` del punt. `Esc`, tocar fora o el botó de tancar també el redueixen. Funciona amb el panell amagat i en mòbil (vertical/apaïsat, zones segures).

**Viatge entre panos:** la fletxa fa girar la vista (corba suau, 220–650 ms) mentre es precarrega el pano de destí; després, ~0,8 s d'«efecte túnel»: zoom radial que accelera cap al punt de fuga, desenfocament radial i vinyeta que es tanca i s'obre, i fusió (crossfade al shader) amb el pano nou, que arriba mirant endavant. Una sola passada de shader (4 mostres per pano) només mentre dura; les textures ja són carregades. Triar un punt a la llista o al mapa fa el mateix túnel (sense gir previ). Amb giroscopi, Cardboard, WebXR i sense WebGL es manté el fos a negre de sempre; amb `prefers-reduced-motion`, una fusió de 0,2 s sense gir ni zoom.

**Amagar etiquetes:** si la visita en té, la barra porta un botó (icona d'etiqueta, tecla `T`) que les amaga o les mostra totes; el visor recorda l'elecció en aquest navegador (`localStorage`, clau `visita-notags`). Botons: panell, etiquetes, mapa, giroscopi i Cardboard (només en dispositius tàctils), VR (només si el navegador detecta unes ulleres), pantalla completa. Sense WebGL es mostra la imatge plana i la llista de punts.

Giroscopi, Cardboard i WebXR demanen **HTTPS** (o `localhost`) al mòbil: des d'un fitxer local poden no funcionar, sobretot a iOS. Cardboard: pantalla partida amb distorsió de lent, cercle a terra a cada enllaç; mirar-lo 1,4 s o tocar la pantalla hi viatja. El mateix a WebXR.

**Menú de Cardboard** (baixant el cap): pestanyes de zones i mapa (o llista de noms), i a sota els botons «ⓘ Informació» (targeta amb títol, subtítol, `info` i el text de la vista, amb desplaçament movent el cap i ✕) i «Ajustos», que obre una targeta a l'altura dels ulls (per damunt de tot, amb ✕) amb `−` / `+` (mida, `localStorage` `visita-vrsize`), l'interruptor «Punt central» (`visita-vrdot`: el punt sempre visible, per calibrar; apagat només surt quan hi ha res que clicar), l'interruptor «Zoom» (`visita-vrzoom`, apagat per defecte des de la 0.6.0: amb l'acostament la imatge es mou més que el cap, i això pot marejar), l'interruptor «Moviment suau» (`visita-vrsoft`, encès per defecte) i «Surt». El menú no és fix al món en vertical: es desplaça sota la mirada entre −36° i −82° perquè s'hi arribi a tot sense mirar més avall del terra. WebXR no té menú.

**Etiquetes a les ulleres:** el punt és petit i creix en mirar-lo; s'obre després de 2,6 s (`TAG_DWELL`, quan l'acostament ja és complet) i el text surt 42° a la dreta del punt (`CARDTURN`), sense tapar-lo.

**Moviment suau** (giroscopi i Cardboard; constants `SOFT*` de `visor.js`): filtre «1 euro» (Casiez, Roussel i Vogel, 2012) sobre l'orientació sencera, en quaternions. Amb el cap quiet treu el tremolor del sensor; en girar gairebé no filtra, i el retard no passa de mig grau.

**Zoom per mirada** (només Cardboard; constants `ZOOM*` de `visor.js`): mirada quieta (±3°) durant 0,8 s → acostament ×1,8 en 1,2 s; en allunyar-se més de 5° torna en 0,35 s. També n'hi ha sobre les etiquetes i amb el text d'una etiqueta obert si no s'hi mira. No n'hi ha mentre es mira un botó o un text obert, amb el menú, els ajustos, la informació o un vídeo oberts, sobre una fletxa d'enllaç, ni mirant per sota de −35°.

## 7. Prova ràpida

```
python docs/exemples/genera_exemple.py <carpeta>     # panos sintètics (numpy + Pillow, només per a l'exemple)
python docs/exemples/construeix.py <carpeta> docs/exemples
```

## 8. Compatibilitat

Tot el que descrivia la primera versió (`map`, `floors` amb `__map:<id>`, `points[].map`, `points[].floor`, `__map`) segueix sent vàlid i el visor el dibuixa igual. El generador de l'extensió escriu `map`/`__map` només quan no hi ha plantes i hi ha un sol mapa; en qualsevol altre cas escriu `maps` + `points[].pos` + `__map:<id>`. Vegeu `docs/PLANTES.md`.
