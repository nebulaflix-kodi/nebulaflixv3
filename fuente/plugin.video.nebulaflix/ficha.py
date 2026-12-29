# -*- coding: utf-8 -*-
"""La ficha de un título: fondo, datos, sinopsis, botones y «Más como esta».

Es una ventana de la skin (script-nebulaflix-ficha.xml) que se rellena con el catálogo y el progreso de Nebula,
leídos directamente y en solo lectura: abre al momento. Reproducir, Mi lista y la elección de versión se le piden
a Nebula, como siempre. Desde «Más como esta» se pasa de un título a otro en la misma ventana; Atrás vuelve.
"""
import math
import threading
import time
from urllib.parse import urlencode

import xbmc
import xbmcgui
import xbmcvfs

import adornos
import cache
import completo
import gustos
import helper_tmdb

XML = "script-nebulaflix-ficha.xml"
VER, CAPITULOS, LISTA, TRAILER, VERSION, PRINCIPIO, PARECIDOS, BARRA = 3001, 3002, 3003, 3004, 3005, 3006, 3100, 3200
ATRAS = (9, 10, 92)
CAMPOS = ("titulo", "sinopsis", "fondo", "nota", "meta", "calidad", "hdr", "original", "imdb", "rt", "atmos", "idioma")


def en_lista(tid, serie):
    return bool(completo._leer(completo.USUARIO, "SELECT 1 FROM favorites WHERE title_id = ? AND media_type = ?",
                               (int(tid), "series" if serie else "movie")))


def parecidos(d, cuantos=24):
    """Del mismo tipo y categoría, por géneros en común, cercanía en el tiempo y popularidad."""
    generos = [g.strip() for g in d["generos"].split(",") if g.strip()]
    saga = completo._leer(completo.CATALOG, "SELECT collection FROM rb_titles WHERE id = ?", (int(d["id"]),))
    saga = saga[0][0] if saga and saga[0][0] else None
    if not generos and not saga:
        return []
    filas = completo._leer(
        completo.CATALOG, "SELECT id, media_type, title, year, genres, poster, rating, popularity, duration_sec, collection, release_date FROM rb_titles"
        " WHERE media_type = ? AND category = ? AND links > 0 AND id != ? AND poster != '' AND (genres LIKE ? OR collection = ?)",
        ("series" if d["serie"] else "movie", d["categoria"], int(d["id"]), f"%{generos[0] if generos else '¬'}%", saga or "¬"))
    ano = int(d["ano"] or 0)

    def puntos(f):
        suyos = {g.strip() for g in (f[4] or "").split(",")}
        comunes = sum(3 if n == 0 else 2 for n, g in enumerate(generos) if g in suyos)
        lejos = min(abs(int(f[3] or 0) - ano), 40) / 10 if ano else 0
        return ((100 if saga and f[9] == saga else 0) + comunes * 1.6 - max(0, len(suyos) - len(generos)) * .5 - lejos
                + math.log1p(float(f[7] or 0)) + min(float(f[6] or 0), 9) * .35)

    no = gustos.ocultos()
    return sorted((f for f in filas if str(f[0]) not in no), key=puntos, reverse=True)[:cuantos]


def elemento(f):
    """Una carátula: (id, tipo, título, año, géneros, póster, nota, popularidad, duración… y, lo último, la fecha de estreno)."""
    li = xbmcgui.ListItem(f[2] or "", offscreen=True)
    poster = completo._img(f[5], "w500") if f[5] else ""
    linea = [adornos.estreno(f[-1], f[3])] if f[3] else []
    if f[1] == "movie" and f[8]:
        linea.append(adornos.duracion(f[8]))
    if f[4]:
        linea.append(adornos.generos(f[4].split(","), 2))
    li.setProperties({"id": str(f[0]), "nbc": cache.imagen_fila(poster) if poster else "", "nbt": f[2] or "", "nbm": " · ".join(linea),
                      "nbr": f"{f[6]:.1f}".replace(".", ",") if f[6] and f[6] >= 1 else "", "nbo": "Película" if f[1] == "movie" else "Serie"})
    if poster:
        li.setArt({"poster": poster})
    return li


