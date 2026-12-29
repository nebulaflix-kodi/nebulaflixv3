# -*- coding: utf-8 -*-
"""Aviso de «siguiente episodio» al final de cada capítulo.

En Palantir la ventana era de la skin, pero la abría y la rellenaba el plugin Palantir 3. Nebula no la
conoce: solo tiene un diálogo sencillo cuando el vídeo ya ha terminado. Aquí se encarga el servicio de
NebulaFlix · Filas, sin tocar Nebula:

- qué se está viendo y cuál es el siguiente se lee de lo que Nebula deja preparado al reproducir
  («nebula.pending») o, si no se llega a tiempo, de la propia dirección plugin://;
- el aviso sale en los últimos segundos, sobre el vídeo (script-nebulaflix-siguiente.xml, en la skin);
- al pasar de capítulo se para el actual y se le pide a Nebula el siguiente igual que lo hace él
  (action=play…&auto=1), así que el progreso, «visto» y la elección de enlace siguen siendo suyos.
  Como el vídeo se para antes de terminar, Nebula no enseña además su propio diálogo.

Solo actúa con la skin NebulaFlix, con «Pasar al siguiente episodio automáticamente» activado en Nebula
y si «Estilo UpNext» no está en Desactivado en los ajustes de la skin.
"""
import json
import sqlite3
import time
from urllib.parse import parse_qsl, urlencode, urlsplit

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

import apagado
import cache
import completo

SKIN = "skin.nebulaflix"
NEBULA_ID = "plugin.video.nebula"
NEBULA = f"plugin://{NEBULA_ID}/"
PENDING = "nebula.pending"
XML = "script-nebulaflix-siguiente.xml"
AVISO_SEG = 30        # el aviso sale cuando quedan estos segundos…
AVISO_MAX = 0.10      # …o el último 10 % si el capítulo es corto (Nebula da por visto a partir del 90 %)
SEGUIDOS = 3          # capítulos seguidos sin tocar el mando tras los que se pregunta «¿Seguís ahí?»
PREGUNTA_SEG = 60     # la pregunta sale antes que el aviso, para que dé tiempo a coger el mando
SIN_PREGUNTA = "Skin.HasSetting(nbSinPregunta)"
QUEDAN = "nbQuedan"   # «Quedan 5 capítulos» de lo que se está viendo: lo enseña la skin al empezar, con los mandos y en pausa
BOTON, PASAR = "nbSiguiente", "nbPasar"  # el botón de los mandos: a qué capítulo va, y que se ha pulsado
TERMINADO = 0.7       # si se pasa al siguiente a partir de aquí, el actual queda como visto (antes, se guarda por dónde iba)
IDENTIFICAR_SEG = 15  # recién empezado un vídeo, cuánto se insiste en saber qué es
PEDIDO_SEG = 60
CORTE_SEG = 1.5       # se cambia de capítulo un poco antes del final, para que Nebula no abra su diálogo
BTN_SIGUIENTE, BTN_CANCELAR, BARRA = 3001, 3002, 3010
ATRAS = (9, 10, 92, 216)  # parent dir, previous menu, back, …


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"[plugin.video.nebulaflix] siguiente: {msg}", level)


class Aviso(xbmcgui.WindowXMLDialog):
    """La ventana. Solo recoge lo que se pulsa; el tiempo lo lleva SiguienteEpisodio."""

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.eleccion = None

    def onClick(self, control_id):
        if control_id == BTN_SIGUIENTE:
            self.eleccion = "siguiente"
        elif control_id == BTN_CANCELAR:
            self.eleccion = "cancelar"

    def onAction(self, action):
        if action.getId() in ATRAS:
            self.eleccion = "cancelar"

    def progreso(self, pct):
        try:
            self.getControl(BARRA).setPercent(pct)
        except Exception:  # noqa: BLE001 - la ventana aún no ha terminado de abrirse
            pass


def elegir_siguiente(title_id, season, episode):
    """(temporada, episodio) que va después, según el catálogo de Nebula (en solo lectura)."""
    try:
        con = _catalogo()
        try:
            return con.execute(
                "SELECT season, episode FROM rb_episode_links WHERE title_id = ? "
                "AND (season > ? OR (season = ? AND episode > ?)) AND (season > 0 OR ? = 0) "
                "ORDER BY season, episode LIMIT 1", (title_id, season, season, episode, season)).fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        return None


