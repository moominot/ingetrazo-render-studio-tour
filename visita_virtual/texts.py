# SPDX-License-Identifier: GPL-3.0-or-later
"""The extension's words: English in the code, Catalan and Spanish here."""
from __future__ import annotations

LANGUAGE = lambda: "en"  # noqa: E731 - setup() points it at IngeTrazo's

#: English -> (Catalan, Spanish)
_TABLE = {
    # panel and menu
    "Render Studio 360 Tour": ("Render Studio 360 Tour", "Render Studio 360 Tour"),
    "Render Studio 360 Tour…": ("Render Studio 360 Tour…", "Render Studio 360 Tour…"),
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
    # points
    "Points": ("Punts", "Puntos"),
    "Name": ("Nom", "Nombre"),
    "Point {n}": ("Punt {n}", "Punto {n}"),
    "Text shown with this view": ("Text que es mostra amb aquesta vista", "Texto que se muestra con esta vista"),
    "Eye height": ("Alçada d'ull", "Altura de ojo"),
    "Links from this point (click to change)": ("Enllaços des d'aquest punt (clica per canviar)", "Enlaces desde este punto (clic para cambiar)"),
    "Half ticked: automatic (the points seen from here). Ticked: always linked. Empty: never linked.": (
        "A mitges: automàtic (els punts que es veuen des d'aquí). Marcat: sempre enllaçat. Buit: mai enllaçat.",
        "A medias: automático (los puntos que se ven desde aquí). Marcado: siempre enlazado. Vacío: nunca enlazado."),
    "Automatic: BIM doors and layers named door, porta, puerta…": ("Automàtic: portes BIM i etiquetes que es diuen porta, door, puerta…", "Automático: puertas BIM y etiquetas llamadas porta, door, puerta…"),
    "Doors": ("Portes", "Puertas"),
    "Scene": ("Escena", "Escena"),
    "The scene this point is. Choose another one to link the point to it (it takes the point's name, text, zone and links, and the eye of that scene); the scene it leaves stays in the Scenes tab as a plain scene.": (
        "L'escena que és aquest punt. Tria'n una altra per vincular-hi el punt (n'agafa el nom, el text, la zona i els enllaços, i l'ull d'aquella escena); l'escena que deixa es queda a la pestanya Escenes com una escena normal.",
        "La escena que es este punto. Elige otra para vincular el punto a ella (toma el nombre, el texto, la zona y los enlaces, y el ojo de esa escena); la escena que deja se queda en la pestaña Escenas como una escena normal."),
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
    "Show map": ("Mostra el mapa", "Mostrar el mapa"),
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
    'Links from here': ("Enllaços des d'aquí", 'Enlaces desde aquí'),
    'Click a point to change how it is linked from here: Automatic (a link when it is seen from here and not too far), Always (a link whatever is between) or Never.': ("Clica un punt per canviar com s'enllaça des d'aquí: Automàtic (hi ha enllaç si es veu des d'aquí i no és massa lluny), Sempre (enllaç passi el que passi) o Mai.", 'Pulsa un punto para cambiar cómo se enlaza desde aquí: Automático (hay enlace si se ve desde aquí y no está muy lejos), Siempre (enlace pase lo que pase) o Nunca.'),
    'Automatic': ('Automàtic', 'Automático'),
    'Always': ('Sempre', 'Siempre'),
    'Never': ('Mai', 'Nunca'),
    '{d} m': ('{d} m', '{d} m'),
    '{d} m, too far': ('{d} m, massa lluny', '{d} m, demasiado lejos'),
    'Show': ('Mostra', 'Muestra'),
    '{n} point': ('{n} punt', '{n} punto'),
    '{n} points': ('{n} punts', '{n} puntos'),
    '{n} map': ('{n} mapa', '{n} mapa'),
    '{n} maps': ('{n} mapes', '{n} mapas'),
    'Click to see the progress window again.': ('Clica per tornar a veure la finestra de progrés.', 'Pulsa para volver a ver la ventana de progreso.'),
    'Working in the background. Click to see it.': ('Treballant en segon pla. Clica per veure-ho.', 'Trabajando en segundo plano. Pulsa para verlo.'),
    'Hide': ('Amaga', 'Oculta'),
    'Close this window: the work goes on and the panel shows how far it is. Click the message or the bar there to see this window again.': ('Tanca aquesta finestra: la feina continua i el tauler mostra com va. Clica el missatge o la barra del tauler per tornar-la a veure.', 'Cierra esta ventana: el trabajo continúa y el panel muestra cómo va. Pulsa el mensaje o la barra del panel para volver a verla.'),
    'Stop making the visit. What was already rendered is kept for next time.': ("Atura la visita. El que ja s'havia renderitzat es guarda per a la propera vegada.", 'Detén la visita. Lo que ya se había renderizado se guarda para la próxima vez.'),
    'Cancel the visit? It has been working for {time}. What was already rendered is kept for next time.': ("Cancel·lar la visita? Fa {time} que treballa. El que ja s'ha renderitzat es guarda per a la propera vegada.", '¿Cancelar la visita? Lleva {time} trabajando. Lo que ya se ha renderizado se guarda para la próxima vez.'),
    'It goes on if you hide this window. Do not edit the model meanwhile: it is being exported.': ("Continua si amagues aquesta finestra. No toquis el model mentrestant: s'està exportant.", 'Continúa si ocultas esta ventana. No toques el modelo mientras tanto: se está exportando.'),
    'The map {name} could not be drawn: {error}': ("No s'ha pogut dibuixar el mapa {name}: {error}", 'No se ha podido dibujar el mapa {name}: {error}'),
    "On the map {name} these points are outside its view and are left off it: {names}. Widen the map's view to show them.": (
        "Al mapa {name} aquests punts són fora de la seva vista i no hi surten: {names}. Amplia la vista del mapa per mostrar-los.",
        'En el mapa {name} estos puntos quedan fuera de su vista y no aparecen: {names}. Amplía la vista del mapa para mostrarlos.'),
    "Store what you wrote (Ctrl+Enter).": ("Desa el que has escrit (Ctrl+Retorn).", "Guarda lo que has escrito (Ctrl+Retorno)."),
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
    'Bulleted list': ('Llista amb punts', 'Lista con puntos'),
    'Link': ('Enllaç', 'Enlace'),
    "The icon the label has in the visit.": ("La icona que l'etiqueta té a la visita.", 'El icono que la etiqueta tiene en la visita.'),
    'How the text will look in the visit.': ('Com es veurà el text a la visita.', 'Cómo se verá el texto en la visita.'),
    'Done': ('Fet', 'Hecho'),
    'Close this window (Ctrl+Enter). What you wrote is kept.': ('Tanca aquesta finestra (Ctrl+Intro). El que has escrit es guarda.', 'Cierra esta ventana (Ctrl+Intro). Lo que has escrito se guarda.'),
    'Add a picture from a file (a picture on the clipboard can be pasted with Ctrl+V).': ('Afegeix una imatge d\'un fitxer (una imatge del porta-retalls es pot enganxar amb Ctrl+V).', 'Añade una imagen de un archivo (una imagen del portapapeles se puede pegar con Ctrl+V).'),
    'Add a picture': ('Afegeix una imatge', 'Añade una imagen'),
    'Pictures': ('Imatges', 'Imágenes'),
    'That picture could not be added.': ("No s'ha pogut afegir aquesta imatge.", 'No se ha podido añadir esta imagen.'),
    'Describe the picture': ('Descriu la imatge', 'Describe la imagen'),
    'What the picture shows (read by screen readers, and shown if it cannot load).': ('Què mostra la imatge (la llegeixen els lectors de pantalla i es veu si no es pot carregar).', 'Qué muestra la imagen (la leen los lectores de pantalla y se ve si no se puede cargar).'),
    'Remove the picture': ('Treu la imatge', 'Quita la imagen'),
    'The labels weigh {mb} MB in the page. Use fewer or smaller pictures.': ('Les etiquetes pesen {mb} MB a la pàgina. Fes servir menys imatges o més petites.', 'Las etiquetas pesan {mb} MB en la página. Usa menos imágenes o más pequeñas.'),
    'Placing the labels…': ('Col·locant les etiquetes…', 'Colocando las etiquetas…'),
    'The label «{name}» is not seen from any point: it does not appear in the visit.': ("L'etiqueta «{name}» no es veu des de cap punt: no surt a la visita.", 'La etiqueta «{name}» no se ve desde ningún punto: no sale en la visita.'),
    # zones
    "Click the floor of the model to put a point.": (
        "Clica el terra del model per posar un punt.", "Pulsa el suelo del modelo para poner un punto."),
    "Click the floor to put a point · drag to say where it looks · Esc = done": (
        "Clica el terra per posar un punt · arrossega per dir cap on mira · Esc = fet",
        "Pulsa el suelo para poner un punto · arrastra para decir hacia dónde mira · Esc = hecho"),
    "Add a point of the virtual visit: click the floor.": (
        "Afegeix un punt de la visita virtual: clica el terra.",
        "Añade un punto de la visita virtual: pulsa el suelo."),
    "Maps made for the zones that had none: {names}.": (
        "Mapes fets per a les zones que no en tenien: {names}.", "Mapas hechos para las zonas que no tenían: {names}."),
    "Zones": ("Zones", "Zonas"),
    "Zone": ("Zona", "Zona"),
    "Zone {n}": ("Zona {n}", "Zona {n}"),
    "Map {zone}": ("Mapa {zone}", "Mapa {zone}"),
    "No zone": ("Sense zona", "Sin zona"),
    "Zone name": ("Nom de la zona", "Nombre de la zona"),
    "OK": ("D'acord", "Aceptar"),
    "Edit point": ("Edita el punt", "Edita el punto"),
    "Edit zone": ("Edita la zona", "Edita la zona"),
    "Use scene": ("Fes servir una escena", "Usar una escena"),
    "Make isometric map": ("Fes un mapa isomètric", "Hacer un mapa isométrico"),
    "Map: every point": ("Mapa: tots els punts", "Mapa: todos los puntos"),
    "Map: only this zone's": ("Mapa: només els d'aquesta zona", "Mapa: solo los de esta zona"),
    "Not a map any more": ("Deixa de ser un mapa", "Deja de ser un mapa"),
    "The zone could not be made.": ("No s'ha pogut fer la zona.", "No se ha podido hacer la zona."),
    "Zone added. The points you add now go to it.": (
        "Zona afegida. Els punts que afegeixis ara hi aniran.",
        "Zona añadida. Los puntos que añadas ahora irán a ella."),
    "Remove this zone? Its scenes stay, without a zone.": (
        "Vols treure aquesta zona? Les escenes es queden, sense zona.",
        "¿Quitar esta zona? Las escenas se quedan, sin zona."),
    "Add a zone to the visit (a folder in the Scenes tab).": (
        "Afegeix una zona a la visita (una carpeta a la pestanya Escenes).",
        "Añade una zona a la visita (una carpeta en la pestaña Escenas)."),
    "Colour of the zone: click for the next one.": (
        "Color de la zona: clica per al següent.", "Color de la zona: pulsa para el siguiente."),
    "The zone this point belongs to: its scene goes to that zone's folder.": (
        "La zona d'aquest punt: la seva escena va a la carpeta d'aquesta zona.",
        "La zona de este punto: su escena va a la carpeta de esa zona."),
    "Eye height of the point, above its floor. The points you add next take it too.": (
        "Alçada d'ull del punt, sobre el seu terra. Els punts que afegeixis després la prendran.",
        "Altura de ojo del punto, sobre su suelo. Los puntos que añadas después la tomarán."),
    "Extra layers the links see through, separated by commas (what is tagged IfcDoor in the BIM panel always is): a closed door is a way between two points, not a wall. The panoramas still show it. It is a setting of the whole visit.": (
        "Etiquetes (capes) extra que els enllaços travessen, separades per comes (el que està marcat IfcDoor al tauler BIM sempre ho fa): una porta tancada és un pas entre dos punts, no una paret. Els panorames la mostren igualment. És un ajust de tota la visita.",
        "Etiquetas (capas) extra que los enlaces atraviesan, separadas por comas (lo marcado IfcDoor en el panel BIM siempre lo hace): una puerta cerrada es un paso entre dos puntos, no una pared. Los panoramas la muestran igualmente. Es un ajuste de toda la visita."),
    "The zones of the visit and their points, in the order of the page. Drag to reorder, or to move a point to another zone. Double click: rename a zone, edit a point. Map column: on a zone, its map; on a point, whether it shows on the map of the zone you work on.": (
        "Les zones de la visita i els seus punts, en l'ordre de la pàgina. Arrossega per reordenar, o per passar un punt a una altra zona. Doble clic: canvia el nom d'una zona, edita un punt. Columna del mapa: en una zona, el seu mapa; en un punt, si surt al mapa de la zona amb què treballes.",
        "Las zonas de la visita y sus puntos, en el orden de la página. Arrastra para reordenar, o para pasar un punto a otra zona. Doble clic: cambia el nombre de una zona, edita un punto. Columna del mapa: en una zona, su mapa; en un punto, si sale en el mapa de la zona con la que trabajas."),
    "Edit the selected point (name, zone, eye height, text, links, doors) or zone (name, colour).": (
        "Edita el punt seleccionat (nom, zona, alçada d'ull, text, enllaços, portes) o la zona (nom, color).",
        "Edita el punto seleccionado (nombre, zona, altura de ojo, texto, enlaces, puertas) o la zona (nombre, color)."),
    "The 3D view goes to the eye of the selected point, or to the map of the selected zone.": (
        "La vista 3D va a l'ull del punt seleccionat, o al mapa de la zona seleccionada.",
        "La vista 3D va al ojo del punto seleccionado, o al mapa de la zona seleccionada."),
    "Delete the selected point and its scene, or the selected zone (its scenes stay, without a zone). Undo brings it back.": (
        "Esborra el punt seleccionat i la seva escena, o la zona seleccionada (les escenes es queden, sense zona). Desfés ho recupera.",
        "Borra el punto seleccionado y su escena, o la zona seleccionada (las escenas se quedan, sin zona). Deshacer lo recupera."),
    "Map of the zone: click to show it, make it or choose another scene.": (
        "Mapa de la zona: clica per mostrar-lo, fer-ne un o triar una altra escena.",
        "Mapa de la zona: pulsa para mostrarlo, hacer uno o elegir otra escena."),
    "This zone has no map yet: click to make one or choose a scene.": (
        "Aquesta zona encara no té mapa: clica per fer-ne un o triar una escena.",
        "Esta zona aún no tiene mapa: pulsa para hacer uno o elegir una escena."),
    "This zone has no map yet: use the map button of the zone.": (
        "Aquesta zona encara no té mapa: fes servir el botó de mapa de la zona.",
        "Esta zona aún no tiene mapa: usa el botón de mapa de la zona."),
    "The zone «{name}» has no map yet.": ("La zona «{name}» encara no té mapa.", "La zona «{name}» aún no tiene mapa."),
    "On the map of «{name}»: click to hide it.": (
        "Al mapa de «{name}»: clica per amagar-lo.", "En el mapa de «{name}»: pulsa para ocultarlo."),
    "Not on the map of «{name}»: click to show it.": (
        "No és al mapa de «{name}»: clica per mostrar-lo.", "No está en el mapa de «{name}»: pulsa para mostrarlo."),
    "A scene seen from above in isometric, with the model cut at the eye height of the zone.": (
        "Una escena vista des de dalt en isomètric, amb el model tallat a l'alçada d'ull de la zona.",
        "Una escena vista desde arriba en isométrico, con el modelo cortado a la altura de ojo de la zona."),
    'About the visit': (
        'Sobre la visita',
        'Sobre la visita'),
    'Add a point to the selected zone: click the floor of the model, drag to say where it looks.': (
        'Afegeix un punt a la zona seleccionada: clica el terra del model i arrossega per dir cap on mira.',
        'Añade un punto a la zona seleccionada: haz clic en el suelo del modelo y arrastra para decir hacia dónde mira.'),
    'Click the map icon of a point to show it on this map or not; the one of a zone, for all its points.': (
        "Clica la icona de mapa d'un punt per mostrar-lo o no en aquest mapa; la d'una zona, per a tots els seus punts.",
        'Pulsa el icono de mapa de un punto para mostrarlo o no en este mapa; el de una zona, para todos sus puntos.'),
    'Delete the selected point and its scene, label, or zone (its scenes stay, without a zone). Undo brings it back.': (
        "Esborra el punt seleccionat i la seva escena, l'etiqueta o la zona (les escenes es queden, sense zona). Desfés ho recupera.",
        'Borra el punto seleccionado y su escena, la etiqueta o la zona (las escenas se quedan, sin zona). Deshacer lo recupera.'),
    'Edit label': (
        "Edita l'etiqueta",
        'Edita la etiqueta'),
    'Edit the selected point (name, zone, eye height, text, links, doors), zone (name, colour) or label (text, icon, pictures).': (
        "Edita el punt seleccionat (nom, zona, alçada de l'ull, text, enllaços, portes), la zona (nom, color) o l'etiqueta (text, icona, imatges).",
        'Edita el punto seleccionado (nombre, zona, altura del ojo, texto, enlaces, puertas), la zona (nombre, color) o la etiqueta (texto, icono, imágenes).'),
    'Hidden: click to show it.': (
        'Amagada: clica per mostrar-la.',
        'Oculta: haz clic para mostrarla.'),
    "Some points cannot be joined: every link between the groups is set to Never.": (
        "Hi ha punts que no es poden unir: tots els enllaços entre els grups estan posats a Mai.",
        "Hay puntos que no se pueden unir: todos los enlaces entre los grupos están en Nunca."),
    "«{a}» and «{b}» do not see each other: they were linked, as the nearest pair, so that every point can be reached.": (
        "«{a}» i «{b}» no es veuen: s'han enllaçat, com a parella més propera, perquè es pugui arribar a tots els punts.",
        "«{a}» y «{b}» no se ven: se han enlazado, como pareja más cercana, para que se pueda llegar a todos los puntos."),
    "«{a}» cannot be reached from «{b}» by the links (some are set to Never).": (
        "No es pot arribar a «{a}» des de «{b}» pels enllaços (n'hi ha de posats a Mai).",
        "No se puede llegar a «{a}» desde «{b}» por los enlaces (hay algunos en Nunca)."),
    'Manual…': (
        'Manual…',
        'Manual…'),
    'Map of «{name}»': (
        'Mapa de «{name}»',
        'Mapa de «{name}»'),
    'Not seen': (
        'Sense veure',
        'Sin ver'),
    'Preview': (
        'Vista prèvia',
        'Vista previa'),
    'Shown in the 3D view and in the page: click to hide it.': (
        'Visible a la vista 3D i a la pàgina: clica per amagar-la.',
        'Visible en la vista 3D y en la página: haz clic para ocultarla.'),
    'Subtitle and text of the visit.': (
        'Subtítol i text de la visita.',
        'Subtítulo y texto de la visita.'),
    'Text of the visit': (
        'Text de la visita',
        'Texto de la visita'),
    'The 3D view goes to the eye of the selected point, to the map of the selected zone or to the selected label.': (
        "La vista 3D va a l'ull del punt seleccionat, al mapa de la zona seleccionada o a l'etiqueta seleccionada.",
        'La vista 3D va al ojo del punto seleccionado, al mapa de la zona seleccionada o a la etiqueta seleccionada.'),
    'The visit is a single HTML file. The gyroscope, Cardboard and VR only work if the HTML is served over https (for example GitHub Pages), not by opening the local file or over http.': (
        "La visita és un sol fitxer HTML. El giroscopi, Cardboard i la VR només funcionen si l'HTML es serveix per https (per exemple GitHub Pages), no obrint el fitxer local ni per http.",
        'La visita es un solo archivo HTML. El giroscopio, Cardboard y la RV solo funcionan si el HTML se sirve por https (por ejemplo GitHub Pages), no abriendo el archivo local ni por http.'),
    'The zones of the visit, their points and the labels each point sees, in the order of the page. Drag to reorder, or to move a point to another zone. Double click: rename a zone, edit a point or a label. Right column: on a zone, its map; on a point, whether it shows on the map of the zone you work on; on a label, whether it is shown (eye).': (
        "Les zones de la visita, els seus punts i les etiquetes que veu cada punt, en l'ordre de la pàgina. Arrossega per reordenar o per moure un punt a una altra zona. Doble clic: canvia el nom d'una zona, edita un punt o una etiqueta. Columna de la dreta: en una zona, el seu mapa; en un punt, si surt al mapa de la zona on treballes; en una etiqueta, si es mostra (ull).",
        'Las zonas de la visita, sus puntos y las etiquetas que ve cada punto, en el orden de la página. Arrastra para reordenar o para mover un punto a otra zona. Doble clic: cambia el nombre de una zona, edita un punto o una etiqueta. Columna de la derecha: en una zona, su mapa; en un punto, si sale en el mapa de la zona en que trabajas; en una etiqueta, si se muestra (ojo).'),
    'Title of the visit.': (
        'Títol de la visita.',
        'Título de la visita.'),
    'What the visit is and where it works.': (
        'Què és la visita i on funciona.',
        'Qué es la visita y dónde funciona.'),
    "Adjust the look with Render Studio's preview: the style, the lights and the materials of the selected point (from its eye) or of the selected zone's map. It is not a preview of the final result. Select one of them first; the window has its own button to keep what you set.": (
        "Ajusta l'aspecte amb la vista prèvia de Render Studio: l'estil, les llums i els materials del punt seleccionat (des del seu ull) o del mapa de la zona seleccionada. No és una vista prèvia del resultat final. Selecciona'n un abans; la finestra té el seu propi botó per desar el que has ajustat.",
        "Ajusta el aspecto con la vista previa de Render Studio: el estilo, las luces y los materiales del punto seleccionado (desde su ojo) o del mapa de la zona seleccionada. No es una vista previa del resultado final. Selecciona uno antes; la ventana tiene su propio botón para guardar lo que has ajustado."),
    "Render Studio's preview is open: change the scene, the lights and the materials.": (
        "La vista prèvia de Render Studio és oberta: modifica l'escena, les llums i els materials.",
        "La vista previa de Render Studio está abierta: modifica la escena, las luces y los materiales."),
    "Save the point's settings": (
        'Desa els ajustos del punt',
        'Guarda los ajustes del punto'),
    'The point takes what you set here: style, light, materials and, if you moved, the view. It stays a 360° panorama. Closing the window without saving undoes the changes.': (
        "El punt agafa el que has ajustat aquí: estil, llum, materials i, si t'has mogut, la vista. Continua sent un panorama 360°. Si tanques la finestra sense desar, es desfan els canvis.",
        'El punto toma lo que has ajustado aquí: estilo, luz, materiales y, si te has movido, la vista. Sigue siendo un panorama 360°. Si cierras la ventana sin guardar, se deshacen los cambios.'),
    "Set the sky, the light and the materials, then press «Save the point's settings».": (
        'Ajusta el cel, la llum i els materials i prem «Desa els ajustos del punt».',
        'Ajusta el cielo, la luz y los materiales y pulsa «Guarda los ajustes del punto».'),
    "Save the map's settings": (
        'Desa els ajustos del mapa',
        'Guarda los ajustes del mapa'),
    "The map takes what you set here: style, light, materials and, if you moved, the view. Closing the window without saving undoes the changes.": (
        "El mapa agafa el que has ajustat aquí: estil, llum, materials i, si t'has mogut, la vista. Si tanques la finestra sense desar, es desfan els canvis.",
        'El mapa toma lo que has ajustado aquí: estilo, luz, materiales y, si te has movido, la vista. Si cierras la ventana sin guardar, se deshacen los cambios.'),
    "Set the sky, the light and the materials, then press «Save the map's settings».": (
        'Ajusta el cel, la llum i els materials i prem «Desa els ajustos del mapa».',
        'Ajusta el cielo, la luz y los materiales y pulsa «Guarda los ajustes del mapa».'),
    "The scene of that map is gone.": (
        "L'escena d'aquest mapa ja no hi és.",
        'La escena de este mapa ya no existe.'),
    "The settings of the map could not be saved.": (
        'No s\'han pogut desar els ajustos del mapa.',
        'No se han podido guardar los ajustes del mapa.'),
    "«{name}» updated: view, layers, style and light of the map.": (
        '«{name}» actualitzat: vista, capes, estil i llum del mapa.',
        '«{name}» actualizado: vista, capas, estilo y luz del mapa.'),
    'Save the changes?': (
        'Vols desar els canvis?',
        '¿Guardar los cambios?'),
    'Save the changes of «{name}»?': (
        'Vols desar els canvis de «{name}»?',
        '¿Guardar los cambios de «{name}»?'),
    'Save and close': (
        'Desa i tanca',
        'Guardar y cerrar'),
    'Discard': (
        'Descarta',
        'Descartar'),
    'The scene of that point is gone.': (
        "L'escena d'aquest punt ja no hi és.",
        'La escena de ese punto ya no está.'),
    'The settings of the point could not be saved.': (
        "No s'han pogut desar els ajustos del punt.",
        'No se han podido guardar los ajustes del punto.'),
    'Write what the label says: this is how it will look in the visit. Enter makes a new line; Ctrl+Enter closes the window. HTML that you paste is converted to what a label admits.': ("Escriu què diu l'etiqueta: així és com es veurà a la visita. Intro fa una línia nova; Ctrl+Intro tanca la finestra. L'HTML que enganxis es converteix al que admet una etiqueta.", 'Escribe qué dice la etiqueta: así se verá en la visita. Intro hace una línea nueva; Ctrl+Intro cierra la ventana. El HTML que pegues se convierte a lo que admite una etiqueta.'),
    'HTML pasted: only what a label admits was kept.': ("HTML enganxat: només s'ha conservat el que admet una etiqueta.", 'HTML pegado: solo se ha conservado lo que admite una etiqueta.'),
    'Title': ('Títol', 'Título'),
    'Bold (Ctrl+B)': ('Negreta (Ctrl+B)', 'Negrita (Ctrl+B)'),
    'Italic (Ctrl+I)': ('Cursiva (Ctrl+I)', 'Cursiva (Ctrl+I)'),
    'Underline (Ctrl+U)': ('Subratllat (Ctrl+U)', 'Subrayado (Ctrl+U)'),
    'Clear the format of the selection': ('Neteja el format de la selecció', 'Limpia el formato de la selección'),
    'Numbered list': ('Llista numerada', 'Lista numerada'),
    'Video: a link to YouTube, Vimeo or a .mp4/.webm file': ('Vídeo: un enllaç a YouTube, Vimeo o a un fitxer .mp4/.webm', 'Vídeo: un enlace a YouTube, Vimeo o a un archivo .mp4/.webm'),
    'Address of the link (empty: take the link off)': ("Adreça de l'enllaç (buida: treu l'enllaç)", 'Dirección del enlace (vacía: quita el enlace)'),
    'Video': ('Vídeo', 'Vídeo'),
    'Address of the video (YouTube, Vimeo or a .mp4/.webm file, https)': ('Adreça del vídeo (YouTube, Vimeo o un fitxer .mp4/.webm, https)', 'Dirección del vídeo (YouTube, Vimeo o un archivo .mp4/.webm, https)'),
    'A link must start with http://, https:// or mailto:.': ('Un enllaç ha de començar per http://, https:// o mailto:.', 'Un enlace debe empezar por http://, https:// o mailto:.'),
    'Only https links to YouTube, Vimeo or a .mp4/.webm file can be used as a video.': ('Només es poden posar com a vídeo enllaços https a YouTube, Vimeo o a un fitxer .mp4/.webm.', 'Solo se pueden poner como vídeo enlaces https a YouTube, Vimeo o a un archivo .mp4/.webm.'),
    'A label can hold up to {n} videos.': ('Una etiqueta pot tenir fins a {n} vídeos.', 'Una etiqueta puede tener hasta {n} vídeos.'),
    'Add a zone (a floor or an area).': ('Crea una zona (una planta o un àmbit).', 'Crea una zona (una planta o un ámbito).'),
    'Add points: click the floor and drag to aim.': ('Posa punts: clica el terra i arrossega per orientar.', 'Pon puntos: haz clic en el suelo y arrastra para orientar.'),
    'Optional: labels, and a map for each zone.': ('Opcional: etiquetes i un mapa per zona.', 'Opcional: etiquetas y un mapa por zona.'),
    'Press «Generate» and share the file.': ('Prem «Genera» i comparteix el fitxer.', 'Pulsa «Generar» y comparte el archivo.'),
    'A 360° visit of your model, in a single HTML file.': ('Una visita 360° del teu model en un sol fitxer HTML.', 'Una visita 360° de tu modelo en un solo archivo HTML.'),
    # the actions
    'Action': ('Acció', 'Acción'),
    'Add action': ('Afegeix una acció', 'Añade una acción'),
    'Option {n}': ('Opció {n}', 'Opción {n}'),
    'The option «{option}» of «{name}» has no scene: it is left out.': ("L'opció «{option}» de «{name}» no té escena: queda fora.", 'La opción «{option}» de «{name}» no tiene escena: queda fuera.'),
    'The action «{name}» has only one option: it does not appear in the visit.': ("L'acció «{name}» només té una opció: no surt a la visita.", 'La acción «{name}» solo tiene una opción: no sale en la visita.'),
    'The action «{name}» is not seen from «{point}»: its button floats in front of what hides it.': ("L'acció «{name}» no es veu des de «{point}»: el botó sura davant del que la tapa.", 'La acción «{name}» no se ve desde «{point}»: el botón flota delante de lo que la tapa.'),
    'Lights': ('Llums', 'Luces'),
    'Sun and time of day': ('Sol i hora del dia', 'Sol y hora del día'),
    'Furniture': ('Mobiliari', 'Mobiliario'),
    'Materials': ('Materials', 'Materiales'),
    'Plants': ('Plantes', 'Plantas'),
    'Other': ('Altres', 'Otros'),
    'Click the model to put the button of the action · Esc = done': ("Clica el model per posar-hi el botó de l'acció · Esc = fet", 'Haz clic en el modelo para poner el botón de la acción · Esc = listo'),
    'Action of «{name}»': ('Acció de «{name}»', 'Acción de «{name}»'),
    'Lights, furniture, time of day…': ('Llums, mobiliari, hora del dia…', 'Luces, mobiliario, hora del día…'),
    "Always, or only while an option of another action of this point is shown: with «No furniture», an action that switches the lights. It then starts from that option's picture.": ("Sempre, o només mentre es mostra una opció d'una altra acció d'aquest punt: amb «Sense mobles», una acció que encén i apaga els llums. Llavors parteix de la imatge d'aquella opció.", 'Siempre, o solo mientras se muestra una opción de otra acción de este punto: con «Sin muebles», una acción que enciende y apaga las luces. Entonces parte de la imagen de esa opción.'),
    'Only with «{name}: {option}»': ('Només amb «{name}: {option}»', 'Solo con «{name}: {option}»'),
    'Shows': ('Es mostra', 'Se muestra'),
    'Add option': ('Afegeix una opció', 'Añade una opción'),
    'Remove this option (its scene stays in the Scenes tab).': ('Treu aquesta opció (la seva escena es queda a la pestanya Escenes).', 'Quita esta opción (su escena se queda en la pestaña Escenas).'),
    'What is already shown': ('El que ja es mostra', 'Lo que ya se muestra'),
    'New scene (a copy to adjust)': ('Escena nova (una còpia per ajustar)', 'Escena nueva (una copia para ajustar)'),
    'Add an action to the selected point: click the surface where its button goes. It changes the panorama without moving: lights on or off, another furniture, another hour.': ("Afegeix una acció al punt seleccionat: clica la superfície on va el botó. Canvia el panorama sense moure's: llums encesos o apagats, un altre mobiliari, una altra hora.", 'Añade una acción al punto seleccionado: haz clic en la superficie donde va el botón. Cambia el panorama sin moverse: luces encendidas o apagadas, otro mobiliario, otra hora.'),
    'The action could not be saved.': ("No s'ha pogut desar l'acció.", 'No se ha podido guardar la acción.'),
    'Action removed. The scenes of its options stay in the Scenes tab.': ('Acció treta. Les escenes de les seves opcions es queden a la pestanya Escenes.', 'Acción quitada. Las escenas de sus opciones se quedan en la pestaña Escenas.'),
    'The scene of that option is gone.': ("L'escena d'aquesta opció ja no hi és.", 'La escena de esta opción ya no está.'),
    'You are at the eye of «{name}», with «{option}».': ("Ets a l'ull de «{name}», amb «{option}».", 'Estás en el ojo de «{name}», con «{option}».'),
    '«{name}» updated: layers, objects, light and style of the option.': ("«{name}» actualitzada: capes, objectes, llum i estil de l'opció.", '«{name}» actualizada: capas, objetos, luz y estilo de la opción.'),
    'Click on the model: there is nothing there to put the button on.': ('Clica sobre el model: aquí no hi ha res on posar el botó.', 'Haz clic sobre el modelo: ahí no hay nada donde poner el botón.'),
    'Action added. Select each option in the tree, adjust the model or the light and press the update button.': ("Acció afegida. Selecciona cada opció a l'arbre, ajusta el model o la llum i prem el botó d'actualitzar.", 'Acción añadida. Selecciona cada opción en el árbol, ajusta el modelo o la luz y pulsa el botón de actualizar.'),
    'What is already shown: it has no scene of its own.': ('El que ja es mostra: no té escena pròpia.', 'Lo que ya se muestra: no tiene escena propia.'),
    'Its scene is gone: edit the action and choose another one.': ("La seva escena ja no hi és: edita l'acció i tria'n una altra.", 'Su escena ya no está: edita la acción y elige otra.'),
    'The settings of the option could not be saved.': ("No s'han pogut desar els ajustos de l'opció.", 'No se han podido guardar los ajustes de la opción.'),
    "Save the option's settings": ("Desa els ajustos de l'opció", 'Guarda los ajustes de la opción'),
    'The option takes what you set here: style, light and materials. It is always seen from the eye of its point. Closing the window without saving undoes the changes.': ("L'opció pren el que ajustis aquí: estil, llum i materials. Sempre es veu des de l'ull del seu punt. Si tanques la finestra sense desar, els canvis es desfan.", 'La opción toma lo que ajustes aquí: estilo, luz y materiales. Siempre se ve desde el ojo de su punto. Si cierras la ventana sin guardar, los cambios se deshacen.'),
    'Options, all seen from this same point': ("Opcions, totes vistes des d'aquest mateix punt", 'Opciones, todas vistas desde este mismo punto'),
    'Its scene is gone': ('La seva escena ja no hi és', 'Su escena ya no está'),
    'The first option is what is already shown. Every other one is a scene of its own (layers, lights, hour, style), always seen from the eye of the point.': ("La primera opció és el que ja es mostra. Cada una de les altres és una escena pròpia (capes, llums, hora, estil), sempre vista des de l'ull del punt.", 'La primera opción es lo que ya se muestra. Cada una de las otras es una escena propia (capas, luces, hora, estilo), siempre vista desde el ojo del punto.'),
    'A new scene starts as a copy of the first option: select it in the tree afterwards, change what you want and press the update button. Or choose a scene you already have: only what it shows counts, its camera does not, the point of view stays.': ("Una escena nova comença com una còpia de la primera opció: després selecciona-la a l'arbre, canvia el que vulguis i prem el botó d'actualitzar. O tria una escena que ja tinguis: només compta el que mostra, no la seva càmera; el punt de vista es manté.", 'Una escena nueva empieza como una copia de la primera opción: después selecciónala en el árbol, cambia lo que quieras y pulsa el botón de actualizar. O elige una escena que ya tengas: solo cuenta lo que muestra, no su cámara; el punto de vista se mantiene.'),
    'Lift': ('Ascensor', 'Ascensor'),
    'Arrow': ('Fletxa', 'Flecha'),
    'Place': ('Lloc', 'Lugar'),
    'Bedroom': ('Dormitori', 'Dormitorio'),
    'Bathroom': ('Bany', 'Baño'),
    'Kitchen': ('Cuina', 'Cocina'),
    'Water': ('Aigua', 'Agua'),
    'This view is gone': ('Aquesta vista ja no hi és', 'Esta vista ya no está'),
    'The visit has no points yet': ('La visita encara no té punts', 'La visita todavía no tiene puntos'),
    'Button to another view of the visit: choose which one. Put several and you have a lift.': ("Botó cap a una altra vista de la visita: tria quina. Si n'hi poses diverses, tens un ascensor.", 'Botón hacia otra vista de la visita: elige cuál. Si pones varias, tienes un ascensor.'),
    'The label «{name}» links to a view that is gone: that button is left out.': ("L'etiqueta «{name}» enllaça amb una vista que ja no hi és: aquell botó queda fora.", 'La etiqueta «{name}» enlaza con una vista que ya no está: ese botón queda fuera.'),
}


def tr(text: str, /, **values) -> str:      # «/»: a text may have a hole called {text}
    try:
        lang = str(LANGUAGE() or "en").lower()[:2]
    except Exception:  # noqa: BLE001
        lang = "en"
    entry = _TABLE.get(text)
    if entry is not None and lang in ("ca", "es"):
        text = entry[0 if lang == "ca" else 1]
    return text.format(**values) if values else text
