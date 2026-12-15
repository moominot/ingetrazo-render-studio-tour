# Visita virtual

Extensió d'IngeTrazo: marca punts de vista sobre el model 3D, genera un panorama 360° de cada un amb Blender i exporta una **visita virtual en un sol fitxer HTML** (amb mapa, enllaços entre punts, text i etiquetes), que s'obre a qualsevol navegador, també al mòbil.

Va lligada a **Render Studio**: la llum, el cel, el paisatge i l'estil de cada panorama són els ajustos de Render Studio de l'escena del punt.

## Com es fa servir (5 passos)

1. **Zones i punts.** Pestanya *Visita virtual* ▸ targeta *Zones*: un **arbre**. «Nova zona» (cada zona té nom i **color**; doble clic per canviar-li el nom); amb una zona seleccionada, «Afegeix punt» i clic al terra hi posa un punt: els punts pengen de la seva zona. Cada punt és una escena de la carpeta «Visita virtual» (la veus a la pestanya Escenes, una subcarpeta per zona); la càmera de l'escena és l'ull (1,6 m per defecte). L'ull del tauler amaga/mostra els marcadors dels punts al 3D (es recorda; s'amaguen sols si la pestanya no és la visible). Amb els botons de sota l'arbre: edita, mostra (la vista 3D salta a l'ull del punt o al mapa de la zona), elimina.
2. **Edita un punt** (botó del llapis o doble clic): un modal amb el nom, la zona, l'alçada d'ull, el text, els **enllaços** des del punt (clica la fila: Automàtic → Sempre → Mai) i les portes (capes que els enllaços travessen). Tot es desa en un sol pas d'undo en prémer «D'acord». **Defineix la llum:** «Edita la llum» obre la vista prèvia de Render Studio des d'aquell punt; ajusta cel, hora, llum, estil; «Actualitza el punt» ho desa a l'escena. Pots donar un cel diferent a cada punt.
3. **Mapes.** Cada zona té al costat un **botó de mapa**: fa un mapa isomètric tallat a l'alçada dels ulls de la zona, o fa servir una altra escena, i el mostra al 3D. Un mapa mostra els punts de la seva zona; la columna de la dreta de cada punt és una **icona de mapa encesa/apagada** que diu si surt al mapa de la zona seleccionada (un clic l'alterna: així una isomètrica translúcida pot mostrar tots els punts, o una secció només alguns). Si en generar hi ha zones sense mapa, se'n fa un de cada (un sol pas d'undo). **Reordena arrossegant:** un punt dins de la seva zona o a una altra (en canvia la zona i en mou l'escena), o una zona sencera (canvia l'ordre de les pestanyes i dels mapes a l'HTML).
4. **Omple la visita.** Targeta *Exportar*: títol, subtítol, text del projecte, tema (clar, fosc o el teu CSS), resolució (1024 per provar, 2048, 4096) i carpeta de sortida.
5. **Genera.** La finestra de progrés es pot **amagar** (X, Esc o «Amaga»): la feina continua i el tauler mostra el percentatge; un clic al missatge o a la barra la torna a mostrar. «Cancel·la» demana confirmació passat un minut. El model s'exporta al fil de la interfície: mentre dura, la vista 3D, els menús i les barres d'eines queden desactivats. El panorama de cada punt es fa amb Cycles; només es refan els punts que han canviat. Els enllaços entre punts es calculen sols per visibilitat. Quan acaba, «Obre» el fitxer.

## Què hi ha dins l'HTML

Un sol fitxer (imatges incrustades) amb visor 360 propi, sense dependències ni connexió: arrossegar/tàctil/pessic/teclat, fletxes als enllaços, mapa clicable que canvia sol al de la zona del punt (pestanyes per mapa), llista de punts per zona, pantalla completa, **giroscopi**, mode **Cardboard** i **VR (WebXR)** quan hi ha ulleres. Formats i temes: `docs/FORMAT.md`.

## Límits i avisos

- **Giroscopi i VR al mòbil exigeixen HTTPS.** Obrir el fitxer en local pot no funcionar (sobretot a iOS): penja'l en un servidor HTTPS (GitHub Pages, el teu hosting…). A ordinador funciona obrint-lo directament.
- **WebXR i giroscopi no s'han provat amb dispositius reals**; el mode Cardboard només amb esdeveniments simulats.
- Els panorames són imatges: es pot girar el cap però no moure'l (sense paral·laxi).
- Temps (CPU, casa petita): 1024 ≈ 8 s per punt; 2048 ≈ 9 s; 4096 ≈ 22–35 s. En un model gran l'exportació del model a Blender és el coll d'ampolla.
- Cal **Blender** (el que fa servir Render Studio) i Render Studio instal·lat; sense Render Studio els panorames surten amb llum de dia per defecte.
- Enllaços des d'un punt: al modal d'edició, clica la fila (Automàtic → Sempre → Mai). L'indicador d'«Automàtic» és la distància entre ulls, no la visibilitat (que es calcula en generar).
- **Etiquetes:** targeta «Etiquetes» del tauler. «Afegeix etiqueta» i clica el model: si la cara té material, el text és el seu nom (icona *material*); si no, escriu-lo (icona *info*). En fer el clic s'obre una finestreta al costat per escriure el text i triar la icona; la llista de la targeta els deixa canviar en qualsevol moment (un pas de «Desfés» per canvi). El text pot tenir diverses línies i una mica d'HTML (negreta, cursiva, subratllat, llistes, enllaços; els botons de sota el camp l'afegeixen i una vista prèvia mostra com quedarà); a l'exportació es neteja amb una llista blanca estricta (res d'scripts, estils ni esdeveniments; enllaços només `http`, `https` o `mailto`) i va a la visita com a `text` pla i `html`. També hi pots posar **imatges**: el botó de la imatge (o Ctrl+V amb una imatge al porta-retalls) l'escala a 480 px d'ample, la desa com a JPEG dins el document (el text només porta un marcador `[img 1]`, no pas milers de caràcters) i la incrusta a la visita; cada imatge té una descripció. Una imatge es repeteix a cada panorama que en veu l'etiqueta: si les etiquetes passen d'uns 2 MB a la pàgina, en generar surt un avís. El recompte «es veu des de N punts» es fa en segon pla, a trossos, i no atura mai la interfície. L'etiqueta és un lloc del model, no del pano: en generar es projecta sobre cada punt des d'on es veu (raig contra la geometria, fins a 15 m i a més de 0,4 m). La llista diu des de quants punts es veu; una etiqueta que no es veu des de cap punt surt en taronja i en generar dona un avís.

## Proves

```
INGETRAZO_SRC=<codi d'IngeTrazo> QT_QPA_PLATFORM=offscreen uv run --no-project --with pyside6 --with numpy --with pytest --with pillow python -m pytest tests
python tests/isolated/launch.py tests/isolated/run_panel_flow.py <carpeta de feina>   # flux sencer en un IngeTrazo aïllat
python tests/isolated/launch.py tests/isolated/run_zones_flow.py <carpeta de feina>   # el mateix amb dues zones, arrossegar i mapes (el paquet ha d'estar copiat com a plugin a <carpeta>/iso/Roaming/ingetrazo/plugins/visita_virtual)
python tools/shots_zones.py <carpeta>   # captures fora de pantalla (INGETRAZO_SRC)
```

Disseny: `docs/DISSENY.md`; zones, mapes i arbre: `docs/PLANTES.md`. Panos i enllaços: `docs/PANOS.md`. Convencions: `CLAUDE.md`.
