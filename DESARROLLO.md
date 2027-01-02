# Guía de desarrollo de NebulaFlix

Para quien siga con el proyecto, sea una persona o una IA, sin saber nada de él. Qué es, cómo funciona por dentro, por qué está hecho así, cómo se prueba, cómo se publica y qué queda. Lo que ve quien usa la skin está en [README.md](README.md); lo que trajo cada versión, en [CAMBIOS.md](CAMBIOS.md).

Versión descrita: skin 6.1.5, Filas 5.1.5, repositorio 1.0.0.

**Índice:** [1. Reglas](#1-reglas-del-proyecto) · [2. Qué es](#2-qué-es-y-de-qué-piezas-consta) · [3. Carpetas](#3-carpetas) · [4. Empezar](#4-empezar-en-cinco-minutos) · [5. Las filas](#5-cómo-funcionan-las-filas) · [6. La skin](#6-la-skin) · [7. Filas, módulo a módulo](#7-nebulaflix--filas-módulo-a-módulo) · [8. Reproducir y seguir](#8-reproducir-y-seguir-donde-se-dejó) · [9. Nebula](#9-lo-que-se-usa-de-nebula) · [10. TMDB, MDBList e IMDb](#10-tmdb-helper-mdblist-e-imdb) · [11. Instalación y actualización](#11-instalación-y-actualización-automática) · [12. Publicar](#12-publicar-una-versión) · [13. Pruebas](#13-pruebas) · [14. Trampas](#14-trampas-ya-pagadas) · [15. Pendiente](#15-qué-queda) · [16. Historia](#16-historia)

---

## 1. Reglas del proyecto

1. **Nebula no se toca.** Es de otro autor y se actualiza por su cuenta. Se le piden cosas por sus direcciones `plugin://` y se leen sus bases de datos **en solo lectura**. Si cambia, lo peor que puede pasar es que falte un dato, nunca que se rompa Nebula ni el progreso.
2. **Nada privado en el repositorio.** Es público. No van aquí claves, nombres, correos, rutas de equipos ni registros de Kodi de nadie. Tampoco `clave.txt`, `notas.sqlite` ni `personas.sqlite` (apartado 10). Los commits se firman con un nombre neutro. `python fuente/revisar.py` ayuda, pero no lo ve todo. Ojo: GitHub enseña también **qué cuenta** hace cada subida, diga lo que diga el commit.
3. **Primero se prueba y luego se publica.** Lo que entra en `main` les llega solo a todos los aparatos en menos de un día. No hay canal de pruebas.
4. **La velocidad es lo primero.** El Inicio sale en poco más de un segundo y una sección en 0,6 s. Ningún cambio puede empeorarlo.
5. **Tiene que ir en Kodi 21 y en Kodi 22**, con TMDB Helper 5 y 6, y con mando, sin teclado ni ratón.
6. **Sin marcas ajenas.** Se parece a Netflix, pero no lleva su nombre ni su logotipo. IMDb y Rotten Tomatoes se indican con texto y color, sin sus logotipos.
7. **Textos en castellano de España**, cortos y claros. Quien lo usa puede no saber qué es un complemento.
8. **Una pieza que falla no se lleva a las demás.** El servicio envuelve cada parte (`con_cuidado` en `service.py`).

## 2. Qué es y de qué piezas consta

NebulaFlix es una skin para Kodi con aspecto de Netflix, hecha para el complemento de vídeo **Nebula**, que pone el catálogo, los enlaces y el progreso.

| Pieza | Id | Qué hace |
|---|---|---|
| **Skin** | `skin.nebulaflix` | Lo que se ve. Parte de Estuary, a través de la adaptación de The Lords Of Flix. |
| **NebulaFlix · Filas** | `plugin.video.nebulaflix` | Complemento en Python: rellena las filas, abre las ventanas propias y tiene un servicio siempre en marcha. |
| **Repositorio** | `repository.nebulaflix` | Le dice a Kodi dónde están las versiones nuevas. |

Quien instala solo instala la skin. Las otras dos viajan dentro (`resources/filas/`) y las coloca `scripts/filas.py`.

```
Nebula ──(listas, enlaces, progreso)──► Filas ──(copias .m3u8, propiedades)──► Skin
                                         ▲
TMDB Helper ──(fechas, logotipos, caras)─┘── MDBList / IMDb (notas)
```

## 3. Carpetas

```
README.md  CAMBIOS.md  DESARROLLO.md  LICENSE.txt
addons.xml  addons.xml.md5  zips/     lo que lee Kodi. Lo genera publicar.py: no se toca a mano
fuente/
  skin.nebulaflix/                    la skin, tal cual. SE EDITA AQUÍ
  plugin.video.nebulaflix/            Filas. SE EDITA AQUÍ
  repository.nebulaflix/              el repositorio. Casi nunca cambia
  publicar.py                         monta los zips y addons.xml
  revisar.py                          busca errores antes de publicar
  herramientas/
    ventanas.py                       genera cuatro ventanas (filtros, calendario, versiones, apagado)
    dibujos.py, interlineado.py       dibuja las imágenes del diseño y ajusta la letra
    iconos/iconos.py                  los iconos del menú
    menu.py + kodi_simulado/          genera el menú y sus filas sin abrir Kodi
  pruebas/                            un Kodi de verdad sin pantalla, y las pruebas
  historico/                          los pasos con los que se hizo la skin desde su base
```

`historico/` es **solo para consultar**: explica por qué se cambió cada cosa de la skin original. No se ejecuta (le falta la base) y no hay que mantenerlo.

## 4. Empezar en cinco minutos

```bash
python fuente/revisar.py                          # «Todo bien.»
python fuente/publicar.py --privado ~/salida      # hace ~/salida/NebulaFlix-6.1.5.zip, para instalarlo a mano
```

- **Cambiar un texto o una posición:** el XML está en `fuente/skin.nebulaflix/xml/`. Con Kodi abierto, la orden `ReloadSkin()` lo relee.
- **Cambiar una de las cuatro ventanas generadas:** en `herramientas/ventanas.py`, y luego `python fuente/herramientas/ventanas.py fuente/skin.nebulaflix/xml`.
- **Cambiar una imagen del diseño:** en `dibujos.py`, y luego `python fuente/herramientas/dibujos.py fuente/skin.nebulaflix/media/NebulaFlix/v5` (necesita Pillow).
- **Cambiar el comportamiento:** `fuente/plugin.video.nebulaflix/`. El servicio solo se relee al reiniciar Kodi o al desactivar y activar el complemento.
- **Si se cambia Filas hay que subir su versión** en dos sitios (apartado 12). Si no, no se instala.

Órdenes para probar a mano (consola de Kodi, JSON-RPC o un botón):

```
RunPlugin(plugin://plugin.video.nebulaflix/?do=ver&title_id=ID)         «Reproducir»: la película o el capítulo que toca
RunPlugin(plugin://plugin.video.nebulaflix/?do=poner&title_id=ID&season=1&episode=2[&choose=1])
RunPlugin(plugin://plugin.video.nebulaflix/?do=ficha&title_id=ID)
RunPlugin(plugin://plugin.video.nebulaflix/?do=buscar)      …?do=filtros&seccion=Series      …?do=calendario&title_id=ID
RunPlugin(plugin://plugin.video.nebulaflix/?do=fav&title_id=ID&media=movie|series)            Mi lista
RunPlugin(plugin://plugin.video.nebulaflix/?do=ocultar&title_id=ID)      …?do=ocultos        «No me interesa» y deshacerlo
RunPlugin(plugin://plugin.video.nebulaflix/?do=quitar&title_id=ID&media=…)                    quitar de «Seguir viendo»
RunPlugin(plugin://plugin.video.nebulaflix/?do=apagado)     …?do=diseno     …?do=salva
RunPlugin(plugin://plugin.video.nebulaflix/?do=trailer&kind=movie|tv&tmdb=N)
ActivateWindow(Videos,plugin://plugin.video.nebulaflix/?nb=show&title_id=ID,return)           pantalla de una serie
```

`title_id` es siempre el número **de Nebula** (`rb_titles.id`), no el de TMDB.

## 5. Cómo funcionan las filas

Es el corazón del proyecto y lo menos evidente.

**El problema.** El menú tiene unas 160 filas. Si cada una se pide a un complemento, Kodi arranca un Python por fila al cargar el Inicio, y tarda muchísimo. Además, con unos 16 arrancando a la vez, el Python 3.13 que usa Kodi puede cerrar el programa entero.

**La solución.** Cada fila tiene dos copias en `special://profile/addon_data/plugin.video.nebulaflix/filas/`:

| Copia | Quién la lee | Para qué |
|---|---|---|
| `<número de lista>.m3u8` | Kodi, sin Python | Lo que se ve al arrancar y al entrar en una sección |
| `<consulta>.fila` | Filas (`marshal`, muy rápido) | Responder al momento cuando la skin pide la fila de verdad |

Los `.m3u8` llevan los datos en líneas `#KODIPROP`. Kodi las convierte en propiedades del elemento, con los mismos nombres que usan los elementos de verdad:

`nbt` título · `nbm` línea de datos · `nbq` calidad · `nbp` sinopsis · `nbc` carátula · `nbf` fondo · `nbr` nota TMDB · `nbw` IMDb · `nby` Rotten Tomatoes · `nb1` ATMOS · `nb2` idioma («ESPAÑOL 5.1») · `nb3` logotipo · `nb0` `,id,` para saber si está en Mi lista · `nbi` id de Nebula · `nbj` datos del tráiler · `nbs` es serie · `nbv` visto (1) o a medias (2) · `nbh` nuevos episodios · `nbe` tipo de tarjeta (`seguir`, `top`) · `nbd` subtítulo · `nbg` porcentaje visto · `nbl` imagen apaisada · `nba` «Quedan 5 capítulos» · `nbo` PELÍCULA o SERIE · `nbk` por qué sale («N.º 1 en películas hoy») · `nbu` pausa para leer · `nbz` título largo · `nbx` hueco (no se dibuja; con un solo elemento Kodi no trata el `.m3u8` como lista).

**Cuándo una fila es «viva»** (se pide a Filas y no se lee del `.m3u8`). Lo decide la variable `nbF<lista>` de `script-skinshortcuts-includes.xml`:

- es la fila con el foco (`nbFila`), en una sección ya visitada (`nbViva.<sección>`);
- o es «Seguir viendo» o «Mi lista» (`nbPersonal.<lista>`), que cambian al ver algo;
- o ha cambiado el catálogo (`nbTodas`): se piden todas **en cadena**, cada una cuando ha llegado la anterior;
- y **nunca** mientras se ve un vídeo (`nbPausa`): al pararlo, Kodi las reharía todas a la vez.

**Quién renueva las copias.** El servicio, en segundo plano, cada media hora y cuando Nebula cambia su catálogo. Cede el paso siempre: espera a que lleven 5 segundos sin pedirse filas y se para si hay un vídeo. Una fila renovada solo se cambia en pantalla al salir del Inicio, para no mover la selección.

**El título destacado** (`portada_<sección>.m3u8`): siete títulos sacados de las filas de esa sección, sin lo ya visto, y con más peso para lo nuevo y lo mejor valorado. Hay siempre otra tanda preparada (`.sig`), que se estrena al cerrar Kodi o cada hora.

**Avisos entre servicio y skin**, en propiedades de la ventana Home (10000):

| Propiedad | Qué significa |
|---|---|
| `NebulaFlix.Reload` | Ha cambiado algo de «Seguir viendo» o «Mi lista» |
| `NebulaFlix.Catalogo` | Ha cambiado el catálogo |
| `NebulaFlix.Fila.<lista>` | Esa fila tiene títulos (si no, la skin no la dibuja) |
| `NebulaFlix.Actividad` | La skin acaba de pedir una fila: el servicio espera |
| `NebulaFlix.Codigo` | Versión del servicio en marcha (lo primero que escribe) |
| `NebulaFlix.TMDB` | Temporadas que el servicio tiene que pedir a TMDB Helper |
| `nbListo`, `nbUltima`, `nbViva.N`, `nbVista.N`, `nbFila`, `nbTodas`, `nbPausa`, `nbPersonal.N` | Qué filas son vivas |
| `nbEnLista` | `,id,id,` de Mi lista, para el ✓ |
| `nbSerie.*` | Datos de la serie abierta (título, fondo, temporada, logotipo…) |
| `nbSiguiente`, `nbPasar`, `nbQuedan` | Botón «Siguiente episodio» y «Quedan N capítulos» |
| `nbLanzando`, `nbDestino`, `nbElegir`, `nbSigue` | Lo que se acaba de lanzar (apartado 8) |
| `nbEligiendo`, `nbListaNebula` | Ventana de versiones |
| `nbApagar`, `nbApagarTexto`, `nbApagarDe` | Temporizador |
| `nbVentana` | Hay una ventana propia abierta (guarda la hora) |

**La página de «Más».** Se abre en la ventana de Vídeos con `?nb=…&mas=1` y se ve con `View_509_Mosaico.xml`: arriba, los datos del título seleccionado (las mismas propiedades `nb…` que las filas); debajo, el mosaico. Los títulos los da Nebula de 50 en 50 y `paginas.py` añade las tarjetas. Ningún enlace de la skin ni de Filas debe llevar a una lista de Nebula (`plugin.video.nebula/?action=list…`): hay que pasarla por `paginas.propia()`. Los menús de Nebula van por `?nb=menu&de=movies` y se ven como siempre. Estas páginas no se renuevan en segundo plano.

## 6. La skin

**Archivos propios.** Casi todo lo del diseño está en `xml/Includes_V5.xml` (título destacado, cabeceras, tarjetas, pantalla de series 508, reproductor). Las direcciones de las filas están en `xml/Includes_Nebula.xml` (`nbPath…`), y las ventanas en `xml/script-nebulaflix-*.xml`. Las piezas repetidas son `include` con el prefijo `V5_`.

**Diseño clásico.** El anterior a la 5.0 sigue entero detrás del ajuste `nbClasico`. Lo nuevo va siempre con la condición `$EXP[V5]`.

**Números que conviene saber:** 9000 menú lateral · 700 iconos de arriba (804 apagar, 802 ajustes, 6801 buscar, 6802 filtrar) · 28100 título destacado, 28001 a 28003 sus botones · 22000 grupo de las filas · 508 pantalla de series · 70049 «Siguiente episodio» y 70047 temporizador, en los mandos. Las listas se llaman `22NN00M` o `24NN00M`: la última cifra es la sección.

**Ajustes de la skin:** `nbClasico`, `nbSinPortada`, `nbPortadaQuieta`, `nbSinDesplazar`, `nbSinPregunta`, `nbSalvapantallas`. Los pone el complemento: `NebulaFlixFilasRapidas` (ya hay copias), `nbPortadas` (ya hay destacados) y `nbPrimera` (sección de inicio).

**Temporizadores** (`xml/Timers.xml`, cada uno con su descripción): deciden qué sección y qué fila son vivas, pasan el título destacado, lanzan el tráiler automático y, si la ventana de versiones no saliera, enseñan la de Nebula.

**El menú.** Está ya generado en `script-skinshortcuts-includes.xml`, así que Skin Shortcuts no hace falta. Para cambiar secciones o filas: editar `shortcuts/mainmenu.DATA.xml` o `shortcuts/template.xml` y ejecutar `python fuente/herramientas/menu.py fuente/skin.nebulaflix <carpeta de script.skinshortcuts>`. El resultado trae alguna variable de más que no se usa y no molesta.

**Elegir versión.** Nebula abre su lista (`DialogSelect`, con «· Elige versión» en el título). La skin la vuelve transparente y oscurece el fondo; el servicio la lee, agrupa los enlaces y enseña `script-nebulaflix-versiones.xml` encima. Al elegir, marca la línea en la lista de Nebula, que sigue siendo quien reproduce. Si a los 8 segundos no hay ventana propia, se ve la de Nebula.

## 7. NebulaFlix · Filas, módulo a módulo

| Módulo | Qué hace |
|---|---|
| `default.py` | Entrada. Si la fila ya está preparada, responde sin importar nada más |
| `rapidas.py` | Copias `.fila`: leer, escribir, saber si valen, entregar a Kodi. **No debe importar nada pesado** |
| `completo.py` | Todo lo que no es la vía rápida: montar filas, series, menú contextual, órdenes `do=…`, tráiler |
| `cache.py` | Respuestas de Nebula y TMDB Helper en disco (6 h, 1 h las de azar, 7 días TMDB) |
| `copias.py` | Mantiene `.fila`, `.m3u8`, destacados y logotipos. Solo la usa el servicio |
| `service.py` | El servicio: bucle cada medio segundo que reparte el trabajo |
| `reanudar.py` | Lanzar, seguir donde se dejó, reconectar si se corta |
| `siguiente.py` | Qué se está viendo, aviso del final, botón «Siguiente episodio», «¿Seguís ahí?» |
| `versiones.py` | La ventana de versiones |
| `apagado.py` | Temporizador de apagado |
| `ficha.py`, `buscar.py`, `filtros.py`, `calendario.py` | Las ventanas. `ventana.py` es lo común a filtros y calendario |
| `paginas.py` | La página de «Más» y los menús de Nebula: convierte sus direcciones en las nuestras, tarjetas de paginación, orden y letra |
| `gustos.py` | «No me interesa» y el ✓ de Mi lista |
| `adornos.py`, `audio.py` | Textos ya redactados; ATMOS e idioma |
| `notas.py` | IMDb y Rotten Tomatoes |
| `personas.py` | Reparto y dirección, para buscar por persona |
| `helper_tmdb.py` | Todo lo que se saca de TMDB Helper |
| `salvapantallas.py` | Salvapantallas para OLED |

**El servicio, por dentro.** El bucle principal da una vuelta cada medio segundo y mira la propiedad `nebula.pending` diez veces por segundo, porque dura unas décimas. En cada vuelta: versiones, qué se está viendo, reanudación y temporizador. Lo lento va en hilos: `warm` (filas, imágenes, logotipos), `de_fuera` (calendario, notas, reparto; a los 3 minutos y cada 6 horas), `preparar_serie` (al pararse sobre una serie) y `tmdb_worker` (capítulos). `Copias` lleva un cerrojo porque la tocan varios.

**Datos guardados** en `addon_data/plugin.video.nebulaflix/`: `filas/` (copias y marcas `*.txt` de lo que se hace una sola vez), `cache/`, `clave.txt`, `notas.sqlite`, `personas.sqlite`, `calendario.json`, `logos.json`, `fotos.json`, `ocultos.json` y `series.json` (hasta qué capítulo llegaba cada serie). Todo se puede borrar y se rehace, menos `ocultos.json` y `clave.txt`.

## 8. Reproducir y seguir donde se dejó

Hay **dos marcadores**: el de Nebula (`user.sqlite`, tabla `progress`), que es el que manda, y el de Kodi, guardado por dirección (`MyVideos*.db`). La misma película tiene dos direcciones, con y sin `&choose=1`, y por eso Kodi podía no encontrar el punto.

1. `reanudar.lanzar()` copia el punto de Nebula al marcador de Kodi y lanza.
   - Con punto: JSON-RPC `Player.Open` con `resume: true`. **No sirve** `PlayMedia(url,resume)`: Kodi 22 ya no busca el punto si solo se le da una dirección, y empieza de cero.
   - Sin punto: `PlayMedia(url,noresume)`.
   - No se lanza dos veces en 4 segundos ni con la rueda de carga en pantalla: Kodi se cerraría.
2. Nebula resuelve el enlace y deja `nebula.pending` (JSON) unas décimas de segundo. El servicio lo guarda.
3. `siguiente.que_es()` identifica el vídeo, por ese dato, por la dirección o por lo último que pidió el servicio. Insiste hasta 15 segundos.
4. `Reanudar._mirar()` comprueba que se ha llegado al punto y, si no, salta otra vez (hasta tres).
5. Al terminar:
   - si se acabó lejos del final y nadie tocó el mando, es un **corte**: se deshace el «visto» que apunta Nebula, se cierra su cuenta atrás y se vuelve a conectar (hasta tres veces);
   - si acabó de verdad, se mira el temporizador.
6. `igualar()` pone los marcadores de Kodi a la par de los de Nebula al arrancar y tras cada vídeo.

**Capítulo siguiente.** El aviso sale en los últimos 30 segundos. Al pasar se para el vídeo 1,5 segundos antes del final, para que Nebula no abra su propio diálogo, y se le pide el siguiente con `auto=1`. Si se pasa con el botón a partir del 70 %, el actual queda como visto.

## 9. Lo que se usa de Nebula

Si Nebula cambia algo de esto, aquí es donde se nota.

**Direcciones** (`plugin://plugin.video.nebula/?action=…`): `list`, `facet`, `random`, `continue`, `mylist`, `show`, `episodes`, `similar`, `play` (`title_id`, `season`, `episode`, `choose=1`, `auto=1`), `fav`, `hide_continue`, `watched`, `watched_until`, `prepare_cache`, `search_menu`, `movies`, `series`.

**`catalog.sqlite`** (solo lectura): `rb_titles` (`id, media_type, tmdb_id, imdb_id, title, original_title, year, release_date, category, genres, overview, poster, backdrop, rating, popularity, duration_sec, collection, seasons, links`), `rb_movie_links` y `rb_episode_links` (`title_id, season, episode, quality, hdr, audio, info, raw_quality, mediainfo, file_size, filename`) y `_nebula_search`. Ojo: `tmdb_id` es **texto**.

**`user.sqlite`** (solo lectura): `progress` (`key` es `m:ID` o `e:ID:T:E`; `position, total, watched, play_count, updated_at, title_id, season, episode, media_type`) y `favorites`. Única excepción a «solo lectura»: `Reanudar._deshacer` devuelve a su sitio una línea que Nebula acaba de dar por vista por culpa de un corte.

**Propiedades:** `nebula.pending` (`ts, key, title_id, media_type, season, episode, link_id, resume, url, name, next`) y `nebula.syncing`. **Candado:** `catalog.sqlite.sync.lock` mientras actualiza. Aun así Nebula suele contestar en 0,1 s: primero se pregunta, y solo se espera si falla. Lo que sí se para es **leer su catálogo directamente**: las actualizaciones pequeñas las escribe sobre el propio `catalog.sqlite`, en una sola operación que incluye las descargas, y mientras tanto sqlite no deja leerlo (unos 20 segundos, o más con una conexión lenta). `completo._leer(…, espera=.1)` devuelve `None` en ese caso, y la búsqueda y los filtros lo dicen y lo reintentan cada segundo. Lo demás (ficha, «Reproducir», calendario) espera hasta 20 segundos.

**Textos:** «· Elige versión» en el título de su lista y «el último que usaste» en una línea. Si cambian, sale su ventana de siempre.

## 10. TMDB Helper, MDBList e IMDb

**TMDB Helper** es opcional; si falta, se ofrece instalarlo una vez. Da nombres e imágenes de capítulos, calendario, logotipos, caras y tráileres. Se le pide la ficha (`info=details`) y se lee lo que ha guardado, porque en la respuesta no lo da todo:

- **Versión 5** (la del repositorio de Kodi 21): `database_v6/TMDb.db`, tabla `simplecache`, la respuesta de TMDB comprimida con zlib. La clave empieza por `TMDb_{movie|tv}_{id}_append`. La guarda una semana, pero lo que saca de ella dos: entre medias hay que conformarse con `customproperties`.
- **Versión 6** (la de Kodi 22): `database_07/ItemDetails.db`, con tablas `tvshow`, `movie`, `episode`, `art`, `video`, `castmember`, `crewmember` y `person`.

Sin red contesta igual, pero con el elemento vacío. **Hay que distinguir «no hay» de «no ha contestado»** y no apuntar lo segundo.

**Logotipos:** en español. En otro idioma, solo si el título es igual que el original; si no, se vería otro nombre.

**Notas:** la de TMDB viene en el catálogo. Las de IMDb y Rotten Tomatoes, de MDBList si hay clave (gratuita, en `addon_data/plugin.video.nebulaflix/clave.txt`), de 200 en 200. Sin clave, solo IMDb, de su fichero diario, que es para uso personal. **La clave no se escribe nunca en el registro**: va en la dirección, así que tampoco se registra el mensaje de error.

**Zip privado y repositorio público.** Los ficheros ya preparados (`notas.sqlite`, `personas.sqlite`) salen de datos de IMDb para uso personal, y por eso no se publican. Quien los tenga los mete en su propio zip:

```bash
python fuente/publicar.py --privado SALIDA --clave clave.txt --datos CARPETA_CON_LOS_SQLITE
```

Si se pierden, están dentro del último zip privado, en `resources/filas/plugin.video.nebulaflix/resources/`. Sin ellos todo funciona: se van completando en cada equipo.

## 11. Instalación y actualización automática

1. Al cargar el Inicio, si Filas o el repositorio faltan o Filas no es la versión que pone en `Home.xml`, se ejecuta `scripts/filas.py`.
2. Copia los complementos a `special://home/addons`, con `addon.xml` **lo último**: si se va la luz a medias, la próxima vez se repite.
3. Los activa y, si seguía en marcha el servicio antiguo (`NebulaFlix.Codigo`), lo reinicia.
4. Apunta en `Addons*.db` que la skin viene de `repository.nebulaflix`. Sin eso, Kodi no busca actualizaciones de lo que se instaló con un zip. Si alguien reinstala a mano el mismo zip, Kodi lo borra y el paso 1 no se repite: por eso el servicio lo mira al arrancar y cada diez minutos (`vigilar_origen`).

Kodi mira el repositorio una vez al día, y no actualiza mientras se ve algo. Tiene que estar en «Instalar actualizaciones automáticamente», que es como viene. Las versiones públicas no llevan clave ni datos, pero en el equipo se conservan.

Las direcciones del repositorio están en `fuente/repository.nebulaflix/addon.xml`. **Si se cambia de sitio**, hay que publicar antes, en el sitio antiguo, un repositorio con la dirección nueva y una versión mayor; si no, los aparatos se quedan sin actualizaciones.

## 12. Publicar una versión

1. Subir la versión de la skin en `fuente/skin.nebulaflix/addon.xml`.
2. Si ha cambiado Filas, subir la suya en `fuente/plugin.video.nebulaflix/addon.xml` **y** en la línea `onload` de `fuente/skin.nebulaflix/xml/Home.xml`. Para las dos cosas a la vez: `python fuente/pruebas/subir_version.py`.
3. Apuntar los cambios en `CAMBIOS.md` y, si toca, en `README.md` y aquí.
4. `python fuente/revisar.py` y las pruebas del apartado 13.
5. `python fuente/publicar.py --privado SALIDA` y probar ese zip en un aparato de verdad.
6. `python fuente/publicar.py`: rehace `zips/`, `addons.xml` y su suma.
7. Commit y push a `main`. Desde ese momento lo reciben todos.

La skin tiene que subir de versión **siempre**, aunque solo cambie Filas: es lo único que Kodi mira. Para volver atrás se publica lo antiguo con un número mayor; Kodi no baja de versión.

## 13. Pruebas

Se hacen con un Kodi de verdad, sin pantalla, en Linux. No hace falta ninguna cuenta: el vídeo lo da un servidor falso.

**Montarlo (como root):**

1. Una jaula con Debian y Kodi: `debootstrap trixie /srv/t` trae Kodi 21.3; con `sid` y el repositorio `experimental`, Kodi 22. Hacen falta además `imagemagick` y `libgl1-mesa-dri` dentro, y `xvfb`, `ffmpeg` y `python3` fuera.
2. En `/srv/t/root/.kodi`: Nebula instalado y con su catálogo ya descargado, el control por JSON-RPC activado (puerto 9090) y, si se quiere, TMDB Helper con sus dependencias.
3. Enlaces falsos: al final de `resources/lib/plugin.py` **de la copia de Nebula de la jaula**, redefinir dos funciones: `get_providers()`, que devuelva un proveedor cualquiera, y `_prepare()`, que devuelva `_build_playback_result(link, "Prueba", {"link": "http://127.0.0.1:8099/<algo único>/<id>.mkv"})` con `ext` puesto a `mkv`. Nunca en una instalación de verdad.
4. Un vídeo de 25 minutos en `fuente/pruebas/v.mkv` (la orden para hacerlo está en `video_falso.py`) y otro corto en `/srv/t/root/prueba.mp4`.

**Usarlas:**

```bash
cd fuente/pruebas
./poner.sh                       # instala lo que hay en fuente/ y arranca. NB_RAIZ=/srv/k22 para otra jaula
python3 reanudar.py 1 2 3 4      # sin números, los ocho casos
```

| Prueba | Qué tiene que salir |
|---|---|
| `reanudar.py` | «arranca en» el punto dejado (+5 s); en los casos 6 y 7, «vuelve sola» |
| `boton_siguiente.py` | Pasa de capítulo y de temporada; no sale en películas ni en el último |
| `encadenar.py` | Todo `True` |
| `aviso_cancelar.py` | «cancelado True» y no pasa al siguiente |
| `versiones.py` | En la lista de tiempos no se ve la ventana de Nebula; tras Atrás, `['home'] None` |
| `capitulo_a_medias.py` | Kodi pregunta y sigue en el minuto |
| `calendario_y_caras.py` | La serie pedida, seleccionada; mirar las capturas |
| `casos_raros.py` | Ningún fallo nuestro al final |
| `atras.py 60` | «fuera de sitio 0» |
| `paginas.py` | «0 sin» en todas, el rubro correcto y «enlaces a listas de Nebula: 0» |
| `ficheros_rotos.py` | Todo «bien» |
| `catalogo_ocupado.py` | «ocupado»: el aviso, y la persona si la hay; «libre»: sin aviso y con títulos |
| `con_nebula_actualizando.py` | Alrededor de 1 segundo por serie |
| `arranques.py 10` | «cierres: []» |
| `autoactualizar.sh` | La versión nueva en las tres columnas en menos de 30 s |

Las capturas quedan en `/tmp/*.png`. Hay que **mirarlas**: muchos fallos solo se ven. En algunos guiones hay números de títulos del catálogo (`T = 1621`, por ejemplo); si ya no existen, se cambian por otros.

Repetir lo importante en las dos versiones de Kodi. En el registro, los errores de otros complementos son normales; los nuestros llevan `plugin.video.nebulaflix`.

## 14. Trampas ya pagadas

- **Muchos Python a la vez cierran Kodi.** De ahí las filas vivas de una en una, y el orden por «pista» en todas las listas: con otro orden, Kodi las recarga cada vez que empieza un vídeo.
- **Dos ruedas de carga a la vez cierran Kodi.** Nada de lanzar vídeos con `busydialog` en pantalla.
- **`executebuiltin(…, True)` desde el servicio puede quedarse esperando para siempre** si Kodi está abriendo algo.
- **Todos los complementos comparten proceso.** `os.getpid()` no distingue quién escribe: para los archivos temporales se usa el hilo (`rapidas.tmp`).
- **Un control invisible no puede tener el foco.** Por eso la lista de Nebula se vuelve transparente y no se oculta.
- **Las animaciones `WindowOpen` con condición** se evalúan antes de que el diálogo tenga título. Para eso, `Conditional`.
- **`onload` y el título del diálogo, las sinopsis largas y el interlineado:** con `<linespacing>` mayor que 1 Kodi cuenta mal las líneas; el aire va dentro de la letra (`interlineado.py`).
- **Windows** no deja reemplazar un archivo que Kodi está leyendo: se captura el error y ya se escribirá.
- **`strptime` en Kodi** falla a veces en el segundo uso: se usa `date.fromisoformat`.
- **Suspender el aparato:** al despertar han pasado horas de golpe. Todo lo que dependa de la hora tiene que contar con eso.
- **Un fichero sqlite puede quedar dañado tras un apagón** y no se arregla solo: al arrancar, `notas.quitar_si_esta_roto()` comprueba `notas.sqlite` y `personas.sqlite` y quita el que esté mal para que se rehaga. Lo comprueba `ficheros_rotos.py`.
- **GitHub guarda también los «404».** Si alguien pide un archivo antes de que exista, `raw.githubusercontent.com` puede seguir diciendo que no existe durante horas, solo en algunas zonas y solo en la versión comprimida (la que pide Kodi). No hay que pedir direcciones de algo que aún no se ha publicado. `refs/heads/main` en vez de `main` es otra dirección para lo mismo y sirve para comprobar.
- **La lista A-Z de Nebula (0.1.5) no acaba nunca con el catálogo entero:** sqlite elige un plan que recorre todos los enlaces por cada título, y Kodi se queda ocupado. Por eso `paginas.a_z()` la hace leyendo el catálogo.
- **`Container.Update(…,replace)` borra el camino de vuelta:** Atrás acaba en la raíz de Vídeos. Se usa sin `replace`.
- **`System.AddonVersion` se queda con el número antiguo** si el complemento se actualiza con Kodi abierto: la versión de Filas que se enseña es `NebulaFlix.Codigo`, la del servicio en marcha.
- **No apuntar un fallo de red como «no hay».** Pasó con los logotipos: dos meses sin volver a mirar.
- **Al salir de una lista mientras se está cargando**, Kodi cancela la petición y puede acabar en la raíz de Vídeos. Lo que se recarga solo se deja preparado antes y espera a que nadie toque el mando.
- **El JSON-RPC por TCP tiene un fallo propio:** si un cliente se conecta y desconecta a la vez que Kodi envía un aviso, Kodi se cierra. Por eso `rpc.py` mantiene una sola conexión.

## 15. Qué queda

**Sin comprobar todavía**

- Con un servicio de enlaces de verdad y en LibreELEC real. Todo lo probado usa vídeo falso.
- Reanudar tras un apagón en Kodi 22 (en Kodi 21 sí).
- Audio, HDR y cambio de frecuencia: la jaula no tiene.

**Para la próxima versión (6.1.6)**

Las peticiones se van acumulando aquí durante unos días. No se programa ni se publica hasta que el dueño del proyecto lo autorice.

- Nada por ahora.

**Fallos conocidos, menores**

- En Kodi 22, «Atrás» mientras una serie se está abriendo puede acabar en la raíz de Vídeos (1 de 18). Otro «Atrás» debería volver.
- En una de nueve pruebas de actualización automática, Kodi tardó más de 30 segundos en contestar. No se ha podido repetir.
- Los logotipos nuevos se ven al volver a entrar en la sección, no al momento.

**Ideas que se descartaron o aplazaron**

- Reparto en la ficha (descartado).
- Canal de pruebas en el repositorio (descartado: un solo canal).
- Sincronizar el progreso entre aparatos: depende de Nebula.

## 16. Historia

- **Skin 1 a 3:** de la skin base a Nebula: menús, filas, búsqueda, vistas y limpieza de todo lo de su complemento original.
- **4.0:** copias `.m3u8`. El Inicio deja de depender de Python.
- **5.0:** diseño nuevo: título destacado, «Seguir viendo» con progreso, Top 10, series en una pantalla, ficha, búsqueda al momento, reproductor.
- **5.1:** notas de IMDb y Rotten Tomatoes, sinopsis que se desplaza, «Nuevos episodios», «Porque has visto…».
- **5.2:** textos apoyados abajo, «Quedan N capítulos», «¿Seguís ahí?», salvapantallas OLED.
- **5.3:** seguir donde se dejó, reconexión, botón «Siguiente episodio», una sola fila viva (de 18 procesos a 3).
- **6.0:** filtros, personas, calendario, «No me interesa», etiquetas de audio, versiones, temporizador, logotipos, actualización automática.
- **6.1:** página de «Más» en mosaico, fecha de estreno completa, búsqueda y filtros que no se paran, reparación de ficheros dañados, TMDB Helper 5, ventana de versiones única, filtro en el menú y auditoría completa en Kodi 21 y 22.

El detalle, en [CAMBIOS.md](CAMBIOS.md).
