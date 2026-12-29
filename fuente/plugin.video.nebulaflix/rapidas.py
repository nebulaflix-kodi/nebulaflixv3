# -*- coding: utf-8 -*-
"""Filas preparadas: lo mínimo para que una fila salga sin calcular nada.

Cada fila de la skin tiene dos copias en el perfil del complemento (carpeta «filas»):

- <consulta>.fila: los títulos con todos sus datos ya montados. La usa el complemento cuando la skin le
  pide la fila: solo tiene que leerla y entregarla a Kodi.
- <número de lista>.m3u8: la misma fila en un formato que Kodi lee él solo, sin arrancar Python
  (carátula y título; fondo y sinopsis de los primeros). Es lo que se ve al arrancar.

Este módulo se carga en cada fila, así que no importa nada que no haga falta: cada import cuesta.
"""
import _thread
import marshal
import os
import sys

import xbmcgui
import xbmcvfs

FORMATO = (3, sys.hexversion)  # si cambia el formato o el Python de Kodi, la copia no vale y se rehace
CARPETA = "special://profile/addon_data/plugin.video.nebulaflix/filas/"
SIN_VALOR = ("refresh=", "reload=", "bg=")  # no cambian el contenido de la fila
ACTIVIDAD = "NebulaFlix.Actividad"
SERIE = "NebulaFlix.Serie"  # serie que se acaba de abrir: el servicio prepara sus temporadas
# Lo que depende de lo que se ha visto o guardado. Su copia vale mientras Nebula no haya escrito nada desde
# entonces: se comprueba con la fecha de sus archivos, así que nunca se enseña algo atrasado.
PIDE, OTRA = "nbSerie.pide", "nbSerie.otra"  # temporada elegida en la pantalla de series («serie:temporada») y aviso de que es nueva
PERSONALES = ("nb=continue", "nb=mylist", "nb=show", "nb=episodes", "nb=temporadas")
DATOS_NEBULA = ("special://profile/addon_data/plugin.video.nebula/user.sqlite",
                "special://profile/addon_data/plugin.video.nebula/user.sqlite-wal",
                "special://profile/addon_data/plugin.video.nebula/catalog.sqlite",
                "special://profile/addon_data/plugin.video.nebula/settings.xml",
                "special://home/addons/plugin.video.nebula/addon.xml",
                CARPETA + "firma.txt")  # la escribe el servicio si cambian los complementos del menú contextual
UN_DIA = 86400
_RUTA = []


def carpeta():
    if not _RUTA:
        _RUTA.append(xbmcvfs.translatePath(CARPETA))
        os.makedirs(_RUTA[0], exist_ok=True)
    return _RUTA[0]


def nombre(consulta):
    """Nombre de archivo de una consulta («nb=list&media=movie&…»)."""
    partes = [p for p in consulta.lstrip("?").split("&") if p and not p.startswith(SIN_VALOR)]
    return "".join(c if c.isalnum() and c.isascii() else "_" for c in "-".join(partes))


def ruta(consulta):
    return carpeta() + nombre(consulta) + ".fila"


def leer(archivo):
    """(tipo de contenido, títulos, datos de la pantalla) o None si no hay copia válida."""
    try:
        with open(archivo, "rb") as fh:
            formato, contenido, titulos, pantalla = marshal.load(fh)
        return (contenido, titulos, pantalla) if formato == FORMATO else None
    except (OSError, ValueError, EOFError, TypeError):
        return None


def tmp(archivo):
    """Nombre de paso para escribirlo entero de una vez. Kodi es un solo proceso: lo que distingue a quien escribe es el hilo."""
    return f"{archivo}.{_thread.get_ident()}.tmp"


def borrar(archivo):
    try:
        os.remove(archivo)
    except OSError:
        pass


def fecha(archivo):
    try:
        return os.stat(archivo).st_mtime
    except OSError:
        return 0.0


def fecha_nebula():
    """Cuándo ha cambiado algo por última vez en los datos de Nebula."""
    return max(fecha(xbmcvfs.translatePath(f)) for f in DATOS_NEBULA)


def vigente(consulta, archivo):
    """¿Se puede entregar la copia tal cual? Las del catálogo, siempre (las renueva el servicio)."""
    if not consulta.lstrip("?").startswith(PERSONALES):
        return True
    import time
    hecha = fecha(archivo)
    return hecha > fecha_nebula() and time.time() - hecha < UN_DIA


def escribir(archivo, contenido, titulos, desde=None, pantalla=None):
    """«desde»: cuándo se empezó a preguntar a Nebula. Es la fecha que se le pone a la copia, por si algo cambia
    mientras se prepara."""
    paso = tmp(archivo)
    try:
        with open(paso, "wb") as fh:
            marshal.dump((FORMATO, contenido, titulos, pantalla), fh)
        if desde:
            os.utime(paso, (desde, desde))
        os.replace(paso, archivo)
        return True
    except OSError:  # en Windows no se puede reemplazar un archivo que Kodi esté leyendo: otra vez será
        borrar(paso)
        return False