class Ficha(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.tid, self.pila, self.orden, self.d, self.toca, self.falta = None, [], None, {}, None, 0

    def preparar(self, tid):
        self.tid = str(tid)
        self.d = completo.ficha_catalogo(self.tid)
        return bool(self.d)

    def onInit(self):
        self.pintar()

    def pintar(self):
        d = self.d
        for k in CAMPOS:
            self.setProperty(k, d.get(k, ""))
        if d["original"] == d["titulo"]:
            self.setProperty("original", "")
        self.setProperty("largo", "1" if len(d["titulo"]) > 40 else "")
        self.setProperty("serie", "1" if d["serie"] else "")
        self.setProperty("trailer", "1" if d["tmdb"] and completo.hay(completo.CON_TRAILER) else "")
        self.logotipo()
        self.progreso()
        self.lista()
        lista = self.getControl(PARECIDOS)
        lista.reset()
        self.setFocusId(VER)
        lista.addItems([elemento(f) for f in parecidos(d)])

    def logotipo(self):
        """El logotipo del título si ya se conoce; si no, se busca mientras se mira la ficha."""
        quien, tid = ("tv" if self.d["serie"] else "movie", self.d["tmdb"]), self.tid
        url = helper_tmdb.logo(*quien) if quien[1] else ""
        self.setProperty("logo", url or "")

        def buscar():
            try:
                nuevo = helper_tmdb.buscar_logo(*quien)
                if nuevo and self.tid == tid and not self.orden:
                    self.setProperty("logo", nuevo)
            except Exception as exc:  # noqa: BLE001 - la ficha se ha cerrado entre medias, o no hay red
                xbmc.log(f"[plugin.video.nebulaflix] logotipo: {exc}", xbmc.LOGDEBUG)

        if url is None and completo.tmdb_enabled():
            threading.Thread(target=buscar, daemon=True).start()

    def progreso(self):
        pos = total = 0
        if self.d["serie"]:
            self.toca = completo.capitulo_que_toca(self.tid)
            empezada = bool(self.toca)
            self.toca = self.toca or completo.primer_capitulo(self.tid)
            if self.toca:
                pos, total = self.toca[2:]
            que = f" T{self.toca[0]} E{self.toca[1]}" if self.toca else ""
            texto = ("Continuar" if empezada else "Reproducir") + que
        else:
            r = completo._leer(completo.USUARIO, "SELECT position, total, watched FROM progress WHERE title_id = ? AND media_type = 'movie'"
                               " ORDER BY updated_at DESC LIMIT 1", (int(self.tid),))
            if r and not r[0][2]:
                pos, total = r[0][0] or 0, r[0][1] or 0
            texto = "Continuar" if pos > 60 and total else "Reproducir"
        self.setProperty("ver", texto)
        hay = pos > 60 and total > 0
        self.setProperty("visto", "1" if hay else "")
        self.getControl(BARRA).setPercent(max(2, min(98, 100 * pos / total)) if hay else 0)
        self.setProperty("quedan", adornos.quedan(pos, total) if hay else "")
        self.falta = (total - pos) if hay else total or self.duracion()
        self.termina()

    def duracion(self):
        """Lo que dura la película o el capítulo que toca, en segundos (0 si no se sabe)."""
        if not self.d["serie"]:
            return int(self.d["segundos"] or 0)
        if self.toca and self.d["tmdb"]:
            for f in cache.load(cache.tmdb_path(self.d["tmdb"], self.toca[0])) or []:
                if f.get("episode") == self.toca[1]:
                    if f.get("runtime"):
                        return int(f["runtime"])
        otro = completo._leer(completo.USUARIO, "SELECT total FROM progress WHERE title_id = ? AND media_type = 'series' AND total > 0"
                              " ORDER BY updated_at DESC LIMIT 1", (int(self.tid),))
        return int(otro[0][0]) if otro else 0  # lo que duraba el último que se vio

    def termina(self):
        """A qué hora acabaría si se pone ahora."""
        self.setProperty("termina", time.strftime("Termina a las %H:%M", time.localtime(time.time() + self.falta)) if self.falta > 60 else "")

    def lista(self):
        self.setProperty("enlista", "1" if en_lista(self.tid, self.d["serie"]) else "")

    def cambiar(self, tid):
        actual = self.tid
        if self.preparar(tid):
            self.pila.append(actual)
            self.pintar()
        else:
            self.preparar(actual)

    def terminar(self, orden):
        self.orden = orden
        self.close()

    def reproducir(self, **como):
        self.terminar((self.tid, self.toca[:2] if self.d["serie"] and self.toca else None, como))

    def onClick(self, control):
        if control == VER:
            self.reproducir()
        elif control == CAPITULOS:
            self.terminar(f"ActivateWindow(Videos,{completo.SELF}?{urlencode({'nb': 'show', 'title_id': self.tid})},return)")
        elif control == LISTA:
            completo.toggle_fav({"title_id": self.tid, "media": "series" if self.d["serie"] else "movie"})
            self.lista()
        elif control == TRAILER:
            xbmc.executebuiltin("ActivateWindow(busydialognocancel)")
            url = completo.trailer_url("tv" if self.d["serie"] else "movie", self.d["tmdb"])
            xbmc.executebuiltin("Dialog.Close(busydialognocancel)")
            if url:
                completo.sin_aviso()
                self.terminar(f"PlayMedia({url})")
            else:
                xbmcgui.Dialog().notification("NebulaFlix", "Este título no tiene tráiler en TMDB", xbmcgui.NOTIFICATION_INFO, 4000)
        elif control == VERSION:
            self.reproducir(choose=1)
        elif control == PRINCIPIO:
            self.reproducir(desde_cero=True)
        elif control == PARECIDOS:
            li = self.getControl(PARECIDOS).getSelectedItem()
            if li:
                self.cambiar(li.getProperty("id"))

    def onAction(self, action):
        self.termina()  # la ficha puede llevar un rato abierta
        if action.getId() in ATRAS:
            if self.pila:
                self.preparar(self.pila.pop())
                self.pintar()
            else:
                self.close()


def mostrar(tid):
    """Abre la ficha y devuelve lo que se ha pedido (una orden de Kodi), o None si solo se ha cerrado."""
    v = Ficha(XML, xbmcvfs.translatePath("special://skin/"), "Default", "1080i")
    try:
        if not v.preparar(tid):
            xbmcgui.Dialog().notification("NebulaFlix", "Nebula ya no tiene este título", xbmcgui.NOTIFICATION_INFO, 4000)
            return None
        v.doModal()
        return v.orden
    finally:
        del v


def ejecutar(orden):
    """Una orden de Kodi o, si es un vídeo de Nebula, (título, capítulo, cómo)."""
    if isinstance(orden, tuple):
        import reanudar
        reanudar.lanzar(*orden[:2], **orden[2])
    else:
        xbmc.executebuiltin(orden)


def ocupada():
    """¿Hay ya una ventana nuestra? Si la marca se quedó puesta de una que Kodi cerró de golpe, no cuenta."""
    try:
        desde = float(xbmcgui.Window(10000).getProperty("nbVentana") or 0)
    except ValueError:
        desde = 0
    return bool(desde) and (time.time() - desde < 5 or xbmc.getCondVisibility(
        " | ".join(f"Window.IsVisible(script-nebulaflix-{v}.xml)" for v in ("ficha", "buscar", "filtros", "calendario"))))


def ocupar():
    xbmcgui.Window(10000).setProperty("nbVentana", str(time.time()))


def abrir(tid):
    if ocupada():
        return
    ocupar()
    try:
        orden = mostrar(tid)
    finally:
        xbmcgui.Window(10000).clearProperty("nbVentana")
    if orden:
        ejecutar(orden)
