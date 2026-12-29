# -*- coding: utf-8 -*-
"""Que todo siga donde se dejó, y que un corte de conexión no lo estropee.

Nebula apunta por dónde vas en user.sqlite, pero solo lo usa él cuando reproduce por su cuenta; si el vídeo lo lanza Kodi
(una fila, el carrusel, la ficha, «Elegir enlace»), el que decide es el marcador de Kodi, que va por direcciones: no sabe
nada de un capítulo que empezó solo ni de una versión elegida a mano, y entonces empezaba en 0:00 y se perdía el punto.

- El marcador de Kodi copia siempre al de Nebula: al lanzar un vídeo, al terminarlo, y al arrancar (por si se fue la luz).
- Se comprueba que el vídeo ha saltado de verdad al punto; si no, se vuelve a intentar.
- Si se corta la conexión, Kodi avisa como si hubiera terminado y Nebula lo da por visto: se deshace y se vuelve a conectar.

De Nebula solo se escribe en ese último caso, y solo la línea de progreso que acaba de equivocarse.
"""
import glob
import json
import os
import sqlite3
import time
from urllib.parse import parse_qsl, urlencode, urlsplit

import xbmc
import xbmcgui
import xbmcvfs

import completo

MINIMO = 60          # como Nebula: por debajo de un minuto no hay punto
VISTO, COLA = 0.90, 180  # como Nebula: a partir de aquí está visto
LANZANDO = "nbLanzando"
DESTINO = "nbDestino"   # por dónde tiene que seguir lo que se acaba de lanzar: «clave|segundo|cuándo»
VIGILA_SEG = 25      # cuánto se comprueba que ha saltado al punto
CORTES = 3           # reconexiones seguidas sin haber podido ver al menos MINIMO segundos entre medias
IDENTIFICAR_SEG = 15  # cuánto se insiste en saber qué vídeo es
MEMORIA = 128        # MB de vídeo por adelantado, si el aparato tiene memoria de sobra


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"[plugin.video.nebulaflix] reanudar: {msg}", level)


def _rpc(metodo, **params):
    try:
        return json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params}))).get("result")
    except ValueError:
        return None


# ---------------------------------------------------------------- los dos marcadores
def punto(tid, toca=None):
    """(segundo, duración) donde se dejó, según Nebula; (0, 0) si no hay nada."""
    r = completo._leer(completo.USUARIO, "SELECT position, total FROM progress WHERE key = ?", (clave(tid, toca),))
    return (float(r[0][0] or 0), float(r[0][1] or 0)) if r and (r[0][0] or 0) >= MINIMO else (0.0, 0.0)


def clave(tid, toca=None):
    return f"e:{int(tid)}:{int(toca[0])}:{int(toca[1])}" if toca else f"m:{int(tid)}"


def _marcadores():
    """{dirección: segundo} de lo de Nebula en la base de datos de Kodi; None si no se puede leer (p. ej. está en un servidor)."""
    bases = glob.glob(xbmcvfs.translatePath("special://database/") + "MyVideos*.db")
    if not bases:
        return None
    filas = completo._leer(max(bases, key=os.path.getmtime), "SELECT f.strFilename, b.timeInSeconds FROM bookmark b JOIN files f ON f.idFile = b.idFile"
                           " WHERE b.type = 1 AND f.strFilename LIKE ?", (completo.NEBULA + "?action=play%",))
    return dict(filas)


def _anotar(url, pos, total):
    _rpc("Files.SetFileDetails", file=url, media="video", resume={"position": pos, "total": total if pos else 0})


def _direcciones(tid, toca):
    return completo.url_ver(tid, toca), completo.url_ver(tid, toca, choose=1)


def igualar(tid=None):
    """Kodi copia los puntos de Nebula: de un título, o de todos los que no cuadren. Devuelve cuántos ha cambiado."""
    hay = _marcadores()
    if hay is None:
        return 0
    donde, args = (" WHERE title_id = ?", (int(tid),)) if tid else ("", ())
    quiere = {}
    for t, tem, cap, pos, total in completo._leer(
            completo.USUARIO, f"SELECT title_id, season, episode, position, total FROM progress{donde} ORDER BY updated_at DESC", args):
        if (pos or 0) >= MINIMO and total:
            for url in _direcciones(t, (tem, cap) if tem is not None else None):
                quiere[url] = (float(pos), float(total))
    n = 0
    for url in hay:
        if url not in quiere and (not tid or dict(parse_qsl(urlsplit(url).query)).get("title_id") == str(tid)):
            _anotar(url, 0, 0)  # visto, borrado o acabado por otro camino
            n += 1
    for url, (pos, total) in quiere.items():
        if abs(hay.get(url, 0) - pos) > 3:
            _anotar(url, pos, total)
            n += 1
    return n