def _catalogo():
    path = xbmcvfs.translatePath(cache.CATALOG)
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2)


def ficha(title_id, season, episode):
    """Textos e imagen del aviso: de TMDB si ya están guardados; si no, los de la serie en Nebula."""
    out = {"serie": "", "titulo": f"Episodio {episode}", "sinopsis": "", "imagen": "", "numero": f"{season}x{episode:02d}"}
    tmdb = ""
    try:
        con = _catalogo()
        try:
            row = con.execute("SELECT title, overview, tmdb_id FROM rb_titles WHERE id = ?", (title_id,)).fetchone()
        finally:
            con.close()
        if row:
            out["serie"], out["sinopsis"], tmdb = row[0] or "", row[1] or "", str(row[2] or "")
    except sqlite3.Error:
        pass
    out["imagen"] = xbmc.getInfoLabel("Player.Art(fanart)") or xbmc.getInfoLabel("Player.Art(tvshow.fanart)")
    if tmdb:
        files = cache.load(cache.tmdb_path(tmdb, season))
        if files is None and xbmc.getCondVisibility("System.AddonIsEnabled(plugin.video.themoviedb.helper)"):
            cache.request_tmdb(tmdb, [season])
        for f in files or []:
            if f.get("episode") == episode:
                out["titulo"] = f.get("title") or out["titulo"]
                out["imagen"] = (f.get("art") or {}).get("thumb") or out["imagen"]
                if f.get("plot") and (cache.es_castellano(f["plot"]) or not out["sinopsis"]):
                    out["sinopsis"] = f["plot"]
    return out


