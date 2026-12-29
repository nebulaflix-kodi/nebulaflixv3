# NebulaFlix

Skin estilo Netflix para Kodi 21 y 22, hecha para el complemento **Nebula**. Sirve igual en LibreELEC, Linux y Windows.

No incluye Nebula ni contenido, y no está relacionada con Netflix. Está basada en Estuary (phil65 y Team Kodi) y en la adaptación de The Lords Of Flix.

## Instalar

Hace falta Nebula instalado y configurado (ábrelo una vez y espera a que termine «Preparando tu catálogo»).

1. *Ajustes → Sistema → Complementos → Orígenes desconocidos*: activado.
2. *Ajustes → Complementos → Instalar desde un archivo zip* → `skin.nebulaflix-….zip` (carpeta `zips/skin.nebulaflix`). Cuando pregunte si quieres cambiar de skin, **Sí**.
3. Déjalo unos minutos en el Inicio: la primera vez se preparan las filas.

La skin instala sola lo que necesita: **NebulaFlix · Filas** (`plugin.video.nebulaflix`), que rellena el Inicio, y **Repositorio de NebulaFlix**, de donde Kodi saca las versiones nuevas.

## Actualizaciones

Solas: Kodi mira una vez al día, nunca mientras se está viendo algo, y la skin se recarga ya puesta al día. Hace falta que en *Ajustes → Sistema → Complementos → Actualizaciones* esté «Instalar actualizaciones automáticamente», que es como viene Kodi. No se pierde nada: progreso, Mi lista, títulos ocultos, notas ni clave.

## Qué hace

- **Todo sigue donde se dejó**, se lance desde donde se lance, también tras un apagón. Si se corta la conexión, vuelve a conectar y sigue.
- **Título destacado:** cada sección se abre con un título a pantalla completa que cambia cada 9 segundos, sacado de sus propias filas, con «Reproducir», «Más información» y «Mi lista» (con ✓ si ya está). En una serie, «Reproducir» pone el capítulo que toca. Con Derecha en el último botón se pasa al siguiente.
  En Inicio salen títulos del Top 10, uno del tipo «Porque has visto…» y otros de las filas. No repite lo que ya has visto y da más peso a lo nuevo y a lo mejor valorado.