def montar(t):
    """De los datos de un título al elemento de Kodi. Solo se rellena lo que hay."""
    li = xbmcgui.ListItem(t["l"], t.get("l2", ""), offscreen=True)
    if t["a"]:
        li.setArt(t["a"])
    tag = li.getVideoInfoTag()
    i = t["i"]
    get = i.get
    if t["m"]:
        tag.setMediaType(t["m"])
    tag.setTitle(get("title") or t["l"])
    for clave, poner in (("originaltitle", tag.setOriginalTitle), ("plot", tag.setPlot), ("tagline", tag.setTagLine),
                         ("year", tag.setYear), ("premiered", tag.setPremiered), ("firstaired", tag.setFirstAired),
                         ("genre", tag.setGenres), ("studio", tag.setStudios), ("country", tag.setCountries),
                         ("director", tag.setDirectors), ("mpaa", tag.setMpaa), ("runtime", tag.setDuration),
                         ("showtitle", tag.setTvShowTitle), ("season", tag.setSeason), ("episode", tag.setEpisode),
                         ("playcount", tag.setPlaycount), ("trailer", tag.setTrailer)):
        v = get(clave)
        if v is not None:
            poner(v)
    v = get("rating")
    if v:
        tag.setRating(*v)
    v = get("ids")
    if v:
        tag.setUniqueIDs(*v)
    v = get("resume")
    if v:
        tag.setResumePoint(*v)
    if get("video") or get("audio"):
        import xbmc
        try:
            for w, h, codec, hdr in get("video") or ():
                tag.addVideoStream(xbmc.VideoStreamDetail(width=w, height=h, codec=codec, hdrType=hdr))
            for canales, codec, idioma in get("audio") or ():
                tag.addAudioStream(xbmc.AudioStreamDetail(channels=canales, codec=codec, language=idioma))
        except Exception:  # noqa: BLE001 - la información de calidad es opcional
            pass
    if t["p"]:
        li.setProperties(t["p"])
    if t["c"]:
        li.addContextMenuItems(t["c"])
    return li


def entregar(handle, contenido, titulos, pantalla=None):
    import xbmcplugin
    if pantalla:
        home = xbmcgui.Window(10000)
        aqui = sys.argv[0] + sys.argv[2]
        import xbmc
        # si solo se está refrescando, el foco no se toca (salvo que se haya elegido otra temporada)
        repetida = (xbmc.getInfoLabel("Container.FolderPath") == aqui and not home.getProperty(OTRA)
                    and xbmc.getCondVisibility("Control.IsVisible(508) + Integer.IsGreater(Container(508).NumItems,1)"))
        home.clearProperty(OTRA)
        for k, v in pantalla.items():
            if k != "foco":
                home.setProperty(k, v)
    xbmcplugin.setContent(handle, contenido)
    xbmcplugin.addDirectoryItems(handle, [(t["u"], montar(t), t["d"]) for t in titulos], len(titulos))
    xbmcplugin.endOfDirectory(handle, succeeded=True, cacheToDisc=False)
    if pantalla and not repetida:
        enfocar(aqui, pantalla["foco"], len(titulos), pantalla["nbSerie.temporada"])


def enfocar(aqui, n, cuantos, temporada):
    """Pone el foco en el capítulo que toca, en cuanto la pantalla de series ha recibido la lista entera."""
    import xbmc
    dato = xbmc.getInfoLabel
    for _ in range(80):
        if dato("Container.FolderPath") == aqui and xbmc.getCondVisibility("Control.IsVisible(508) + !Container(508).IsUpdating"):
            volver = dato("Container(508).ListItemAbsolute(0).Label") == ".."
            if (dato("Container(508).NumItems") in (str(cuantos), str(cuantos + volver))
                    and dato(f"Container(508).ListItemAbsolute({int(volver)}).Season") == temporada):
                xbmc.executebuiltin(f"SetFocus(508,{n + volver},absolute)")
                return
        xbmc.sleep(40)


def consulta_real(consulta):
    """En la pantalla de series la dirección es siempre la de la serie, para que Atrás salga de ella; la temporada
    que se ha elegido va aparte."""
    if not consulta.startswith("?nb=show&title_id="):
        return consulta
    home = xbmcgui.Window(10000)
    tid, _, temporada = home.getProperty(PIDE).partition(":")
    if not tid:
        return consulta
    if tid == consulta[len("?nb=show&title_id="):]:
        return f"?nb=episodes&title_id={tid}&season={temporada}"
    home.clearProperty(PIDE)
    return consulta


def anotar_actividad():
    """La skin acaba de pedir una fila: el servicio espera."""
    import time
    xbmcgui.Window(10000).setProperty(ACTIVIDAD, str(time.time()))


def via_rapida(argv):
    """Entrega la fila ya preparada. False si no la hay o si puede haber cambiado."""
    consulta = argv[2] if len(argv) > 2 else ""
    if not consulta.startswith("?nb="):
        return False
    real = consulta_real(consulta)
    archivo = ruta(real)
    fila = leer(archivo) if vigente(real, archivo) else None
    if not fila:
        return False
    anotar_actividad()
    if consulta.startswith("?nb=show"):
        xbmcgui.Window(10000).setProperty(SERIE, consulta[1:])
    entregar(int(argv[1]), *fila)
    return True