class SiguienteEpisodio:
    def __init__(self, player, mon):
        self.player, self.mon = player, mon
        self.pendiente = {}   # lo último que Nebula dejó preparado para reproducir
        self.pedido = (None, 0)  # (título, temporada, episodio) que ha pedido el servicio, y cuándo
        self.archivo = None   # vídeo ya identificado
        self.actual = None    # {title_id, season, episode, next} si es un capítulo de Nebula con siguiente
        self.hasta = 0        # hasta cuándo se intenta identificarlo
        self.cancelado = False
        self.pedida = False   # ficha de TMDB encargada
        self.solos = 0        # capítulos que han empezado solos desde que se tocó algo
        self.vigia = None     # quien apunta por dónde va el vídeo (reanudar.py): también mientras está el aviso
        self.apagar = False   # se ha parado porque toca apagar
        self.quieto = 0       # segundos sin tocar nada, la última vez que se miró
        self._borrar()

    # -- identificar lo que se ve
    def anotar_pendiente(self):
        """Nebula borra «nebula.pending» en cuanto arranca el vídeo: se guarda una copia al verlo."""
        raw = xbmcgui.Window(10000).getProperty(PENDING)
        if raw:
            try:
                self.pendiente = json.loads(raw)
            except ValueError:
                pass

    def que_es(self, archivo, llevo):
        """Lo que Nebula preparó para este vídeo. False: todavía no se sabe (o no es de Nebula).

        Recién empezado, ni la dirección ni el aviso de Nebula están siempre a tiempo: quien pregunta insiste.
        llevo = segundos desde que se empezó a preguntar por este vídeo.
        """
        p = self.pendiente
        suyo = bool(p.get("url")) and p["url"] in archivo
        url = xbmc.getInfoLabel("Player.FilenameAndPath")
        q = dict(parse_qsl(urlsplit(url).query)) if url.startswith(NEBULA) else {}
        try:
            tid = int(q.get("title_id") or 0)
            cual = (tid, int(q["season"]), int(q["episode"])) if q.get("season") and q.get("episode") else (tid, None, None)
        except ValueError:
            tid = 0
        if not tid:
            if suyo:
                return p
            if url.startswith("plugin://"):
                return False  # es de otro complemento: un tráiler, YouTube…
            cual, cuando = self.pedido
            if not cual or llevo < 1 or time.time() - cuando > PEDIDO_SEG:
                return False
            tid = cual[0]  # lo que pidió el propio servicio (así Kodi no da la dirección de Nebula)
        if (p.get("title_id"), p.get("season"), p.get("episode")) == cual:
            return p
        if llevo < 2:
            return False
        # el aviso de Nebula se ha escapado: se saca de la dirección
        serie = cual[1] is not None
        return {"title_id": tid, "season": cual[1], "episode": cual[2], "media_type": "series" if serie else "movie",
                "key": "e:%d:%d:%d" % cual if serie else f"m:{tid}", "next": elegir_siguiente(*cual) if serie else None}

    def _identificar(self, archivo, llevo):
        info = self.que_es(archivo, llevo)
        if not info:
            return False
        info = {k: info.get(k) for k in ("title_id", "season", "episode", "next")}
        if info["season"] is None:
            return None  # una película
        if info.get("next"):
            tem, cap = info["next"]
            xbmcgui.Window(10000).setProperty(BOTON, f"Temporada {tem}, episodio {cap}" if tem != info["season"] else f"Episodio {cap}")
        if info.get("title_id"):
            xbmcgui.Window(10000).setProperty(QUEDAN, completo.quedan_capitulos(info["title_id"], info["season"], info["episode"])[1])
        return info if info.get("next") else None

    @staticmethod
    def _activado():
        if xbmc.getSkinDir() != SKIN or xbmc.getInfoLabel("Skin.String(UpNext)") == "Desactivado":
            return False
        try:
            return xbmcaddon.Addon(NEBULA_ID).getSetting("upnext") != "false"
        except RuntimeError:
            return False

    def _quedan(self):
        """(segundos que quedan, duración) o None si no se está reproduciendo."""
        try:
            total = self.player.getTotalTime()
            return (total - self.player.getTime(), total) if total > 0 else None
        except RuntimeError:
            return None

    # -- desde el bucle del servicio, dos veces por segundo
    def tick(self):
        self.anotar_pendiente()
        quieto = xbmc.getGlobalIdleTime()
        if quieto < self.quieto:  # se ha pulsado algo
            self.solos = 0
        self.quieto = quieto
        if not self.player.isPlayingVideo():
            if self.archivo:
                self._borrar()
                self.pedido = (None, 0)  # ya se ha visto: lo que se ponga ahora es otra cosa
            self.archivo = self.actual = None
            return
        try:
            archivo = self.player.getPlayingFile()
        except RuntimeError:
            return
        if archivo != self.archivo:
            self.archivo, self.actual, self.cancelado, self.pedida = archivo, None, False, False
            self._borrar()
            self.hasta = time.time() + IDENTIFICAR_SEG
        if self.actual is None and self.hasta:
            # recién empezado, Kodi puede no tener todavía la dirección: se insiste unos segundos
            info = self._identificar(archivo, IDENTIFICAR_SEG - (self.hasta - time.time()))
            if info is not False or time.time() > self.hasta:
                self.hasta = 0
            self.actual = info or None
        if not self.actual:
            return
        if xbmcgui.Window(10000).getProperty(PASAR):
            self._pasar()
            return
        t = self._quedan()
        if not t:
            return
        quedan, total = t
        if apagado.capitulos() == 1:  # el temporizador: este es el último de hoy
            if quedan <= CORTE_SEG:
                self.apagar = True
                self.player.stop()  # antes del final, para que Nebula no abra su diálogo; ya lo ha dado por visto
            return
        pregunta = self.solos >= SEGUIDOS - 1 and not xbmc.getCondVisibility(SIN_PREGUNTA)
        aviso = min(PREGUNTA_SEG if pregunta else AVISO_SEG, total * AVISO_MAX)
        if not self.pedida and quedan < aviso + 120:  # con dos minutos de margen, por si TMDB Helper tarda
            self.pedida = True
            ficha(self.actual["title_id"], *self.actual["next"])
        if quedan > aviso:
            self.cancelado = False  # si se rebobina, vuelve a avisar
            return
        if self.cancelado:
            if quedan <= CORTE_SEG and self._activado():
                self.player.stop()  # se eligió «Cancelar»: que Nebula tampoco pase al siguiente
            return
        if self._activado() and xbmc.getCondVisibility("Window.IsActive(fullscreenvideo) | Window.IsActive(videoosd)"):
            self._avisar(aviso, pregunta)

    @staticmethod
    def _borrar():
        for prop in (QUEDAN, BOTON, PASAR):
            xbmcgui.Window(10000).clearProperty(prop)

    def _pasar(self):
        """Se ha pulsado «Siguiente episodio» en los mandos."""
        t = self._quedan()
        este = {k: self.actual[k] for k in ("title_id", "season", "episode")}
        self.solos = 0
        if t and t[0] <= t[1] * (1 - TERMINADO):
            apagado.uno_menos()  # cuenta como visto
        self._reproducir(*self.actual["next"], visto=este if t and t[0] <= t[1] * (1 - TERMINADO) else None)

    def _avisar(self, aviso, pregunta=False):
        season, episode = self.actual["next"]
        win = Aviso(XML, xbmcvfs.translatePath("special://skin/"), "", "1080i")
        for k, v in ficha(self.actual["title_id"], season, episode).items():
            win.setProperty(k, v)
        if pregunta:
            win.setProperty("cabecera", "¿SEGUÍS AHÍ?")
        else:
            quedan = completo.quedan_capitulos(self.actual["title_id"], season, episode)[1]
            win.setProperty("cabecera", "SIGUIENTE EPISODIO" + (f"  ·  {quedan}" if quedan else ""))
        win.setProperty("si", "Sí, seguir" if pregunta else "Ver ahora")
        win.setProperty("no", "Parar" if pregunta else "Cancelar")
        win.setProperty("segundos", str(int(aviso)))
        xbmc.executebuiltin("Dialog.Close(videoosd)")
        win.show()
        saltar = parar = False
        try:
            while not self.mon.waitForAbort(0.2):
                t = self._quedan()
                if t is None or not self.player.isPlayingVideo() or self.player.getPlayingFile() != self.archivo:
                    break
                if self.vigia:
                    self.vigia()
                quedan = t[0]
                if pregunta and (win.eleccion == "cancelar" or (win.eleccion is None and quedan <= CORTE_SEG)):
                    parar = True
                    break
                if win.eleccion == "cancelar":
                    self.cancelado = True
                    break
                if win.eleccion == "siguiente" or quedan <= CORTE_SEG:
                    self.solos = 0 if win.eleccion else self.solos + 1
                    saltar = True
                    break
                if quedan > aviso + 3:  # se ha rebobinado
                    break
                win.setProperty("segundos", str(max(1, int(quedan - CORTE_SEG + 1))))
                win.progreso(0 if pregunta else 100 * min(1, max(0, 1 - (quedan - CORTE_SEG) / max(1, aviso - CORTE_SEG))))
        except RuntimeError:  # el vídeo ha terminado entre una comprobación y otra
            pass
        finally:
            win.close()
            del win
        self.quieto = xbmc.getGlobalIdleTime()
        if parar:
            log("nadie ha contestado, o se ha elegido parar")
            self.solos = 0
            self.cancelado = True
            self.player.stop()
            return
        if saltar:
            apagado.uno_menos()
            self._reproducir(season, episode)

    def _reproducir(self, season, episode, visto=None):
        title_id = self.actual["title_id"]
        log(f"paso a {season}x{episode:02d} (título {title_id})")
        self.archivo = self.actual = None
        self.player.stop()
        fin = time.time() + 5
        while self.player.isPlaying() and time.time() < fin and not self.mon.waitForAbort(0.1):
            pass
        if self.mon.waitForAbort(0.7):  # deja que Nebula guarde el progreso del que termina
            return
        if visto:  # a falta de los créditos Nebula aún no lo da por visto
            xbmc.executebuiltin(f"RunPlugin({NEBULA}?{urlencode({'action': 'watched', 'media': 'series', **visto, 'value': 1})})", True)
        self._borrar()
        self.pedido = ((title_id, season, episode), time.time())
        q = {"action": "play", "title_id": title_id, "season": season, "episode": episode, "auto": 1}
        xbmc.executebuiltin(f"RunPlugin({NEBULA}?{urlencode(q)})")
