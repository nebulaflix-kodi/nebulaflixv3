# -*- coding: utf-8 -*-
"""Búsqueda al momento: las carátulas salen mientras se escribe.

Busca en el índice que Nebula mantiene en su propio catálogo, en solo lectura y sin internet. La ventana es de la
skin (script-nebulaflix-buscar.xml): letras para el mando y una casilla para quien tenga teclado; las dos escriben
en el mismo sitio. La búsqueda completa de Nebula sigue en «Más opciones».
"""
import math
import threading
import time

import xbmc
import xbmcgui
import xbmcvfs

import completo
import ficha
import helper_tmdb
import personas
from adornos import simple

XML = "script-nebulaflix-buscar.xml"
TECLAS, TEXTO, RESULTADOS, BORRAR, ESPACIO, VACIAR, OTRAS, FILTRAR, GENTE, SUYOS = 3000, 3001, 3100, 3011, 3010, 3012, 3013, 3014, 3200, 3101
ATRAS = (10, 92)
CUANTOS = 60
ULTIMA = "nbBusqueda"
COLUMNAS = "t.id, t.media_type, t.title, t.year, t.genres, t.poster, t.rating, t.popularity, t.duration_sec"


def populares():
    return completo._leer(completo.CATALOG, f"SELECT {COLUMNAS}, t.release_date FROM rb_titles t WHERE links > 0 AND poster != '' AND category != 'Anime'"
                          " AND year >= strftime('%Y', 'now') - 2 ORDER BY popularity DESC LIMIT 30", (), .1)


def buscar(texto):
    """Primero lo que empieza así; luego, lo que tiene una palabra que empieza así; luego, lo que lo contiene. None: el catálogo está ocupado."""
    q = simple(texto)
    if not q:
        return populares()
    junto = q.replace(" ", "")
    palabras = q.split()
    donde = " AND ".join("(instr(s.title_norm, ?) OR instr(s.orig_norm, ?) OR instr(s.coll_norm, ?))" for _ in palabras)
    args = [p for p in palabras for _ in range(3)]
    filas = completo._leer(
        completo.CATALOG, f"SELECT {COLUMNAS}, s.title_norm, s.orig_norm, s.title_compact, s.orig_compact, s.coll_norm, t.release_date FROM _nebula_search s"
        f" JOIN rb_titles t ON t.id = s.title_id WHERE t.links > 0 AND (({donde}) OR instr(s.title_compact, ?) OR instr(s.orig_compact, ?))"
        , [*args, junto, junto], .1)
    if filas == [] and len(junto) > 2:  # catálogo sin índice todavía
        filas = completo._leer(completo.CATALOG, f"SELECT {COLUMNAS}, t.release_date FROM rb_titles t WHERE links > 0 AND title LIKE ? LIMIT 200", (f"%{texto.strip()}%",), .1)
        filas = filas and [(*f[:-1], simple(f[2] or ""), "", simple(f[2] or "").replace(" ", ""), "", "", f[-1]) for f in filas]
    if filas is None:
        return None

    def puntos(f):
        mejor = 0
        for norm, compacto in ((f[9], f[11]), (f[10], f[12])):
            if not norm:
                continue
            if norm == q:
                p = 100
            elif norm.startswith(q + " "):
                p = 72
            elif norm.startswith(q) or compacto.startswith(junto):
                p = 62
            elif f" {q}" in norm:
                p = 50 if f" {q} " in norm + " " else 44
            elif all(f" {w}" in " " + norm for w in palabras):
                p = 34
            elif junto in compacto:
                p = 14
            else:
                p = 6
            mejor = max(mejor, p)
        return mejor + min(math.log1p(float(f[7] or 0)) * 7, 42) + min(float(f[6] or 0), 9) * .4

    return sorted(filas, key=puntos, reverse=True)[:CUANTOS]


FOTOS = "special://profile/addon_data/plugin.video.nebulaflix/fotos.json"


def poner_fotos(ventana, gente):
    try:
        _poner_fotos(ventana, gente)
    except Exception as exc:  # noqa: BLE001 - se ha cerrado la búsqueda entre medias
        xbmc.log(f"[plugin.video.nebulaflix] fotos: {exc}", xbmc.LOGDEBUG)


def _poner_fotos(ventana, gente):
    """Las caras, mientras se miran los resultados: de TMDB, una vez por persona."""
    sabidas = helper_tmdb._json(FOTOS)
    for n, (_, nombre, _) in enumerate(gente):
        if nombre not in sabidas:
            if not completo.tmdb_enabled():
                return
            time.sleep(.25)
            if ventana.gente != gente or not ventana.abierta:  # se ha seguido escribiendo
                return
            cara = helper_tmdb.foto(nombre)
            if cara is None:
                continue
            sabidas = {**helper_tmdb._json(FOTOS), nombre: cara}
            helper_tmdb._json(FOTOS, sabidas)
        if ventana.gente == gente and ventana.abierta and sabidas[nombre]:
            ventana.getControl(GENTE).getListItem(n).setProperty("foto", sabidas[nombre])


