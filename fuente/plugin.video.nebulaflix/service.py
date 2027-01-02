# -*- coding: utf-8 -*-
"""Mantiene al día las filas de la portada de NebulaFlix.

- NebulaFlix.Reload: «Seguir viendo» y «Mi lista». Cambia al terminar un vídeo y al volver al Inicio
  después de pasar por Nebula (por si se marcó algo como visto o se tocó Mi lista allí).
- En segundo plano renueva las filas caducadas, las deja preparadas (copias.py) y guarda las imágenes que se ven
  al entrar en cada sección (preparar). También en cuanto Nebula actualiza su catálogo.
- Aviso de siguiente episodio al final de cada capítulo (siguiente.py).
- NebulaFlix.Catalogo: el resto de filas. Cambia cada hora, para que lo nuevo del catálogo de Nebula
  aparezca sin reiniciar Kodi (se aplica fuera del Inicio, para no mover la selección).
"""
import json
import os
import re
import sqlite3
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qsl, urlsplit

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

# antes de nada, qué versión es esta: si la skin está instalando otra en este momento, sabrá que tiene que reiniciar el servicio
xbmcgui.Window(10000).setProperty("NebulaFlix.Codigo", xbmcaddon.Addon("plugin.video.nebulaflix").getAddonInfo("version"))
if xbmc.Monitor().waitForAbort(1.5):  # los primeros instantes son para dibujar el Inicio
    raise SystemExit

import apagado  # noqa: E402
import cache  # noqa: E402
import calendario  # noqa: E402
import completo  # noqa: E402
import gustos  # noqa: E402
import notas  # noqa: E402
import personas  # noqa: E402
import rapidas  # noqa: E402
import reanudar  # noqa: E402
import salvapantallas  # noqa: E402
from copias import Copias  # noqa: E402
from siguiente import SiguienteEpisodio  # noqa: E402
from versiones import Selector  # noqa: E402

RELOAD_PROP = "NebulaFlix.Reload"
CATALOG_PROP = "NebulaFlix.Catalogo"
CATALOG_EVERY = 3600
NOTAS_EVERY = 6 * 3600
WARM_EVERY = 1800  # cada media hora se vuelven a pedir en segundo plano las filas que van a caducar
POLL = 2
ORIGEN_EVERY = 600
WARM_ESPERA = 10  # al arrancar, primero el Inicio
CALMA = 5  # segundos sin que la skin pida ninguna fila antes de seguir precargando
A_LA_VEZ = 3  # carátulas que se descargan a la vez


def bump(prop):
    xbmcgui.Window(10000).setProperty(prop, str(int(time.time())))


class Player(xbmc.Player):
    def __init__(self):
        super().__init__()
        self.pending = 0.0
        self.siguiente = self.reanudar = None

    def onPlayBackStarted(self):  # antes de que Nebula borre lo que dejó preparado
        if self.siguiente:
            self.siguiente.anotar_pendiente()

    # Se recarga unos segundos después, para dar tiempo a Nebula a guardar el progreso.
    def _fin(self, como):
        self.pending = time.time() + 1.6
        if self.reanudar:
            self.reanudar.terminado(como)

    def onPlayBackStopped(self):
        self._fin("paro")

    def onPlayBackEnded(self):
        self._fin("fin")

    def onPlayBackError(self):
        self._fin("paro")


def _same_list(a, b):
    """Dos direcciones de lista iguales aunque cambie el orden de los parámetros."""
    sa, sb = urlsplit(a), urlsplit(b)
    return sa.netloc == sb.netloc and dict(parse_qsl(sa.query)) == dict(parse_qsl(sb.query))