# ---------------------------------------------------------------- lanzar
def lanzar(tid, toca=None, desde_cero=False, **mas):
    """Reproduce con Kodi, siguiendo donde se dejó. No se lanza dos veces ni con otro vídeo a medio abrir: Kodi se cerraría."""
    home = xbmcgui.Window(10000)
    try:
        if time.time() - float(home.getProperty(LANZANDO) or 0) < 4:
            return
    except ValueError:
        pass
    home.setProperty(LANZANDO, str(time.time()))
    mon = xbmc.Monitor()
    for _ in range(60):
        if not xbmc.getCondVisibility("Window.IsActive(busydialog) | Window.IsActive(busydialognocancel)"):
            break
        if mon.waitForAbort(0.2):
            return
    else:
        return
    url = completo.url_ver(tid, toca, **mas)
    pos, total = punto(tid, toca)
    sigue = bool(pos and total and not desde_cero)
    if sigue:
        _anotar(url, pos, total)
    home.setProperty(DESTINO, f"{clave(tid, toca)}|{pos}|{time.time()}" if sigue else "")
    home.setProperty(LANZANDO, str(time.time()))
    # con qué versión: la que se elija o, si se sigue con algo empezado, la misma (versiones.py)
    home.setProperty("nbElegir", "1" if mas.get("choose") else "")
    home.setProperty("nbSigue", "1" if pos and total and not mas.get("choose") else "")
    if sigue:  # PlayMedia(…,resume) no vale: Kodi 22 ya no mira el punto si se le da una dirección
        _rpc("Player.Open", item={"file": url}, options={"resume": True})
    else:
        xbmc.executebuiltin(f"PlayMedia({url},noresume)")