- **Notas:** debajo de la sinopsis, IMDb, Rotten Tomatoes (RT, en %) y TMDB. Si falta alguna, no se ve. El servicio las va completando poco a poco: las de los títulos que faltan primero, y luego renueva lo reciente cada dos semanas y lo demás cada seis meses. Con clave de MDBList (gratuita) se renuevan IMDb y Rotten Tomatoes; sin ella, solo IMDb, con el fichero que IMDb publica para uso personal.
- **Textos:** el bloque de título, sinopsis y notas se apoya abajo, siempre a la misma distancia de la fila o de los botones. Si la sinopsis es corta o no hay, el título baja con ella y el aire queda arriba, sobre la imagen. Al pasar de título, el bloque se funde.
- **Sinopsis:** hasta 4 líneas en las filas y en el título destacado, 5 en la pantalla de series y 6 en la ficha. Si no cabe, a los tres segundos se desplaza sola hasta el final. El título destacado espera a que dé tiempo a leerla. Se puede quitar en *Ajustes → Diseño*.
- **Filas:** el título se queda fijo al moverse, y una flecha ‹ avisa de que hay carátulas a la izquierda.
- **Nuevos episodios:** etiqueta roja en las series que sigues (empezadas o en Mi lista) cuando Nebula añade capítulos posteriores. Dura tres semanas o hasta que los ves.
- **Seguir viendo:** tarjetas apaisadas con la barra de lo visto y cuánto queda («T1 E3 · Quedan 23 min»). «Quitar de Seguir viendo», en el menú contextual, lo hace Nebula y no borra por dónde ibas: si lo vuelves a ver, reaparece.
- **Quedan 5 capítulos:** cuando a la temporada que ves le faltan 5 capítulos o menos (contando el que toca), sale en la tarjeta de «Seguir viendo», en la lista de temporadas, al empezar el capítulo, con los mandos, en pausa y en el aviso de siguiente episodio. «Último capítulo» solo si TMDB confirma que la temporada acaba ahí; si no, «Último disponible».
- **¿Seguís ahí?:** tras tres capítulos seguidos sin tocar el mando, pregunta en el último minuto antes de poner otro. Si nadie contesta, para. Se puede quitar en *Ajustes → Diseño*.
- **Salvapantallas** (pensado para OLED): fondos del catálogo oscurecidos, con el título y la hora en una esquina distinta cada vez; a los diez minutos, negro con un reloj tenue que se mueve. También con el vídeo en pausa. Se activa solo la primera vez, si en Kodi estaba el de serie. Se quita en *Ajustes → Diseño*; el tiempo de espera, en *Ajustes → Interfaz → Salvapantallas* de Kodi.
- **Top 10:** con los números en grande.
- **Series:** una sola pantalla, con las temporadas a la izquierda y los capítulos a la derecha. El foco cae en el capítulo que toca. Atrás sale de la serie estés en la temporada que estés.
- **Ficha** («Más información» o «Ver ficha» en el menú contextual): a qué hora terminaría si se pone ahora, reproducir o continuar, capítulos, Mi lista, tráiler, elegir versión y «Más como esta»; de un título se pasa a otro y Atrás vuelve.
- **Búsqueda** (la lupa): por título, actor o director. Las personas salen a partir de la tercera letra. Las carátulas salen mientras se escribe, sin internet, en el catálogo que Nebula tiene en el equipo. Con mando se usan las letras; con teclado se escribe directamente (en Windows, nada más abrirla). «Más opciones» lleva a la de antes: buscador de Nebula, YouTube y búsqueda global.
- **Reproductor:** título y capítulo sobre la barra, tiempo que falta y, en pausa, qué se está viendo con su sinopsis y calidad. Los botones son los mismos.
- **Tráiler automático:** apagado de entrada. Con TMDB Helper y YouTube instalados, se activa en *Ajustes → Tráiler automático* eligiendo los segundos; suena en el título destacado y en el que tengas seleccionado en las filas.
- **Ajustes → Diseño:** quitar el título destacado, que no cambie solo, o volver al **diseño clásico** (el de la versión 4), que sigue entero.
- **Filtrar** (el icono junto a la lupa): se abre en la sección en la que estás. Por tipo, género, época, nota, calidad, sin ver y menos de dos horas. Se suman, y el número de títulos cambia al momento.
- **Calendario** (menú contextual de una serie): cuándo sale su próximo capítulo y los de las series que sigues. Las fechas se miran una vez al día, o al abrirlo si faltan.
- **No me interesa** (menú contextual): el título desaparece de las filas, del título destacado y de los filtros. Se recupera en *Ajustes → Diseño → Títulos ocultos*. La búsqueda sí lo encuentra.
- **Etiquetas de audio:** `ATMOS`, `ESPAÑOL 5.1`, `SOLO V.O.`… junto a la calidad. Si Nebula no trae el dato, no salen.
- **Elegir versión:** los enlaces del mismo tamaño van juntos, con español, inglés y tamaño en columnas. Si uno falla se prueba otro igual. Al continuar algo empezado, sigue con la misma versión sin preguntar.
- **Siguiente episodio:** además del aviso del final, un botón en los mandos del reproductor.
- **Temporizador de apagado:** la luna del reproductor o el menú de apagar: al acabar el capítulo, tras dos, o en 30, 60 o 90 minutos. Avisa un minuto antes y cualquier tecla lo cancela.
- **Logotipo** de cada película o serie en vez del texto, si TMDB lo tiene en español (o si se titula igual que el original).

## Secciones

Cada sección muestra arriba en grande el título seleccionado (fondo, sinopsis, año, calidad) y debajo sus filas.

**Al final de cada fila hay un «Más…»** que sigue donde acaba la fila: si la fila enseña 35 títulos, «Más…» empieza en el 36. En las filas al azar (Sorpréndeme) trae otra tanda nueva. No lo llevan los Top 10 ni el carrusel de Descubre, ni las filas que ya caben enteras.

| Sección | Al pulsarla abre en Nebula | Filas |
|---|---|---|
| Inicio | Menú principal de Nebula | Seguir viendo, Mi lista, Top 10 de películas y de series, lo mejor valorado en películas, series, dibujos, anime, documentales y 4K, lo más visto en dibujos, anime y documentales, y joyas al azar (16) |
| Estrenos | Películas por año | Por fecha de estreno: cine, series, dibujos, anime, documentales, 4K y cine por género (16) |
| Películas | Menú de películas | Estrenos, novedades, seguir viendo, lo más visto, mejor valoradas y 11 géneros (16) |
| Series | Menú de series | Estrenos, novedades, seguir viendo, lo más visto, mejor valoradas, géneros, telenovelas y realities (16) |
| Dibujos | Películas de dibujos | Películas y series, familia, infantiles y géneros (15) |
| Anime | Series anime | Series y películas, y sus géneros (16) |
| Documentales | Documentales | Películas y series, crimen real, historia, música, bélicos (11) |
| 4K | Películas en 4K | Recién llegadas, lo más visto, mejor valoradas y por género (14) |
| Sorpréndeme | Sorpréndeme de Nebula | Filas al azar por tipo y género; se renuevan cada hora (12) |
| Descubre | Series al azar | **Carrusel** a pantalla completa con títulos al azar que pasan solos cada 8 segundos. Si te quedas sobre «Descubre» en el menú, el carrusel arranca solo. |
| Mi lista | Mi lista de Nebula | Seguir viendo (todo), series que estás viendo, películas a medias, y tus películas y series guardadas en Mi lista (5) |