class Buscar(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.lista, self.hecha, self.ids, self.orden, self.abierta, self.ver = False, None, None, None, True, None
        self.gente, self.persona, self.hilo = [], None, None
        self.luego = 0  # el catálogo estaba ocupado: cuándo volver a mirar

    def onInit(self):
        if self.lista:
            return
        teclas = self.getControl(TECLAS)
        teclas.addItems([xbmcgui.ListItem(c, offscreen=True) for c in "abcdefghijklmnopqrstuvwxyz1234567890"])
        ultima = xbmcgui.Window(10000).getProperty(ULTIMA)
        if ultima:
            self.getControl(TEXTO).setText(ultima)
        self.lista = True
        # con teclado físico se escribe directamente; con mando, a las letras
        self.setFocusId(TEXTO if xbmc.getCondVisibility("System.Platform.Windows | System.Platform.OSX") else TECLAS)

    def texto(self):
        return self.getControl(TEXTO).getText()

    def escribir(self, texto):
        self.getControl(TEXTO).setText(texto)

    def atender(self):
        """Una vuelta: si ha cambiado lo escrito, busca y pinta."""
        if not self.lista:
            return
        if self.ver:
            tid, self.ver = self.ver, None
            self.orden = ficha.mostrar(tid)
            if self.orden:
                self.abierta = False
                self.close()
            return
        t = self.texto()
        if self.luego and t == self.hecha and time.time() < self.luego:
            return
        if self.persona and t == self.hecha:
            filas = self.de_persona(self.persona[0])
            if not self.ocupado(filas):
                (_, nombre, _), self.persona = self.persona, None
                self.pintar(filas, nombre)
            return
        if t == self.hecha and not self.luego:
            return
        self.hecha, self.persona = t, None
        filas, gente = buscar(t), personas.buscar(t)
        if not self.ocupado(filas) and (filas or not gente):
            self.pintar(filas)
        if gente != self.gente:
            self.gente = gente
            c = self.getControl(GENTE)
            c.reset()
            for _, nombre, n in gente:
                li = xbmcgui.ListItem(nombre, offscreen=True)
                li.setProperty("cuantos", f"{n} título{'s' if n != 1 else ''}")
                c.addItem(li)
            self.setProperty("gente", "1" if gente else "")
            if gente:
                self.hilo = threading.Thread(target=poner_fotos, args=(self, gente), daemon=True)
                self.hilo.start()
        if gente and filas == []:  # ningún título se llama así: los de la primera persona
            self.persona = gente[0]

    def ocupado(self, filas):
        """Si Nebula está escribiendo en su catálogo: se dice, las personas salen igual y se mira otra vez en un segundo."""
        if filas is not None:
            if self.luego:
                self.luego = 0
                self.setProperty("espera", "")
            return False
        if not self.luego:
            self.pintar([])
            self.setProperty("espera", completo.ACTUALIZANDO)
        self.setProperty("nada", "")
        self.setProperty("cuantos", "Un momento…")
        self.setProperty("escrito", "1" if simple(self.hecha or "") else "")
        self.luego = time.time() + 1
        return True

    @staticmethod
    def de_persona(pid):
        ids = personas.titulos(pid)
        if ids is None:
            return None
        ids, filas = [t for t, _ in ids], []
        for n in range(0, len(ids), 400):
            trozo = ids[n:n + 400]
            r = completo._leer(completo.CATALOG, f"SELECT {COLUMNAS}, t.release_date FROM rb_titles t WHERE id IN ({','.join('?' * len(trozo))})", trozo, .1)
            if r is None:
                return None
            filas += r
        return sorted(filas, key=lambda f: -float(f[7] or 0))[:120]

    def pintar(self, filas, persona=""):
        t = self.hecha or ""
        escrito = bool(simple(t))
        self.setProperty("escrito", "1" if escrito else "")
        self.setProperty("cuantos", f"De {persona}" if persona else "" if not escrito else "Sin resultados" if not filas else
                         f"{len(filas)}{'+' if len(filas) == CUANTOS else ''} resultado{'s' if len(filas) != 1 else ''}")
        self.setProperty("nada", "1" if escrito and not filas and not persona else "")
        ids = [f[0] for f in filas]
        if ids != self.ids:
            self.ids = ids
            for control in (RESULTADOS, SUYOS):  # la misma lista en dos alturas: con la fila de personas y sin ella
                c = self.getControl(control)
                c.reset()
                c.addItems([ficha.elemento(f) for f in filas])

    def onClick(self, control):
        if control == TECLAS:
            li = self.getControl(TECLAS).getSelectedItem()
            if li:
                self.escribir(self.texto() + li.getLabel())
        elif control == ESPACIO:
            if self.texto() and not self.texto().endswith(" "):
                self.escribir(self.texto() + " ")
        elif control == BORRAR:
            self.escribir(self.texto()[:-1])
        elif control == VACIAR:
            self.escribir("")
        elif control == OTRAS:
            self.orden = "ActivateWindow(1107)"
            self.cerrar()
        elif control == FILTRAR:
            self.orden = f"RunPlugin({completo.SELF}?do=filtros)"
            self.cerrar()
        elif control == GENTE:
            n = self.getControl(GENTE).getSelectedPosition()
            if 0 <= n < len(self.gente):
                self.persona = self.gente[n]
        elif control in (RESULTADOS, SUYOS):
            li = self.getControl(control).getSelectedItem()
            if li:
                self.ver = li.getProperty("id")

    def onAction(self, action):
        if action.getId() in ATRAS:
            self.cerrar()
        elif action.getId() in (9, 110) and self.getFocusId() != TEXTO:  # retroceso
            self.escribir(self.texto()[:-1]) if self.texto() else self.cerrar()

    def cerrar(self):
        self.abierta = False
        self.close()


def abrir():
    casa = xbmcgui.Window(10000)
    if ficha.ocupada():
        return
    ficha.ocupar()
    v = Buscar(XML, xbmcvfs.translatePath("special://skin/"), "Default", "1080i")
    try:
        v.show()
        mon = xbmc.Monitor()
        while v.abierta and not mon.abortRequested():
            v.atender()
            mon.waitForAbort(0.08)
        if v.hecha is not None:
            casa.setProperty(ULTIMA, v.hecha if v.orden else "")
        v.close()
        orden = v.orden
    finally:
        casa.clearProperty("nbVentana")
        del v
    if orden:
        ficha.ejecutar(orden)