def tmdb_worker(mon, jobs):
    """Pide a TMDB Helper los capítulos encargados y, si la lista que los esperaba sigue abierta, la recarga."""
    for job in jobs:
        got = False
        for season in job.get("seasons") or []:
            if mon.abortRequested():
                return
            path = cache.tmdb_path(job.get("tmdb"), season)
            if cache.load(path) is None:
                files = cache.get(path, props=cache.TMDB_PROPS)
                if not files and not mon.waitForAbort(3):  # TMDB Helper a veces falla la primera vez
                    files = cache.get(path, props=cache.TMDB_PROPS)
                got = got or bool(files)
        refresh = job.get("refresh")
        if refresh and got:
            con_cuidado(recargar, mon, refresh)


def recargar(mon, lista):
    """Vuelve a pedir la lista abierta, ya con los datos de TMDB. Mientras Kodi la pide, un «Atrás» la deja a medias y acaba en
    la raíz de Vídeos: por eso se deja preparada antes (así tarda un suspiro) y se espera a que nadie esté tocando el mando."""
    abierta = lambda: _same_list(xbmc.getInfoLabel("Container.FolderPath"), lista)  # noqa: E731
    if not abierta():
        return
    real = rapidas.consulta_real("?" + lista.partition("?")[2])
    if real.startswith(("?nb=show&", "?nb=episodes&")) and not rapidas.vigente(real, rapidas.ruta(real)):
        completo.guardar(real[1:], cache.consulta(real))
    for _ in range(40):
        if xbmc.getCondVisibility("System.IdleTime(1) + !Window.IsVisible(contextmenu)"):
            break
        if mon.waitForAbort(.25):
            return
    if abierta():
        xbmc.executebuiltin("Container.Refresh")


def espera(mon, siguiente):
    """Media vuelta de reloj del bucle. True si Kodi se cierra. Lo que Nebula deja preparado al reproducir
    dura unas décimas: se mira más a menudo que lo demás (leer una propiedad no cuesta nada)."""
    for _ in range(5):
        if mon.waitForAbort(0.1):
            return True
        siguiente.anotar_pendiente()
    return False


def con_cuidado(que, *args):
    """Una pieza que falla no puede llevarse por delante el servicio entero (y con él, todo lo demás)."""
    try:
        return que(*args)
    except Exception as exc:  # noqa: BLE001
        nombre = getattr(que, "__qualname__", str(que))
        if time.time() - _FALLOS.get(nombre, 0) > 600:  # sin llenar el registro
            _FALLOS[nombre] = time.time()
            xbmc.log(f"[plugin.video.nebulaflix] {nombre}: {type(exc).__name__}: {exc}\n{traceback.format_exc()}", xbmc.LOGERROR)
        return None


_FALLOS = {}


def _relanzar():
    raise sys.exc_info()[1]


def take_jobs():
    home = xbmcgui.Window(10000)
    raw = home.getProperty(cache.PREFETCH_PROP)
    if not raw:
        return []
    home.clearProperty(cache.PREFETCH_PROP)
    try:
        return json.loads(raw)
    except ValueError:
        return []


def serie_enfocada():
    """La serie sobre la que está parado el foco en el Inicio o en una lista, o ''."""
    if xbmc.getInfoLabel("ListItem.DBTYPE") != "tvshow":
        return ""
    ruta = xbmc.getInfoLabel("ListItem.FileNameAndPath")
    return ruta.partition("?")[2] if ruta.startswith(completo.SELF + "?nb=show") else ""


def turno(mon, player):
    """La precarga cede siempre el paso: espera a que la skin lleve unos segundos sin pedir filas. Así no frena
    el arranque ni los cambios de menú, y no se abren más procesos de Python a la vez de los necesarios.
    Devuelve True si hay que dejarlo (se cierra Kodi o se está reproduciendo algo)."""
    while not (mon.abortRequested() or player.isPlaying()):
        if time.time() - cache.actividad() >= CALMA:
            return False
        mon.waitForAbort(1)
    return True


