# Visita virtual

Extensió d'IngeTrazo: marca punts de vista sobre el model 3D, genera un panorama 360° de cada un amb Blender i exporta una **visita virtual en un sol fitxer HTML** (amb mapa, enllaços entre punts, text i etiquetes), que s'obre a qualsevol navegador, també al mòbil.

Va lligada a **Render Studio**: la llum, el cel, el paisatge i l'estil de cada panorama són els ajustos de Render Studio de l'escena del punt.

## Com es fa servir (5 passos)

1. **Afegeix els punts.** Pestanya *Visita virtual* ▸ targeta *Punts* ▸ «Afegeix punt» i clic al terra. L'ull de la fila de la llista amaga/mostra els marcadors dels punts al 3D (es recorda; s'amaguen sols si la pestanya no és la visible). Cada punt és una escena de la carpeta «Visita virtual» (la veus a la pestanya Escenes); la càmera de l'escena és l'ull (1,6 m per defecte). «Mira des d'aquí», «Mou el punt aquí» i «Elimina» el gestionen.
2. **Defineix la llum.** «Edita la llum» obre la vista prèvia de Render Studio des d'aquell punt; ajusta cel, hora, llum, estil; «Actualitza el punt» ho desa a l'escena. Pots donar un cel diferent a cada punt.
3. **Plantes i mapes** (si el model en té més d'una). Targeta *Plantes* ▸ «Nova»: cada planta té nom i **color** (clic al quadradet per canviar-lo); el punt tria la seva planta al formulari. Targeta *Mapes* ▸ «Crea el mapa»: una escena isomètrica amb el model tallat a l'alçada dels ulls de la planta triada. Un mapa és qualsevol escena i mostra els punts que hi marquis (de qualsevol planta: una isomètrica translúcida amb tots, una secció…); una planta pot tenir-ne més d'un. Si en generar hi ha plantes sense mapa, se'n fa un de cada (un sol pas d'undo). Els punts s'agrupen per planta i es reordenen amb Amunt/Avall.
4. **Omple la visita.** Targeta *Exportar*: títol, subtítol, text del projecte, tema (clar, fosc o el teu CSS), resolució (1024 per provar, 2048, 4096) i carpeta de sortida.
5. **Genera.** La finestra de progrés es pot **amagar** (X, Esc o «Amaga»): la feina continua i el tauler mostra el percentatge; un clic al missatge o a la barra la torna a mostrar. «Cancel·la» demana confirmació passat un minut. El model s'exporta al fil de la interfície: mentre dura, la vista 3D, els menús i les barres d'eines queden desactivats. El panorama de cada punt es fa amb Cycles; només es refan els punts que han canviat. Els enllaços entre punts es calculen sols per visibilitat. Quan acaba, «Obre» el fitxer.

## Què hi ha dins l'HTML

Un sol fitxer (imatges incrustades) amb visor 360 propi, sense dependències ni connexió: arrossegar/tàctil/pessic/teclat, fletxes als enllaços, mapa clicable que canvia sol al de la planta del punt (pestanyes per mapa), llista de punts per planta, pantalla completa, **giroscopi**, mode **Cardboard** i **VR (WebXR)** quan hi ha ulleres. Formats i temes: `docs/FORMAT.md`.

## Límits i avisos

- **Giroscopi i VR al mòbil exigeixen HTTPS.** Obrir el fitxer en local pot no funcionar (sobretot a iOS): penja'l en un servidor HTTPS (GitHub Pages, el teu hosting…). A ordinador funciona obrint-lo directament.
- **WebXR i giroscopi no s'han provat amb dispositius reals**; el mode Cardboard només amb esdeveniments simulats.
- Els panorames són imatges: es pot girar el cap però no moure'l (sense paral·laxi).
- Temps (CPU, casa petita): 1024 ≈ 8 s per punt; 2048 ≈ 9 s; 4096 ≈ 22–35 s. En un model gran l'exportació del model a Blender és el coll d'ampolla.
- Cal **Blender** (el que fa servir Render Studio) i Render Studio instal·lat; sense Render Studio els panorames surten amb llum de dia per defecte.
- Enllaços des d'un punt: clica la fila (Automàtic → Sempre → Mai). L'indicador d'«Automàtic» és la distància entre ulls, no la visibilitat (que es calcula en generar).
- **Etiquetes:** targeta «Etiquetes» del tauler. «Afegeix etiqueta» i clica el model: si la cara té material, el text és el seu nom (icona *material*); si no, escriu-lo (icona *info*). L'etiqueta és un lloc del model, no del pano: en generar es projecta sobre cada punt des d'on es veu (raig contra la geometria, fins a 15 m i a més de 0,4 m). La llista diu des de quants punts es veu; una etiqueta que no es veu des de cap punt surt en taronja i en generar dona un avís.

## Proves

```
INGETRAZO_SRC=<codi d'IngeTrazo> QT_QPA_PLATFORM=offscreen uv run --no-project --with pyside6 --with numpy --with pytest --with pillow python -m pytest tests
python tests/isolated/launch.py tests/isolated/run_panel_flow.py <carpeta de feina>   # flux sencer en un IngeTrazo aïllat
```

Disseny: `docs/DISSENY.md`; plantes i mapes: `docs/PLANTES.md`. Panos i enllaços: `docs/PANOS.md`. Convencions: `CLAUDE.md`.
