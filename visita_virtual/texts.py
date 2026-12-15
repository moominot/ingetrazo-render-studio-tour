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
    "Eye height of the selected point, above its floor. The points you add next take it too.": (
        "Alçada d'ull del punt seleccionat, sobre el seu terra. Els punts que afegeixis després la prendran.",
        "Altura de ojo del punto seleccionado, sobre su suelo. Los puntos que añadas después la tomarán."),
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
    "Show the points in the 3D view (they hide by themselves when this tab is not the one in front).": (
        "Mostra els punts al 3D (s'amaguen sols quan aquesta pestanya no és la visible).",
        "Muestra los puntos en el 3D (se ocultan solos cuando esta pestaña no es la visible)."),
    "The point takes the 3D view as it is now, like «Update scene» in the Scenes tab: where you stand and look (the eye and the direction), the layers, style, shadows and Render Studio settings. It stays a 360° panorama.": (
        "El punt agafa la vista 3D tal com és ara, com «Actualitza l'escena» de la pestanya Escenes: on ets i cap on mires (l'ull i la direcció), les capes, l'estil, les ombres i els ajustos de Render Studio. Continua sent un panorama 360°.",
        "El punto coge la vista 3D tal como está ahora, como «Actualizar escena» de la pestaña Escenas: dónde estás y hacia dónde miras (el ojo y la dirección), las capas, el estilo, las sombras y los ajustes de Render Studio. Sigue siendo un panorama 360°."),
    "«{name}» updated: where you stand and look, layers, style and light.": (
        "«{name}» actualitzat: on ets i cap on mires, capes, estil i llum.",
        "«{name}» actualizado: dónde estás y hacia dónde miras, capas, estilo y luz."),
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
    'Up': ('Amunt', 'Arriba'),
    'Down': ('Avall', 'Abajo'),
    'One place earlier in the order of its floor.': ("Una posició abans dins l'ordre de la seva planta.", 'Una posición antes en el orden de su planta.'),
    'One place later in the order of its floor.': ("Una posició després dins l'ordre de la seva planta.", 'Una posición después en el orden de su planta.'),
    'The points of the visit, floor by floor and in the order of the page. Each one is a scene in the folder «Visita virtual».': ("Els punts de la visita, planta per planta i en l'ordre de la pàgina. Cadascun és una escena de la carpeta «Visita virtual».", 'Los puntos de la visita, planta por planta y en el orden de la página. Cada uno es una escena de la carpeta «Visita virtual».'),
    'Floor': ('Planta', 'Planta'),
    "The floor this point belongs to: its scene goes to that floor's folder.": ("La planta d'aquest punt: la seva escena va a la carpeta d'aquesta planta.", 'La planta de este punto: su escena va a la carpeta de esa planta.'),
    'Links from here': ("Enllaços des d'aquí", 'Enlaces desde aquí'),
    'Click a point to change how it is linked from here: Automatic (a link when it is seen from here and not too far), Always (a link whatever is between) or Never.': ("Clica un punt per canviar com s'enllaça des d'aquí: Automàtic (hi ha enllaç si es veu des d'aquí i no és massa lluny), Sempre (enllaç passi el que passi) o Mai.", 'Pulsa un punto para cambiar cómo se enlaza desde aquí: Automático (hay enlace si se ve desde aquí y no está muy lejos), Siempre (enlace pase lo que pase) o Nunca.'),
    'Automatic': ('Automàtic', 'Automático'),
    'Always': ('Sempre', 'Siempre'),
    'Never': ('Mai', 'Nunca'),
    '{d} m': ('{d} m', '{d} m'),
    '{d} m, too far': ('{d} m, massa lluny', '{d} m, demasiado lejos'),
    'A floor is a folder of scenes inside «Visita virtual», with a colour: its points carry it everywhere. The page lists the points floor by floor.': ("Una planta és una carpeta d'escenes dins «Visita virtual», amb un color: els seus punts el porten a tot arreu. La pàgina llista els punts planta per planta.", 'Una planta es una carpeta de escenas dentro de «Visita virtual», con un color: sus puntos lo llevan a todas partes. La página lista los puntos planta por planta.'),
    'Colour of the floor: click for the next one.': ('Color de la planta: clica per al següent.', 'Color de la planta: pulsa para el siguiente.'),
    'A map is a scene (isometric, a section, see-through…) that the page draws the points on. A floor can have several; each shows the points ticked below.': ("Un mapa és una escena (isomètrica, una secció, translúcida…) on la pàgina dibuixa els punts. Una planta en pot tenir més d'un; cadascun mostra els punts marcats a sota.", 'Un mapa es una escena (isométrica, una sección, translúcida…) donde la página dibuja los puntos. Una planta puede tener más de uno; cada uno muestra los puntos marcados abajo.'),
    'A scene seen from above in isometric, with the model cut at eye height; it goes to the selected floor.': ("Una escena vista des de dalt en isomètric, amb el model tallat a l'alçada d'ull; va a la planta triada.", 'Una escena vista desde arriba en isométrico, con el modelo cortado a la altura de ojo; va a la planta elegida.'),
    'Show': ('Mostra', 'Muestra'),
    'Use a scene you already have as a map of the selected floor.': ('Fes servir una escena que ja tens com a mapa de la planta triada.', 'Usa una escena que ya tienes como mapa de la planta elegida.'),
    'This scene stops being a map (the scene itself stays).': ("Aquesta escena deixa de ser un mapa (l'escena es queda).", 'Esta escena deja de ser un mapa (la escena se queda).'),
    'Points on the map': ('Punts al mapa', 'Puntos en el mapa'),
    'Tick the points this map shows, whatever their floor.': ('Marca els punts que surten en aquest mapa, de la planta que sigui.', 'Marca los puntos que salen en este mapa, de la planta que sea.'),
    'All': ('Tots', 'Todos'),
    'Its floor': ('Planta', 'Planta'),
    'New': ('Nova', 'Nueva'),
    'Show every point on this map.': ('Mostra tots els punts en aquest mapa.', 'Muestra todos los puntos en este mapa.'),
    "Only the points of this map's floor.": ("Només els punts de la planta d'aquest mapa.", 'Solo los puntos de la planta de este mapa.'),
    '{n} point': ('{n} punt', '{n} punto'),
    '{n} points': ('{n} punts', '{n} puntos'),
    '{n} map': ('{n} mapa', '{n} mapa'),
    '{n} maps': ('{n} mapes', '{n} mapas'),
    'Click to see the progress window again.': ('Clica per tornar a veure la finestra de progrés.', 'Pulsa para volver a ver la ventana de progreso.'),
    'Working in the background. Click to see it.': ('Treballant en segon pla. Clica per veure-ho.', 'Trabajando en segundo plano. Pulsa para verlo.'),
    'Maps made for the floors that had none: {names}.': ('Mapes fets per a les plantes que no en tenien: {names}.', 'Mapas hechos para las plantas que no tenían: {names}.'),
    'Hide': ('Amaga', 'Oculta'),
    'Close this window: the work goes on and the panel shows how far it is. Click the message or the bar there to see this window again.': ('Tanca aquesta finestra: la feina continua i el tauler mostra com va. Clica el missatge o la barra del tauler per tornar-la a veure.', 'Cierra esta ventana: el trabajo continúa y el panel muestra cómo va. Pulsa el mensaje o la barra del panel para volver a verla.'),
    'Stop making the visit. What was already rendered is kept for next time.': ("Atura la visita. El que ja s'havia renderitzat es guarda per a la propera vegada.", 'Detén la visita. Lo que ya se había renderizado se guarda para la próxima vez.'),
    'Cancel the visit? It has been working for {time}. What was already rendered is kept for next time.': ("Cancel·lar la visita? Fa {time} que treballa. El que ja s'ha renderitzat es guarda per a la propera vegada.", '¿Cancelar la visita? Lleva {time} trabajando. Lo que ya se ha renderizado se guarda para la próxima vez.'),
    'It goes on if you hide this window. Do not edit the model meanwhile: it is being exported.': ("Continua si amagues aquesta finestra. No toquis el model mentrestant: s'està exportant.", 'Continúa si ocultas esta ventana. No toques el modelo mientras tanto: se está exportando.'),
    'The map {name} could not be drawn: {error}': ("No s'ha pogut dibuixar el mapa {name}: {error}", 'No se ha podido dibujar el mapa {name}: {error}'),
    # labels
    'Labels': ('Etiquetes', 'Etiquetas'),
    'Add label': ('Afegeix etiqueta', 'Añade etiqueta'),
    'Add a label to the model: click what you want to tell about.': ('Afegeix una etiqueta al model: clica allò de què vols parlar.', 'Añade una etiqueta al modelo: pulsa aquello de lo que quieres hablar.'),
    'Click the model where you want to say something: a material, a door, an explanation. It is placed in the model, so it shows in every panorama that sees it.': ('Clica el model allà on vulguis dir alguna cosa: un material, una porta, una explicació. Queda al model, així que surt a tots els panorames que la veuen.', 'Pulsa el modelo donde quieras decir algo: un material, una puerta, una explicación. Queda en el modelo, así que sale en todos los panoramas que la ven.'),
    'The labels of the visit. The number is how many points see it.': ('Les etiquetes de la visita. El número és quants punts la veuen.', 'Las etiquetas de la visita. El número es cuántos puntos la ven.'),
    'What it says': ('Què diu', 'Qué dice'),
    'Text': ('Text', 'Texto'),
    'Icon': ('Icona', 'Icono'),
    'Information': ('Informació', 'Información'),
    'Material': ('Material', 'Material'),
    'Door': ('Porta', 'Puerta'),
    'Window': ('Finestra', 'Ventana'),
    'Lamp': ('Llum', 'Lámpara'),
    'Plant': ('Planta', 'Planta'),
    'Stairs': ('Escala', 'Escalera'),
    'Highlight': ('Destacat', 'Destacado'),
    'Show': ('Mostra', 'Muestra'),
    'The 3D view goes to the label.': ("La vista 3D va a l'etiqueta.", 'La vista 3D va a la etiqueta.'),
    'Delete the label (Undo brings it back).': ("Esborra l'etiqueta (Desfés la recupera).", 'Borra la etiqueta (Deshacer la recupera).'),
    '(no text)': ('(sense text)', '(sin texto)'),
    'Not seen from any point: it will not appear in the visit. Move it, or add a point that sees it.': ('No es veu des de cap punt: no sortirà a la visita. Mou-la o afegeix un punt que la vegi.', 'No se ve desde ningún punto: no saldrá en la visita. Muévela o añade un punto que la vea.'),
    'Seen from {n} of {total} points.': ('Es veu des de {n} de {total} punts.', 'Se ve desde {n} de {total} puntos.'),
    'The view is on the label «{name}».': ("La vista és a l'etiqueta «{name}».", 'La vista está en la etiqueta «{name}».'),
    'Label removed.': ('Etiqueta esborrada.', 'Etiqueta borrada.'),
    'Click on the model: there is nothing there to put a label on.': ('Clica sobre el model: allà no hi ha res on posar una etiqueta.', 'Pulsa sobre el modelo: ahí no hay nada donde poner una etiqueta.'),
    'The label could not be made.': ("No s'ha pogut fer l'etiqueta.", 'No se ha podido hacer la etiqueta.'),
    'Label «{name}» added.': ('Etiqueta «{name}» afegida.', 'Etiqueta «{name}» añadida.'),
    'Label added: write what it says.': ('Etiqueta afegida: escriu què diu.', 'Etiqueta añadida: escribe qué dice.'),
    'Click the model to put a label · Esc = done': ('Clica el model per posar una etiqueta · Esc = acabat', 'Pulsa el modelo para poner una etiqueta · Esc = hecho'),
    'Placing the labels…': ('Col·locant les etiquetes…', 'Colocando las etiquetas…'),
    'The label «{name}» is not seen from any point: it does not appear in the visit.': ("L'etiqueta «{name}» no es veu des de cap punt: no surt a la visita.", 'La etiqueta «{name}» no se ve desde ningún punto: no sale en la visita.'),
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
