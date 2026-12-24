# Estil de la visita: CSS propi

Tot l'aspecte del visor surt d'un full d'estil que l'exportador incrusta a l'HTML (`<style>`). Aquest full és, per aquest ordre:

1. el **tema** (`tema-clar.css` o `tema-fosc.css`): només un bloc `:root{…}` amb les variables;
2. el **disseny** del visor (`base.css`), que fa servir aquestes variables;
3. **el teu CSS** (`css_extra`), si n'hi ha. Va **al final**, així que guanya a tot el que hi ha abans (a igualtat d'especificitat).

Per canviar l'estil no cal tocar el codi: n'hi ha prou amb un fitxer `.css`.

## 1. Com s'aplica

**Des del tauler de l'extensió** (targeta d'exportació): al desplegable del tema (*Clar / Fosc / CSS propi*) tria **«CSS propi»** (*Own CSS*) i prem el botó **«Fitxer CSS…»** per triar el teu `.css`. La ruta es recorda entre sessions (és un ajust del tauler, no del document). «CSS propi» parteix del tema **clar** i hi afegeix el teu fitxer; si vols una visita fosca, el teu CSS ha de redefinir les variables (vegeu més avall o `tema-exemple.css`).

**Des del codi** (`export.build.build_html`): el paràmetre `css_extra` és la ruta d'un fitxer `.css`. Es pot combinar amb qualsevol tema:

```python
from visita_virtual.export.build import build_html
build_html(manifest, assets, "visita.html", theme="fosc", css_extra="el-meu-tema.css")   # fosc + els teus canvis
build_html(manifest, assets, "visita.html", theme="custom", css_extra="el-meu-tema.css") # clar + els teus canvis
```

`theme="custom"` obliga a donar `css_extra`; amb `clar` o `fosc` és opcional. Un fitxer que no existeix és un error. No es necessita cap xarxa: el CSS queda dins l'HTML. (El text `</style` del teu CSS s'escapa perquè no pugui tancar l'etiqueta.)

## 2. Variables (el mínim estable)

Es redefineixen a `:root`. Tot el visor les fa servir; amb elles soles ja es canvia tota la visita.

| Variable | Què és | Clar | Fosc |
|---|---|---|---|
| `--bg` | fons de la pàgina i de les targetes al mòbil | `#f4f2ee` | `#16181c` |
| `--fg` | color del text | `#24211d` | `#e9e7e2` |
| `--muted` | text secundari (subtítol, encapçalaments) | `#6f6a63` | `#9a978f` |
| `--accent` | color destacat: fletxes, punts del mapa, icones d'etiqueta, botons actius | `#b4521e` | `#e08a4b` |
| `--on-accent` | text/icona sobre l'accent | `#fff` | `#1a1208` |
| `--panel` | fons de les barres, noms i etiquetes sobre el pano (admet transparència) | `#fffffff0` | `#20232af0` |
| `--border` | línies divisòries | `#8883` | `#8883` |
| `--radius` | arrodoniment de botons, targetes i etiquetes | `10px` | `10px` |
| `--font` | tipus de lletra (només tipus del sistema, o un `@font-face` amb `data:`) | `system-ui, "Segoe UI", Roboto, sans-serif` | idem |
| `--side` | amplada de les targetes d'informació i navegació (en pantalles petites ocupen tot l'ample) | `300px` | `300px` |

Dues variables més les **posa el visor** (no les redefineixis): `--tc` (color d'una zona, a les pestanyes) i `--dc` (color d'un punt del mapa); venen del color de cada zona que has triat al tauler. Les etiquetes fan servir també `--tw` i `--sh` (amplada i desplaçament, calculats pel visor).

## 3. Elements i classes que es poden retocar

Són els ids i classes del visor; es mantenen estables (un canvi trencaria els temes dels usuaris, així que es faria amb avís).