def preparar(mon, player, copias, hechas):
    """En segundo plano y por turnos, en el orden del menú: copias de las filas, lo que falte por pedir a Nebula y
    las imágenes que se ven al entrar en cada sección. Nunca mientras se reproduce algo ni mientras Nebula
    actualiza su catálogo. Devuelve cuántas filas han cambiado."""
    def parar():
        return turno(mon, player)

    n = copias.revisar(parar)
    for q in copias.consultas():
        while player.isPlaying() or cache.nebula_busy():
            if mon.waitForAbort(3):
                return n
        if cache.seed(cache.peticiones(q), parar):
            n += copias.revisar(parar, solo=q)
    n += copias.revisar(parar, ultima=True)  # varias filas pueden salir de la misma lista
    fondos = [u for u in dict.fromkeys(copias.fondos_portada()) if u not in hechas]
    if fondos and not parar():
        hechas.update(fondos)
        with ThreadPoolExecutor(A_LA_VEZ) as varias:
            list(varias.map(cache.guardar_imagen, fondos))
    for desde, hasta, fondos in ((0, 10, 3), (10, 20, 0)):  # primero lo que se ve al entrar; luego, lo de al lado
        for q in copias.consultas():
            nuevas = [u for u in dict.fromkeys(copias.imagenes(q, desde, hasta, fondos)) if u not in hechas]
            if not nuevas:
                continue
            if parar():
                return n
            hechas.update(nuevas)
            with ThreadPoolExecutor(A_LA_VEZ) as varias:
                list(varias.map(cache.guardar_imagen, nuevas))
    return n


def preparar_serie(mon, player, copias, consulta, todo):
    try:
        copias.preparar_serie(consulta, lambda: not mon.abortRequested() and not player.isPlaying(), todo)
    except Exception as exc:  # noqa: BLE001 - si falla, la serie se abre como siempre
        xbmc.log(f"[plugin.video.nebulaflix] serie: {exc}", xbmc.LOGWARNING)


def warm(mon, player, copias, hechas, renovadas):
    """Precarga en segundo plano, sin estorbar: nunca mientras se reproduce algo."""
    try:
        n = preparar(mon, player, copias, hechas)
        if cache.warm(lambda: turno(mon, player)):
            n += copias.revisar(lambda: turno(mon, player))
        copias.tirar_viejas()
        copias.logotipos(lambda: turno(mon, player))
        if n:
            renovadas.append(n)
            xbmc.log(f"[plugin.video.nebulaflix] {n} filas puestas al día", xbmc.LOGDEBUG)
    except Exception as exc:  # noqa: BLE001 - la precarga nunca debe tumbar el servicio
        xbmc.log(f"[plugin.video.nebulaflix] precarga: {exc}", xbmc.LOGWARNING)


def de_fuera(mon, player):
    """Lo que se pide a internet cada unas horas, de uno en uno: notas, fechas de los próximos capítulos y reparto de lo nuevo."""
    def parar():
        return turno(mon, player)
    for tarea in (lambda: calendario.actualizar(parar), lambda: notas.renovar(lambda: mon.abortRequested() or player.isPlaying()),
                  lambda: personas.completar(parar)):
        try:
            tarea()
        except Exception as exc:  # noqa: BLE001 - si falla una, las otras no tienen la culpa
            xbmc.log(f"[plugin.video.nebulaflix] de fuera: {exc}", xbmc.LOGWARNING)


def seguir_series():
    try:
        if completo.apuntar_series():
            notas.avisar()  # las filas del catálogo se rehacen: ahora llevan «Nuevos episodios»
    except Exception as exc:  # noqa: BLE001
        xbmc.log(f"[plugin.video.nebulaflix] series: {exc}", xbmc.LOGWARNING)