- **Mi lista** reúne lo que tienes a medias y lo que has marcado con «Añadir a Mi lista». Las dos cosas las guarda Nebula: no hay que configurar nada. Para añadir o quitar un título, usa el menú contextual (tecla C o mantener pulsado OK) sobre él: «Añadir o quitar de Mi lista».
- **Estrenos, Sorpréndeme y Mi lista se pueden ocultar** en *Ajustes de la skin → Personalización de widgets de Nebula*.
- **Descubre (carrusel):** en los ajustes de la skin eliges qué tipos de títulos entran (películas, dibujos, anime, documentales, música…). La música está desactivada de entrada.
- Hay más filas para añadir donde quieras en *Menús y widgets*, el gestor de la skin. Para usarlo hace falta Skin Shortcuts.
- **Ficha de Kodi** (tecla I): con «Más como esta» de Nebula. Al pulsar un título se reproduce; si es una serie, se abre.
- **Calidad e idioma** en las vistas y en la ficha (4K, HDR, códecs, castellano/inglés), con la información que da Nebula de cada enlace.
- **Búsqueda completa** («Más opciones»): películas y series con el buscador de Nebula (con su historial), más YouTube y la búsqueda global de Kodi.
- **Menú contextual:** el de Kodi con las opciones de Nebula. En las filas añade: elegir versión, «No me interesa», Mi lista, Más como esta e Ir a la serie.
- **Series:** al entrar en una serie desde NebulaFlix, cada capítulo lleva su nombre, su fecha de emisión, su sinopsis y su imagen, sacados de TMDB a través de TMDB Helper. Sin TMDB Helper salen como los da Nebula («Episodio 1», sin fecha). Los datos se piden en segundo plano en cuanto abres la serie, para todas sus temporadas, y se guardan una semana; si entras en una temporada antes de que lleguen, la lista sale con lo de Nebula y se completa sola unos segundos después. Se reproduce, se elige enlace y se marca como visto con Nebula, igual que siempre. En el menú contextual: «Marcar como visto / no visto» y «Marcar hasta aquí como visto» en los capítulos, y «Marcar temporada como vista / no vista» en las temporadas. Las series que se abren desde los menús propios de Nebula siguen saliendo como las da Nebula.
- **Reproductor:** al empezar un vídeo, entre las dos líneas rojas de arriba sale lo que estás viendo («Serie · 1x03 · capítulo» o la película), y la edad recomendada si el título la tiene. Lo mismo sale al pausar o con Info.
- **Siguiente episodio:** en los últimos 30 segundos de un capítulo (o el último 10 % si es corto) sale un aviso con el capítulo que sigue: «Ver ahora», «Cancelar» y una cuenta atrás que pasa sola al siguiente. Con «Cancelar» o Atrás el capítulo termina y no se pasa a otro. Si rebobinas, vuelve a salir. Solo aparece con el vídeo a pantalla completa y nunca en películas ni en el último capítulo. En los ajustes de la skin, «Aviso de siguiente episodio» permite elegir *Flix* (panel abajo a la derecha), *Notificación* (franja arriba) o *Desactivado* (entonces queda el diálogo propio de Nebula, al terminar el vídeo). Depende también de «Pasar al siguiente episodio automáticamente» en los ajustes de Nebula. El progreso, lo visto y el enlace los sigue llevando Nebula.
- **Idioma:** la primera vez que se abre la skin en un equipo, deja Kodi con el audio en español (si un vídeo trae varias pistas, elige la española) y los subtítulos solo forzados. Se hace una sola vez: si luego lo cambias en *Ajustes → Reproductor → Idioma*, la skin no lo vuelve a tocar. Qué **versión** de un título elige Nebula (cuando hay varias) es cosa de Nebula: en sus ajustes, pon «Si hay varias versiones → Preguntarme», o usa «Elegir versión…» del menú contextual.
- **Menú de apagado:** el botón de apagado solo abre el menú; no apaga ni sale de Kodi por sí solo. Apagar, Suspender, Reiniciar (cada uno solo si el equipo lo admite) y Temporizador, y «Salir de Kodi» solo en Windows.
- **Complementos:** cada categoría se carga solo al ponerte encima, y «Descargar» muestra los repositorios. Antes se cargaba todo a la vez, incluido el contenido completo de todos los repositorios, y por eso tardaba tanto.
- **Colores:** rojo y negro. Los demás temas de color siguen en los ajustes de la skin.
- **Rapidez:** al arrancar, todas las filas salen de una copia que ya está en el equipo y que Kodi lee sin ayuda de ningún complemento. Solo se piden al momento la fila en la que estás, «Seguir viendo» y «Mi lista»; las demás se quedan con su copia hasta que cambia el catálogo. NebulaFlix · Filas mantiene esas copias en segundo plano, junto con las carátulas y los fondos, y se aparta mientras navegas, mientras ves algo y mientras Nebula actualiza su catálogo. Las series, «Seguir viendo» y «Mi lista» también se guardan, pero su copia solo se usa si Nebula no ha escrito nada desde entonces: nunca salen atrasadas. Al pararte sobre una serie se va preparando, y al abrirla, también sus temporadas. **La primera sesión después de instalar es la lenta** (hay que pedirlo todo a Nebula): las filas van saliendo de una en una. Déjala unos minutos en el Inicio.
- **Filas al azar** (Sorpréndeme): cambian cada hora y cada vez que se cierra Kodi.
- **Filas siempre al día:** lo nuevo del catálogo aparece solo (las filas se renuevan cada hora, nunca mientras estás en el Inicio). «Seguir viendo» y «Mi lista» se actualizan al terminar un vídeo y al volver al Inicio desde Nebula.
- **Copia de seguridad** (en los ajustes de la skin): guarda la skin, Skin Shortcuts y los datos de Nebula (progreso y Mi lista). El catálogo no, porque Nebula lo descarga solo.

