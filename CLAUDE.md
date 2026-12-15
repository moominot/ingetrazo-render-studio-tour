# Render Studio 360 Tour (extensió d'IngeTrazo; abans «Visita virtual»)

Es treballa en català. Textos de la interfície en anglès al codi, amb català i castellà a `texts.py`.
Paquet `visita_virtual` (nom visible «Render Studio 360 Tour»; el paquet es continua dient `visita_virtual`). Disseny: `docs/DISSENY.md`; contracte entre mòduls: `docs/CONTRACTE.md`.

- Guia d'estil de la interfície: `C:\Users\tonil\Documents\IngeTrazo\guia-estil-extensions\GUIA.md` i `docs/estil/` del repo ingetrazo-render-studio. Llegir ABANS de tocar la interfície.
- Mai `setParent` per moure ginys ja construïts (corrupció de memòria; vegeu la memòria «PySide never reparent»).
- Cap dada personal, ruta local ni nom de client al codi ni als docs (el repo pot fer-se públic).
- Repo local; NO fer push enlloc. Els fils de treball NO fan commit: el coordinador (conversa principal) fa els commits.
- Proves fora del programa: `INGETRAZO_SRC=C:\Users\tonil\Documents\IngeTrazo\ingetrazo-src QT_QPA_PLATFORM=offscreen` amb el Python real (`C:\Users\tonil\AppData\Local\Python\bin\python`); el pytest pot necessitar `uv run --no-project --with pyside6 --with numpy --with pytest`.
- Provar a dins d'IngeTrazo només amb una instància aïllada (`ingetrazo.exe --new-window`, APPDATA/LOCALAPPDATA redirigits, `QT_QPA_PLATFORM=offscreen`), mai al programa en marxa de l'usuari.
- Render Studio no es modifica des d'aquí: només s'hi llegeix (`render_studio/`: `output.py`, `bulk_render.py`, `blender/studio_scene.py`) i es crida el nucli (`core.render_blender`).