# ---------------------------------------------------------------- vigilar, desde el servicio
class Reanudar:
    def __init__(self, player, mon, siguiente):
        self.player, self.mon, self.siguiente = player, mon, siguiente
        siguiente.vigia = self._mirar
        self.info = None        # lo que Nebula preparó para el vídeo que se está viendo
        self.antes = None       # su línea de progreso antes de empezar
        self.archivo = None
        self.busca = 0         # desde cuándo se intenta saber qué vídeo es
        self.pos = self.total = self.desde = 0.0
        self.destino = 0.0      # adónde tenía que saltar
        self.saltos = 0
        self.final = None       # («fin» o «paro», info, posición, duración, quieto, antes)
        self.ajeno = False      # ha terminado un vídeo que no es de Nebula
        self.forzar = None      # (clave, segundo) tras una reconexión
        self.cortes, self.ultimo_corte, self.pos_corte = 0, -9999.0, 0.0
        self.igualar_en = time.time() + 15
        self.visto_pendiente = None
        self.apagado = None     # el temporizador (apagado.py)

    def preparado(self):
        """Nebula ha dejado listo un vídeo: qué había guardado antes de que empiece."""
        p = self.siguiente.pendiente
        if p.get("key") and p.get("ts") != self.visto_pendiente:
            self.visto_pendiente = p.get("ts")
            r = completo._leer(completo.USUARIO, "SELECT position, total, watched, play_count FROM progress WHERE key = ?", (p["key"],))
            self.antes = r[0] if r else None

    def terminado(self, fin):
        """Desde los avisos de Kodi: solo se apunta."""
        if self.info:
            self.final = (fin, self.info, self.pos, self.total, xbmc.getGlobalIdleTime(), self.antes)
        elif fin == "fin":
            self.ajeno = True
        self.info = self.archivo = None
        self.igualar_en = time.time() + 1.2

    def tick(self):
        self.preparado()
        if self.final:
            final, self.final = self.final, None
            self._acabar(*final)
        if self.ajeno:
            self.ajeno = False
            if self.apagado:
                self.apagado.acabado_ajeno()
        if self.player.isPlayingVideo():
            self._mirar()
        elif self.igualar_en and time.time() >= self.igualar_en:
            self.igualar_en = 0
            igualar()

    @staticmethod
    def _pedido(key):
        """El punto con el que se lanzó, si era esto: Kodi o Nebula podrían no haberlo tenido en cuenta."""
        home = xbmcgui.Window(10000)
        suya, _, resto = home.getProperty(DESTINO).partition("|")
        home.clearProperty(DESTINO)
        pos, _, cuando = resto.partition("|")
        return float(pos) if suya == key and time.time() - float(cuando) < 180 else 0.0

    def _mirar(self):
        try:
            archivo, pos, total = self.player.getPlayingFile(), self.player.getTime(), self.player.getTotalTime()
        except RuntimeError:
            return
        if archivo != self.archivo:
            self.archivo, self.info = archivo, None
            self.pos = self.total = 0.0
            self.busca = time.time()
        if not self.info and self.busca:
            llevo = time.time() - self.busca
            p = self.siguiente.que_es(archivo, llevo)
            if p or llevo > IDENTIFICAR_SEG:
                self.busca = 0
            if p:
                self.info, self.desde, self.saltos = p, time.time(), 0
                self.destino = max(float(p.get("resume") or 0), self._pedido(p.get("key")))
                if self.forzar and self.forzar[0] == p.get("key"):
                    self.destino = max(self.destino, self.forzar[1])
                self.forzar = None
        if not self.info:
            return
        if self.destino >= MINIMO and total > 0:  # ¿ha llegado adonde tenía que ir?
            llevo = time.time() - self.desde
            if pos >= self.destino - 20 or llevo > VIGILA_SEG or self.destino > total:
                self.destino = 0.0
            elif llevo > 4 + 6 * self.saltos and self.saltos < 3:
                self.saltos += 1
                log(f"no ha saltado a {int(self.destino)} s (va por {int(pos)}): otra vez")
                self.player.seekTime(self.destino)
                return
        if pos > 0:
            self.pos = pos
        if total > 0:
            self.total = total

    # -- ¿ha terminado o se ha cortado?
    def _acabar(self, fin, info, pos, total, quieto, antes):
        if self.siguiente.apagar or fin == "fin" and total > 0 and (pos >= total * VISTO or total - pos <= min(COLA, total * .15)):
            self.siguiente.apagar = False
            if self.apagado and self.apagado.acabado():
                return
        if fin != "fin" or total <= 0 or pos >= total * VISTO or total - pos <= min(COLA, total * .15):
            return
        if quieto < 3:  # se acaba de pulsar algo: lo ha terminado quien lo ve
            return
        log(f"la conexión se ha cortado en {int(pos)} de {int(total)} s", xbmc.LOGWARNING)
        guardar = pos if pos >= MINIMO else float(antes[0] or 0) if antes else 0.0
        self._deshacer(info["key"], guardar, antes)
        self._sin_siguiente(info)
        seguidos = time.time() - self.ultimo_corte < 600 and pos < self.pos_corte + MINIMO
        self.cortes = self.cortes + 1 if seguidos else 1
        self.ultimo_corte, self.pos_corte = time.time(), pos
        donde = time.strftime("%H:%M:%S", time.gmtime(guardar)).removeprefix("00:")
        if self.cortes > CORTES:
            xbmcgui.Dialog().notification("Se ha cortado la conexión", f"Guardado en {donde}", xbmcgui.NOTIFICATION_WARNING, 6000, False)
            return
        xbmcgui.Dialog().notification("Se ha cortado la conexión", "Volviendo a conectar…", xbmcgui.NOTIFICATION_INFO, 5000, False)
        if self.mon.waitForAbort(2 * self.cortes) or self.player.isPlaying():
            return
        self.forzar = (info["key"], max(0, guardar - 5))
        q = {"action": "play", "title_id": info["title_id"]}
        if info.get("season") is not None:
            q.update(season=info["season"], episode=info["episode"])
        self.siguiente.pedido = ((info["title_id"], info.get("season"), info.get("episode")), time.time())
        xbmc.executebuiltin(f"RunPlugin({completo.NEBULA}?{urlencode({**q, 'auto': 1})})")

    def _deshacer(self, key, pos, antes):
        """Nebula acaba de darlo por visto sin estarlo: vuelve a como estaba, con el punto del corte."""
        for _ in range(12):  # se espera a que lo haya apuntado, o lo haría después
            r = completo._leer(completo.USUARIO, "SELECT watched, position FROM progress WHERE key = ?", (key,))
            if r and r[0][0] and not r[0][1]:
                break
            if self.mon.waitForAbort(.25):
                return
        else:
            return
        try:
            con = sqlite3.connect(xbmcvfs.translatePath(completo.USUARIO), timeout=15)
            try:
                con.execute("UPDATE progress SET watched = ?, position = ?, play_count = ? WHERE key = ? AND watched = 1 AND position = 0",
                            (int(antes[2] or 0) if antes else 0, pos, int(antes[3] or 0) if antes else 0, key))
                con.commit()
            finally:
                con.close()
        except sqlite3.Error as exc:
            log(f"no se pudo recuperar el punto: {exc}", xbmc.LOGWARNING)

    def _sin_siguiente(self, info):
        """En una serie, Nebula abre entonces su cuenta atrás para el siguiente capítulo: se cancela."""
        if info.get("media_type") != "series" or not info.get("next"):
            return
        for _ in range(16):
            if xbmc.getCondVisibility("Window.IsActive(progressdialog)"):
                if self.mon.waitForAbort(.3):
                    return
                xbmc.executebuiltin("SendClick(10101,10)")
                self.mon.waitForAbort(.6)
                return
            if self.mon.waitForAbort(.15):
                return


def mas_memoria(marca):
    """Una sola vez: Kodi trae 20 MB para el vídeo por adelantado, muy justo para 4K. Se ve y se cambia en sus ajustes (Servicios → Caché)."""
    if os.path.exists(marca):
        return
    try:
        memoria = int("".join(c for c in xbmc.getInfoLabel("System.Memory(total)") if c.isdigit()) or 0)
        actual = (_rpc("Settings.GetSettingValue", setting="filecache.memorysize") or {}).get("value")
        if memoria >= 3000 and isinstance(actual, int) and 0 < actual <= 20:
            _rpc("Settings.SetSettingValue", setting="filecache.memorysize", value=MEMORIA)
            log(f"memoria para el vídeo: de {actual} a {MEMORIA} MB")
        with open(marca, "w", encoding="utf-8") as fh:
            fh.write("1")
    except (OSError, ValueError):
        pass