## Complementos de otros autores

Ninguno viene instalado ni hace falta. Si los instalas desde el repositorio oficial de Kodi, el menú contextual de las portadas (tecla C o mantener pulsado OK) añade sus opciones; si no están, esas opciones no aparecen.

- **Embuary Info:** «Ficha completa (Embuary Info)», con reparto con fotos, tráilers, colecciones, críticas y títulos similares. Se ve con las ventanas propias de la skin.
- **TMDB Helper:** «Listas relacionadas (TMDB Helper)», un menú de TMDB Helper con recomendaciones, similares, reparto, colecciones y más. Ojo: esas listas salen de TMDB, no de Nebula, así que sirven para descubrir títulos y buscarlos luego en Nebula, no para darle al play directamente.
- **Ver tráiler:** con TMDB Helper y el complemento de YouTube instalados, reproduce el tráiler del título: el de España; si no, el teaser de España, otro en español, el latino y, por último, el que haya. El país es el que diga TMDB, y TMDB Helper tiene que estar en español. Vale también para el tráiler automático. Si el título no tiene tráiler en TMDB, sale un aviso.
- **Embuary Helper:** se puede instalar sin problemas, pero esta skin no lo usa.
- **Skin Shortcuts:** opcional. Solo hace falta para cambiar el menú o las filas desde *Menús y widgets*.

Estas opciones usan el número de TMDB del título. Salen en películas y series, no en episodios sueltos.

Con **TMDB Helper** instalado (vale la versión 5, la del repositorio de Kodi, y la 6; si falta, se ofrece instalarlo una vez), además: nombre, fecha, sinopsis e imagen de los capítulos; logotipos de los títulos; calendario de próximos capítulos, y fotos en la búsqueda por persona. Sin él, esas cosas no salen y lo demás funciona igual.

## Qué hay en este repositorio

- `addons.xml`, `addons.xml.md5` y `zips/`: lo que lee Kodi. Los genera `fuente/publicar.py`; no se tocan a mano.
- `fuente/`: el código de la skin, de NebulaFlix · Filas y del repositorio, las herramientas y las pruebas.
- **[DESARROLLO.md](DESARROLLO.md)**: cómo funciona todo por dentro, cómo se prueba y cómo se sigue.
- [CAMBIOS.md](CAMBIOS.md): qué trae cada versión.

No están aquí, porque son de uso personal: la clave de MDBList y los ficheros de notas y reparto preparados con datos de IMDb. Sin ellos funciona: se van completando en cada equipo.

## Licencias

GPL-2.0 y CC BY-SA 4.0, las de Estuary. La letra Figtree, con licencia OFL.
