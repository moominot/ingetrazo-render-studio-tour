# SPDX-License-Identifier: GPL-3.0-or-later
"""The extension's words: English in the code, Catalan and Spanish here."""
from __future__ import annotations

LANGUAGE = lambda: "en"  # noqa: E731 - setup() points it at IngeTrazo's

#: English -> (Catalan, Spanish)
_TABLE = {
    # panel and menu
    "Virtual visit": ("Visita virtual", "Visita virtual"),
    "Virtual visit…": ("Visita virtual…", "Visita virtual…"),
    "Show the tab: 360° points of view of the model, exported as one web page.": (
        "Mostra la pestanya: punts de vista 360° del model, exportats com una sola pàgina web.",
        "Muestra la pestaña: puntos de vista 360° del modelo, exportados como una sola página web."),
    "Click the title to fold or unfold this group": (
        "Clica el títol per plegar o desplegar aquest grup",
        "Pulsa el título para plegar o desplegar este grupo"),
    # the progress modal
    "Panoramas": ("Panorames", "Panoramas"),
    "Links": ("Enllaços", "Enlaces"),
    "Maps": ("Mapes", "Mapas"),
    "Page": ("Pàgina", "Página"),
    "Step {k} of {n}: {name}": ("Pas {k} de {n}: {name}", "Paso {k} de {n}: {name}"),
    "Elapsed {time}": ("Han passat {time}", "Han pasado {time}"),
    "less than a minute left": ("falta menys d'un minut", "falta menos de un minuto"),
    "about {n} min left": ("falten uns {n} min", "faltan unos {n} min"),
    "It works in the background: you can wait here.": (
        "Treballa en segon pla: pots esperar aquí.", "Trabaja en segundo plano: puedes esperar aquí."),
    "Panorama {i} of {n}: {name}": ("Panorama {i} de {n}: {name}", "Panorama {i} de {n}: {name}"),
    "Exporting the model for «{name}»…": (
        "Exportant el model per a «{name}»…", "Exportando el modelo para «{name}»…"),
    # floors
    "Floors": ("Plantes", "Plantas"),
    "Floor {n}": ("Planta {n}", "Planta {n}"),
    "Map {floor}": ("Mapa {floor}", "Mapa {floor}"),
    "New floor": ("Planta nova", "Planta nueva"),
    "Remove floor": ("Treu la planta", "Quita la planta"),
    "Floor name": ("Nom de la planta", "Nombre de la planta"),
    "No floors": ("Sense plantes", "Sin plantas"),
    "No floor": ("Sense planta", "Sin planta"),
    "The floor of the selected point.": ("La planta del punt seleccionat.", "La planta del punto seleccionado."),
    "The floor could not be made.": ("No s'ha pogut fer la planta.", "No se ha podido hacer la planta."),
    "Floor added. The points and the map you make now go to it.": (
        "Planta afegida. Els punts i el mapa que facis ara hi aniran.",
        "Planta añadida. Los puntos y el mapa que hagas ahora irán a ella."),
    "Remove this floor? Its scenes stay, without a floor.": (
        "Vols treure aquesta planta? Les escenes es queden, sense planta.",
        "¿Quitar esta planta? Las escenas se quedan, sin planta."),
    "Add a floor to the visit (a folder in the Scenes tab).": (
        "Afegeix una planta a la visita (una carpeta a la pestanya Escenes).",
        "Añade una planta a la visita (una carpeta en la pestaña Escenas)."),
    "The floor goes; its scenes stay in «Visita virtual», without a floor.": (
        "La planta se'n va; les escenes es queden a «Visita virtual», sense planta.",
        "La planta se va; las escenas se quedan en «Visita virtual», sin planta."),
    "The floor you work on: the points you add and the map you make go to it. A floor is a folder of scenes inside «Visita virtual», with its own map scene; the page gets a tab for each.": (
        "La planta amb què treballes: els punts que afegeixes i el mapa que fas hi van. Una planta és una carpeta d'escenes dins «Visita virtual», amb la seva escena de mapa; la pàgina té una pestanya per a cadascuna.",
        "La planta con la que trabajas: los puntos que añades y el mapa que haces van a ella. Una planta es una carpeta de escenas dentro de «Visita virtual», con su escena de mapa; la página tiene una pestaña para cada una."),
    # points
    "Points": ("Punts", "Puntos"),
    "The points of the visit, in the order of the page. Each one is a scene in the folder «Visita virtual».": (
        "Els punts de la visita, en l'ordre de la pàgina. Cadascun és una escena de la carpeta «Visita virtual».",
        "Los puntos de la visita, en el orden de la página. Cada uno es una escena de la carpeta «Visita virtual»."),
    "Name": ("Nom", "Nombre"),
    "Point {n}": ("Punt {n}", "Punto {n}"),
    "Text shown with this view": ("Text que es mostra amb aquesta vista", "Texto que se muestra con esta vista"),
    "Eye height": ("Alçada d'ull", "Altura de ojo"),
    "Eye height of the points you add from now on.": (
        "Alçada d'ull dels punts que afegeixis a partir d'ara.",
        "Altura de ojo de los puntos que añadas a partir de ahora."),
    "Links from this point (click to change)": ("Enllaços des d'aquest punt (clica per canviar)", "Enlaces desde este punto (clic para cambiar)"),
    "Half ticked: automatic (the points seen from here). Ticked: always linked. Empty: never linked.": (
        "A mitges: automàtic (els punts que es veuen des d'aquí). Marcat: sempre enllaçat. Buit: mai enllaçat.",
        "A medias: automático (los puntos que se ven desde aquí). Marcado: siempre enlazado. Vacío: nunca enlazado."),
    "Automatic: BIM doors and layers named door, porta, puerta…": ("Automàtic: portes BIM i etiquetes que es diuen porta, door, puerta…", "Automático: puertas BIM y etiquetas llamadas porta, door, puerta…"),
    "Extra layers the links see through, separated by commas (what is tagged IfcDoor in the BIM panel always is): a closed door is a way between two points, not a wall. The panoramas still show it.": (
        "Etiquetes (capes) extra que els enllaços travessen, separades per comes (el que està marcat IfcDoor al tauler BIM sempre ho fa): una porta tancada és un pas entre dos punts, no una paret. Els panorames la continuen mostrant.",
        "Etiquetas (capas) extra que los enlaces atraviesan, separadas por comas (lo marcado IfcDoor en el panel BIM siempre lo hace): una puerta cerrada es un paso entre dos puntos, no una pared. Los panoramas la siguen mostrando."),
    "Doors": ("Portes", "Puertas"),
    "Look from here": ("Mira des d'aquí", "Mira desde aquí"),
    "The 3D view goes to the eye of this point.": (
        "La vista 3D va a l'ull d'aquest punt.", "La vista 3D va al ojo de este punto."),
    "Move point here": ("Mou el punt aquí", "Mueve el punto aquí"),
    "The point takes the 3D view as it is now: where you stand, where you look, the layers, the style and "
    "Render Studio's settings.": (
        "El punt pren la vista 3D tal com és ara: on ets, cap on mires, les capes, l'estil i els ajustos de "
        "Render Studio.",
        "El punto toma la vista 3D tal como está ahora: dónde estás, hacia dónde miras, las capas, el estilo y "
        "los ajustes de Render Studio."),
    "Remove": ("Elimina", "Elimina"),
    "Delete the point and its scene (Undo brings it back).": (
        "Esborra el punt i la seva escena (Desfés el recupera).",
        "Borra el punto y su escena (Deshacer lo recupera)."),
    "Render Studio is not here: the points are made without its settings (sky, light, looks).": (
        "Render Studio no hi és: els punts es fan sense els seus ajustos (cel, llum, aspectes).",
        "Render Studio no está: los puntos se hacen sin sus ajustes (cielo, luz, aspectos)."),
    "Add point": ("Afegeix punt", "Añadir punto"),
    "Click the floor of the model to put a point.": (
        "Clica el terra del model per posar un punt.", "Pulsa el suelo del modelo para poner un punto."),
    "Click the floor to put a point · drag to say where it looks · Esc = done": (
        "Clica el terra per posar un punt · arrossega per dir cap on mira · Esc = fet",
        "Pulsa el suelo para poner un punto · arrastra para decir hacia dónde mira · Esc = hecho"),
    "Add a point of the virtual visit: click the floor.": (
        "Afegeix un punt de la visita virtual: clica el terra.",
        "Añade un punto de la visita virtual: pulsa el suelo."),
    "Edit light": ("Edita la llum", "Edita la luz"),
    "Go to the point and open Render Studio's preview from its eye. Set the sky and the light, then press "
    "Update point.": (
        "Va al punt i obre la vista prèvia de Render Studio des del seu ull. Ajusta el cel i la llum i prem "
        "Actualitza punt.",
        "Va al punto y abre la vista previa de Render Studio desde su ojo. Ajusta el cielo y la luz y pulsa "
        "Actualizar punto."),
    "Update point": ("Actualitza punt", "Actualizar punto"),
    "Keep the settings as they are now (Render Studio, layers, style) in the point, where it stands.": (
        "Desa a l'escena del punt els ajustos tal com són ara (Render Studio, capes, estil), sense moure'l.",
        "Guarda en la escena del punto los ajustes tal como están ahora (Render Studio, capas, estilo), sin "
        "moverlo."),
    "Set the sky and the light in the preview; then press Update point.": (
        "Ajusta el cel i la llum a la vista prèvia; després prem Actualitza punt.",
        "Ajusta el cielo y la luz en la vista previa; después pulsa Actualizar punto."),
    "Render Studio is not here. Set the light with the usual preview, then press Update point.": (
        "Render Studio no hi és. Ajusta la llum amb la vista prèvia de sempre i prem Actualitza punt.",
        "Render Studio no está. Ajusta la luz con la vista previa de siempre y pulsa Actualizar punto."),
    "Render Studio could not open its preview (is Blender found?).": (
        "Render Studio no ha pogut obrir la seva vista prèvia (es troba Blender?).",
        "Render Studio no ha podido abrir su vista previa (¿se encuentra Blender?)."),
    "The scene of {names} is gone (deleted outside this tab, or the add was undone).": (
        "L'escena de {names} ja no hi és (esborrada fora d'aquesta pestanya, o s'ha desfet l'afegit).",
        "La escena de {names} ya no está (borrada fuera de esta pestaña, o se ha deshecho el añadido)."),
    "You are at the eye of «{name}».": ("Ets a l'ull de «{name}».", "Estás en el ojo de «{name}»."),
    "Stand at the point first: the view is not in perspective (Camera ▸ Position Camera).": (
        "Posa't primer en un punt: la vista no és en perspectiva (Càmera ▸ Posiciona la càmera).",
        "Colócate primero en un punto: la vista no está en perspectiva (Cámara ▸ Posicionar cámara)."),
    "«{name}» is now where you are.": ("«{name}» ara és on ets.", "«{name}» ahora está donde estás."),
    "Settings of «{name}» kept.": ("Ajustos de «{name}» desats.", "Ajustes de «{name}» guardados."),
    "Delete the point «{name}» and its scene?": (
        "Vols esborrar el punt «{name}» i la seva escena?", "¿Quieres borrar el punto «{name}» y su escena?"),
    "«{name}» removed (Undo brings it back).": (
        "«{name}» eliminat (Desfés el recupera).", "«{name}» eliminado (Deshacer lo recupera)."),
    "The point could not be made.": ("No s'ha pogut fer el punt.", "No se ha podido hacer el punto."),
    "Render Studio is not here: no 360° settings kept.": (
        "Render Studio no hi és: no s'han desat ajustos 360°.",
        "Render Studio no está: no se han guardado ajustes 360°."),
    "Point «{name}» added.": ("Punt «{name}» afegit.", "Punto «{name}» añadido."),
    # map
    "Map": ("Mapa", "Mapa"),
    "Map: {name}": ("Mapa: {name}", "Mapa: {name}"),
    "No map scene yet.": ("Encara no hi ha escena de mapa.", "Todavía no hay escena de mapa."),
    "Use another scene as the map.": ("Fes servir una altra escena com a mapa.", "Usa otra escena como mapa."),
    "Use another scene…": ("Fes servir una altra escena…", "Usar otra escena…"),
    "Make map": ("Crea el mapa", "Crear el mapa"),
    "A scene seen from above in isometric, with the model cut at eye height.": (
        "Una escena vista des de dalt en isomètric, amb el model tallat a l'alçada d'ull.",
        "Una escena vista desde arriba en isométrico, con el modelo cortado a la altura de ojo."),
    "Show map": ("Mostra el mapa", "Mostrar el mapa"),
    "The 3D view goes to the map scene.": (
        "La vista 3D va a l'escena del mapa.", "La vista 3D va a la escena del mapa."),
    "Map scene «{name}» made: isometric, cut at eye height.": (
        "Escena de mapa «{name}» feta: isomètrica, tallada a l'alçada d'ull.",
        "Escena de mapa «{name}» hecha: isométrica, cortada a la altura de ojo."),
    "The map scene could not be made.": (
        "No s'ha pogut fer l'escena del mapa.", "No se ha podido hacer la escena del mapa."),
    # export
    "Export": ("Exporta", "Exportar"),
    "Title": ("Títol", "Título"),
    "Subtitle": ("Subtítol", "Subtítulo"),
    "Text of the project": ("Text del projecte", "Texto del proyecto"),
    "Theme": ("Tema", "Tema"),
    "Light": ("Clar", "Claro"),
    "Dark": ("Fosc", "Oscuro"),
    "Own CSS": ("CSS propi", "CSS propio"),
    "CSS file…": ("Fitxer CSS…", "Archivo CSS…"),
    "Your own style sheet, added after the theme.": (
        "El teu full d'estil, afegit després del tema.", "Tu hoja de estilo, añadida después del tema."),
    "Resolution": ("Resolució", "Resolución"),
    "{n} (preview)": ("{n} (vista prèvia)", "{n} (vista previa)"),
    "Width of each panorama in pixels. 1024 is a quick preview.": (
        "Amplada de cada panorama en píxels. 1024 és una vista prèvia ràpida.",
        "Anchura de cada panorama en píxeles. 1024 es una vista previa rápida."),
    "File": ("Fitxer", "Archivo"),
    "Name of the HTML file.": ("Nom del fitxer HTML.", "Nombre del archivo HTML."),
    "Folder…": ("Carpeta…", "Carpeta…"),
    "Where the visit is written.": ("On s'escriu la visita.", "Dónde se escribe la visita."),
    "Generate": ("Genera", "Generar"),
    "Make the panoramas and the HTML page.": (
        "Fa els panorames i la pàgina HTML.", "Hace los panoramas y la página HTML."),
    "Cancel": ("Cancel·la", "Cancelar"),
    "Cancelling…": ("Cancel·lant…", "Cancelando…"),
    "Starting…": ("Començant…", "Empezando…"),
    "There are no points yet. Add one with «Add point».": (
        "Encara no hi ha punts. Afegeix-ne un amb «Afegeix punt».",
        "Todavía no hay puntos. Añade uno con «Añadir punto»."),
    "There are no points yet.": ("Encara no hi ha punts.", "Todavía no hay puntos."),
    "Choose your CSS file, or another theme.": (
        "Tria el teu fitxer CSS, o un altre tema.", "Elige tu archivo CSS, u otro tema."),
    "Cancelled. What was already rendered is kept for next time.": (
        "Cancel·lat. El que ja s'havia renderitzat es guarda per a la propera vegada.",
        "Cancelado. Lo que ya se había renderizado se guarda para la próxima vez."),
    "Done: {file}": ("Fet: {file}", "Hecho: {file}"),
    "Done.": ("Fet.", "Hecho."),
    "It failed: {error}": ("Ha fallat: {error}", "Ha fallado: {error}"),
    "Open": ("Obre", "Abrir"),
    "Open folder": ("Obre la carpeta", "Abrir la carpeta"),
    "Rendering panoramas…": ("Renderitzant els panorames…", "Renderizando los panoramas…"),
    "Working out the links…": ("Calculant els enllaços…", "Calculando los enlaces…"),
    "Drawing the map…": ("Dibuixant el mapa…", "Dibujando el mapa…"),
    "Writing the page…": ("Escrivint la pàgina…", "Escribiendo la página…"),
    "No panorama came back for: {names}": (
        "No ha tornat cap panorama per a: {names}", "No ha vuelto ningún panorama para: {names}"),
    "Not linked to the rest: {names}": (
        "Sense enllaç amb la resta: {names}", "Sin enlace con el resto: {names}"),
    "The map could not be drawn: {error}": (
        "No s'ha pogut dibuixar el mapa: {error}", "No se ha podido dibujar el mapa: {error}"),
}


def tr(text: str, **values) -> str:
    try:
        lang = str(LANGUAGE() or "en").lower()[:2]
    except Exception:  # noqa: BLE001
        lang = "en"
    entry = _TABLE.get(text)
    if entry is not None and lang in ("ca", "es"):
        text = entry[0 if lang == "ca" else 1]
    return text.format(**values) if values else text