| Selector | Què és |
|---|---|
| `#side` | columna invisible, sobre el pano, que col·loca les dues targetes a baix a la dreta |
| `.card`, `#infocard`, `#navcard`, `.chead`, `.cbody`, `.cclose` | les targetes d'informació i de navegació: capçalera, cos i creu de tancar (des de la 0.4.0) |
| `#dock`, `#infobtn`, `#navbtn` | les icones per tornar a obrir una targeta tancada |
| `h1`, `.sub`, `#pinfo`, `h2`, `#ptext` | títol, subtítol, informació del projecte, encapçalaments, text del punt |
| `#ftabs`, `#ftabs button`, `#ftabs button.on` | pestanyes de zona (`.on` = activa) |
| `#mapwrap`, `#map`, `#mapexp`, `.compass` | mapa petit, botó d'ampliar, brúixola |
| `.dot`, `.dot.on` | punts del mapa (`.on` = el punt actual) |
| `#plist`, `#plist li.fl`, `#plist button`, `#plist button.on` | llista de punts (`li.fl` = capçalera de zona) |
| `#stage`, `#pano` | l'escena i el llenç del pano |
| `#bar`, `#bar b`, `#bar button`, `#bar button.act` | barra superior, nom del punt, botons |
| `.link`, `.link svg`, `.link span` | fletxa d'enllaç a terra i el seu nom |
| `.vplay`, `#imgov.vidov`, `.vbox`, `.vclose` | botó de reproduir d'un vídeo, capa negra de pantalla completa, marc del vídeo i creu |
| `.eye`, `.vrtag`, `.vrcard`, `.vrbody`, `.vrmenu`, `.vrbtn`, `.vrvideo`, `.vrmap`, `.vrdot`, `.vrtext` (text d'una etiqueta), `.vrinfo` (targeta d'informació), `.vrsub`, `.vrset` (targeta d'ajustos) (`.hot` = el que es mira) | Cardboard: caixa de cada ull, etiqueta, targeta amb el text, menú de terra, botons, mapa i punts |
| `.tag`, `.ti > i`, `.tt`, `.tb` | etiqueta: la icona (`.ti > i`), el globus (`.tt`) i el seu contingut (`.tb`); `.tag.open` = oberta |
| `.tb h3`, `.tb h4`, `.tb p`, `.tb ul`, `.tb ol`, `.tb a`, `.tb img` | contingut de text ric de l'etiqueta |
| `.vid`, `.vframe`, `.vplay`, `.vlink` | vídeos enllaçats d'una etiqueta |
| `#mapov`, `#mtabs`, `#mtabs button`, `#mapbig`, `#mapclose` | mapa a pantalla completa |
| `#msg` | missatge sobre el pano |
| `body.info-off`, `body.nav-off`, `body.nogl`, `body.notags`, `body.vr` | estats del visor (targeta tancada, sense WebGL, etiquetes amagades, VR) |

Consells: les mides de les icones d'etiqueta o de les fletxes es canvien amb `.ti>i{width:…}` o `.link svg{width:…}`; per amagar el nom de les fletxes, `.link span{display:none}`. El visor no té cap enllaç extern; no hi posis `@import` ni `url(http…)`: la visita deixaria de funcionar sense connexió i faria peticions de xarxa (el visor ho evita a propòsit).

## 4. Exemple mínim

```css
:root{ --bg:#0f2a1f; --fg:#eef5ef; --muted:#9db8a6; --accent:#7bd389; --on-accent:#0f2a1f;
       --panel:#14382af0; --radius:4px; --font:Georgia,serif; --side:340px }
```

Desat com `el-meu-tema.css` i triat com a «CSS propi», la visita és verda, amb lletra amb serifa i les targetes una mica més amples.

## 5. Un exemple complet

[`docs/exemples/tema-exemple.css`](exemples/tema-exemple.css) és un tema real, «travertí i ònix», que es pot provar tal qual: les variables més uns retocs de selectors (cantonades rectes, títols amb serifa, vora daurada a les targetes). S'ha comprovat al navegador sobre la visita de mostra `docs/exemples/pavello-mies/pavello-mies.html` (afegint el fitxer al final del seu `<style>`, que és el que fa `css_extra`): les variables i els selectors s'apliquen (targetes de 340 px, serifa als títols, punts quadrats, vora daurada).

![La visita de mostra amb tema-exemple.css](exemples/pavello-mies/captures/visor-tema-css.jpg)

## 6. Com es fa un tema nou

1. Copia `tema-exemple.css` (o el tema clar/fosc de `visita_virtual/export/templates/`) com a `el-meu-tema.css`.
2. Canvia **només les variables** del bloc `:root`. Comprova que `--fg` es llegeix sobre `--bg`, i `--on-accent` sobre `--accent`; que `--panel` es llegeix sobre una foto (per això és semitransparent: el text hi ha d'anar bé amb un pano clar **i** un de fosc).
3. Obre l'HTML i mira les targetes, el mapa (punts i brúixola), la llista, una etiqueta oberta amb text ric i una fletxa d'enllaç.
4. Afegeix retocs de selectors a sota, només si els necessites. Al final del fitxer, perquè guanyin.
5. Per fer-ne la versió fosca d'un tema **clar** (o al revés) només cal canviar les variables de color; la resta de regles continuen valent.
6. Si vols desar-lo com a tema de l'extensió (a `clar`/`fosc`), afegeix un `tema-<nom>.css` a `visita_virtual/export/templates/` i el nom a `THEMES` de `export/build.py`.

## 7. Què no es pot canviar amb CSS

El **contingut** de les etiquetes és HTML net (llista blanca, sense `style` ni `class`; vegeu `FORMAT.md`): l'estil d'un text s'hi dóna des del CSS, no des de l'etiqueta. I el **pano** és una imatge dins un llenç WebGL: el CSS no la modifica (sí el que hi ha per sobre: barra, fletxes, etiquetes, missatges).

---

# Style (English summary)

The page's whole look comes from one stylesheet embedded in the HTML: theme variables (`:root{--bg,--fg,--muted,--accent,--on-accent,--panel,--border,--radius,--font,--side}`) → viewer layout → **your CSS last** (it wins). Apply it from the panel (theme list → *Own CSS* → *CSS file…*; it starts from the light theme) or with `build_html(..., css_extra="my.css")` (combinable with `theme="clar"|"fosc"|"custom"`). Changing only the variables re-colours everything; stable selectors (`.card`, `#bar`, `#map`, `.dot`, `.link`, `.tag`, `.ti`, `.tb`, `#plist`, `#mapov`, …) are listed above. Do not use `@import` or remote `url()`: the viewer is offline-safe and makes no network requests on purpose. A complete real example: [`exemples/tema-exemple.css`](exemples/tema-exemple.css).
