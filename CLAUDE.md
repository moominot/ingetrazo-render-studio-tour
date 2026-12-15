# Render Studio 360 Tour (extensió d'IngeTrazo; abans «Visita virtual»)

Es treballa en català. Textos de la interfície en anglès al codi, amb català i castellà a `texts.py`.
Paquet `visita_virtual` (nom visible «Render Studio 360 Tour»; el paquet es continua dient `visita_virtual`). Disseny: `docs/DISSENY.md`; contracte entre mòduls: `docs/CONTRACTE.md`.

- Guia d'estil de la interfície: `docs/estil/` del repo ingetrazo-render-studio. Llegir ABANS de tocar la interfície.
- Mai `setParent` per moure ginys ja construïts (corrupció de memòria en PySide).
- Cap dada personal, ruta local ni nom de client al codi ni als docs (el repo és públic).
- Proves fora del programa: `INGETRAZO_SRC=<carpeta del codi d'IngeTrazo> QT_QPA_PLATFORM=offscreen python -m pytest tests -q` (pot necessitar `uv run --no-project --with pyside6 --with numpy --with pytest --with pillow`).
- Provar a dins d'IngeTrazo només amb una instància aïllada (`tests/isolated/launch.py`), mai al programa en marxa de l'usuari.
- Render Studio no es modifica des d'aquí: només s'hi llegeix i es crida el nucli (`core.render_blender`).