def estrenar_version(version):
    """Con la versión nueva, «Seguir viendo» y las series llevan más datos: sus copias se rehacen."""
    marca, antes = rapidas.carpeta() + "version.txt", ""
    try:
        with open(marca, encoding="utf-8") as fh:
            antes = fh.read()
    except OSError:
        pass
    if antes == version:
        return
    if antes == "5.0.0":  # con TMDB Helper 5 se quedaban apuntados como que no hay
        for nombre in ("logos.json", "fotos.json"):
            xbmcvfs.delete("special://profile/addon_data/plugin.video.nebulaflix/" + nombre)
    for nombre in os.listdir(rapidas.carpeta()):
        if nombre.startswith(("nb_continue", "nb_temporadas", "nb_show", "nb_episodes")) and nombre.endswith(".fila"):
            rapidas.borrar(rapidas.carpeta() + nombre)
        elif nombre.endswith(".fila"):  # las demás valen mientras tanto, pero se rehacen por detrás: llevan datos nuevos
            try:
                os.utime(rapidas.carpeta() + nombre, (1, 1))
            except OSError:  # en Windows, si se está leyendo
                pass
        elif nombre.startswith("portada_") and nombre.endswith(".sig"):
            rapidas.borrar(rapidas.carpeta() + nombre)
        elif nombre.startswith("portada_"):  # a la que se ve ahora solo le falta de quién es cada título, para el ✓ de Mi lista
            with open(rapidas.carpeta() + nombre, encoding="utf-8") as fh:
                texto = fh.read()
            if "#KODIPROP:nb0=" not in texto:
                with open(rapidas.carpeta() + nombre, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(re.sub(r"(#KODIPROP:nbi=(\d+)\n)", r"\1#KODIPROP:nb0=,\2,\n", texto))
    with open(marca, "w", encoding="utf-8") as fh:
        fh.write(version)


def vigilar_origen():
    """Al instalar un zip a mano, Kodi olvida de qué repositorio viene la skin y deja de actualizarla sola. Si ha pasado, se le vuelve
    a apuntar (scripts/filas.py)."""
    carpeta = xbmcvfs.translatePath("special://database/")
    bases = [carpeta + n for n in os.listdir(carpeta) if re.fullmatch(r"Addons\d+\.db", n)]
    guion = "special://home/addons/skin.nebulaflix/scripts/filas.py"
    if not bases or not xbmcvfs.exists(guion):
        return
    con = sqlite3.connect(f"file:{max(bases, key=os.path.getmtime)}?mode=ro", uri=True, timeout=2)
    try:
        fila = con.execute("SELECT origin FROM installed WHERE addonID = 'skin.nebulaflix'").fetchone()
    except sqlite3.OperationalError:  # Kodi está escribiendo: la próxima vez
        return
    finally:
        con.close()
    if fila and fila[0] != "repository.nebulaflix":
        xbmc.log("[plugin.video.nebulaflix] la skin no tenía apuntado su repositorio", xbmc.LOGINFO)
        xbmc.executebuiltin(f"RunScript({guion},origen)")


def ofrecer_helper(mon, player):
    """Una sola vez, si falta TMDB Helper: de él salen el calendario, los logotipos y las caras. Kodi lo tiene en su repositorio."""
    marca = rapidas.carpeta() + "helper.txt"
    if completo.tmdb_enabled() or os.path.exists(marca):
        return
    while not mon.waitForAbort(5):
        if not player.isPlaying() and xbmc.getCondVisibility("Window.IsActive(home) + !System.HasActiveModalDialog + System.IdleTime(5)"):
            break
    else:
        return
    with open(marca, "w", encoding="utf-8") as fh:
        fh.write("1")
    esta = xbmc.getCondVisibility("System.HasAddon(plugin.video.themoviedb.helper)")
    if xbmcgui.Dialog().yesno("NebulaFlix", "El calendario, los logotipos de los títulos y las fotos de los actores salen de TMDB Helper, "
                              "un complemento gratuito del repositorio de Kodi. " + ("Está desactivado.\n\n¿Activarlo ahora?" if esta else
                              "No está instalado.\n\n¿Instalarlo ahora?"), nolabel="No", yeslabel="Activar" if esta else "Instalar"):
        xbmc.executebuiltin(f"{'Enable' if esta else 'Install'}Addon(plugin.video.themoviedb.helper)")


def main():
    mon = xbmc.Monitor()
    player = Player()
    for prop in (RELOAD_PROP, CATALOG_PROP):
        if xbmcgui.Window(10000).getProperty(prop):  # el servicio se ha reiniciado (se ha actualizado): filas nuevas
            bump(prop)
    last_catalog = time.time()
    last_tick = last_mtime = 0.0
    # la primera sesión no hay copias y el Inicio las está esperando: sin pausa
    estreno = not xbmc.getCondVisibility("Skin.HasSetting(NebulaFlixFilasRapidas)")
    last_warm = time.time() - WARM_EVERY + (0 if estreno else WARM_ESPERA)
    xbmcgui.Window(10000).setProperty("NebulaFlix.Servicio", xbmcaddon.Addon(completo.SELF[9:-1]).getAddonInfo("version"))
    con_cuidado(estrenar_version, xbmcaddon.Addon(completo.SELF[9:-1]).getAddonInfo("version"))
    con_cuidado(notas.preparar, xbmcaddon.Addon(completo.SELF[9:-1]).getAddonInfo("version"))
    con_cuidado(personas.preparar)
    last_notas, hilo_notas = time.time() - NOTAS_EVERY + 180, None  # la primera tanda, a los tres minutos
    seguir_series()
    last_origen = time.time() - ORIGEN_EVERY + 20
    con_cuidado(gustos.pintar_lista)
    try:
        salvapantallas.estrenar(rapidas.carpeta())
    except Exception as exc:  # noqa: BLE001 - es un extra
        xbmc.log(f"[plugin.video.nebulaflix] salvapantallas: {exc}", xbmc.LOGWARNING)
    copias = Copias()
    hechas = set()  # imágenes ya comprobadas en esta sesión
    personales = visto = xbmcgui.Window(10000).getProperty(RELOAD_PROP)  # último aviso atendido y último visto
    catalogo = cache.catalog_mtime()
    renovadas = []  # filas que ha cambiado la última precarga
    siguiente = player.siguiente = SiguienteEpisodio(player, mon)
    sigue = player.reanudar = reanudar.Reanudar(player, mon, siguiente)
    temporizador = sigue.apagado = apagado.Apagado(player, mon)
    selector = Selector(mon, player)
    con_cuidado(reanudar.mas_memoria, rapidas.carpeta() + "memoria.txt")
    threading.Thread(target=ofrecer_helper, args=(mon, player), daemon=True).start()
    warming = None
    tmdb_thread = None
    tmdb_jobs = []
    abierta, enfocada, lista = "", "", ""  # serie recién abierta, serie bajo el foco y última que se ha preparado
    hilo_serie = None
    was_away = False
    while not espera(mon, siguiente):
        try:
            tmdb_jobs += take_jobs()
            if tmdb_jobs and not (tmdb_thread and tmdb_thread.is_alive()):
                tmdb_thread = threading.Thread(target=tmdb_worker, args=(mon, tmdb_jobs), daemon=True)
                tmdb_jobs = []
                tmdb_thread.start()
            con_cuidado(selector.tick)
            con_cuidado(siguiente.tick)
            con_cuidado(sigue.tick)
            con_cuidado(temporizador.tick)
            now = time.time()
            if not player.isPlaying():
                abierta = xbmcgui.Window(10000).getProperty(rapidas.SERIE) or abierta
                antes, enfocada = enfocada, serie_enfocada()
                if not (hilo_serie and hilo_serie.is_alive()) and not cache.nebula_busy():
                    q = ""
                    if abierta and not tmdb_jobs and not (tmdb_thread and tmdb_thread.is_alive()):
                        q, todo, abierta = abierta, True, ""  # abierta: también sus temporadas
                        xbmcgui.Window(10000).clearProperty(rapidas.SERIE)
                    elif enfocada and enfocada == antes and enfocada != lista:
                        q, todo = enfocada, False
                    if q:
                        lista = q
                        hilo_serie = threading.Thread(target=preparar_serie, args=(mon, player, copias, q, todo), daemon=True)
                        hilo_serie.start()
            if player.pending and now >= player.pending:
                player.pending = 0.0
                bump(RELOAD_PROP)
                xbmcgui.Window(10000).clearProperty("nbPausa")
            elif not player.pending and not player.isPlaying() and xbmcgui.Window(10000).getProperty("nbPausa") and not xbmc.getCondVisibility(
                    "Window.IsActive(fullscreenvideo)"):  # la skin la puso mientras el vídeo se cerraba
                xbmcgui.Window(10000).clearProperty("nbPausa")
            if now - last_tick < POLL:
                continue
            last_tick = now
            home = xbmc.getCondVisibility("Window.IsActive(home)")
            if not home and xbmc.getCondVisibility("Window.IsActive(videos) + [String.Contains(Container.FolderPath,plugin.video.nebula/) | String.Contains(Container.FolderPath,mas=1)]"):
                was_away = True
            elif home and was_away:
                was_away = False
                sigue.igualar_en = now
                bump(RELOAD_PROP)
            if xbmcgui.Window(10000).getProperty(gustos.REHACER):  # se ha recuperado un título oculto
                xbmcgui.Window(10000).clearProperty(gustos.REHACER)
                last_warm = 0.0
            if now - last_warm >= WARM_EVERY and not player.isPlaying() and not (warming and warming.is_alive()):
                last_warm = now
                warming = threading.Thread(target=warm, args=(mon, player, copias, hechas, renovadas), daemon=True)
                warming.start()
            if now - last_notas >= NOTAS_EVERY and not player.isPlaying() and not cache.nebula_busy() and not (warming and warming.is_alive()):
                last_notas = now
                hilo_notas = threading.Thread(target=de_fuera, args=(mon, player), daemon=True)
                hilo_notas.start()
            if now - last_origen >= ORIGEN_EVERY and not player.isPlaying():
                last_origen = now
                con_cuidado(vigilar_origen)
            if now - last_mtime >= 30:  # ¿ha actualizado Nebula su catálogo? Se renuevan las filas ya, no a la media hora
                last_mtime, mtime = now, cache.catalog_mtime()
                if mtime != catalogo and not cache.nebula_busy():
                    catalogo, last_warm = mtime, 0.0
                    last_notas = 0.0  # títulos nuevos: sus notas
                    seguir_series()
            if renovadas and not (warming and warming.is_alive()):
                renovadas.clear()
                last_catalog = 0.0  # hay títulos nuevos guardados: el Inicio los recoge en cuanto se salga de él
            aviso = xbmcgui.Window(10000).getProperty(RELOAD_PROP)
            if aviso != visto and now - float(aviso or 0) > 1:  # la skin ya ha vuelto a pedir esas filas
                visto = aviso
                copias.escribir_m3u()
                gustos.pintar_lista()
            if visto != personales and not player.isPlaying() and not (warming and warming.is_alive()) and now - float(visto or 0) > 6:  # y las que no se ven, las pide el servicio
                seguir_series()
                copias.refrescar_personales()
                lista = ""  # y las series, por si se ha visto algo
                personales = visto
            # Nunca mientras se está en el Inicio: recargar las filas movería la selección.
            if now - last_catalog >= CATALOG_EVERY and not home:
                if last_catalog:  # cada hora, tanda nueva en las filas al azar
                    copias.estrenar_azar()
                last_catalog = now
                completo.todas()
                bump(CATALOG_PROP)
        except Exception:  # noqa: BLE001 - una vuelta que falla no para el servicio
            con_cuidado(_relanzar)
    copias.estrenar_azar()  # al cerrar Kodi: la próxima vez, otros títulos al azar


if __name__ == "__main__":
    main()
