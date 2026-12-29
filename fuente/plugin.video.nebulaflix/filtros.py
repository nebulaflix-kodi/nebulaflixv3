# -*- coding: utf-8 -*-
"""Filtrar el catálogo: tipo, género, época, nota, calidad y lo demás, sumando entre sí y contando al momento.

Todo sale del catálogo de Nebula y de las notas guardadas, en solo lectura y sin internet. Los títulos del tipo elegido
se leen una vez; lo que hace falta para «calidad», solo si se marca. La ventana: script-nebulaflix-filtros.xml.
"""
import time

import xbmcgui

import adornos
import audio
import completo
import ficha
import gustos
import notas
import ventana

TIPO, GENERO, EPOCA, NOTA, CALIDAD, ADEMAS, QUITAR, RESULTADOS = 3200, 3201, 3202, 3203, 3204, 3205, 3210, 3100
CUANTOS = 240
ULTIMOS = "nbFiltros"
TIPOS = [("Películas", "media_type = 'movie' AND category = 'Película'"), ("Series", "media_type != 'movie' AND category = 'General'"),
         ("Dibujos", "category = 'Dibujo'"), ("Anime", "category = 'Anime'"), ("Documentales", "category = 'Documental'")]
EPOCAS = [("Desde 2020", 2020, 9999), ("2010–2019", 2010, 2019), ("2000–2009", 2000, 2009), ("Años 90", 1990, 1999), ("Años 80", 1980, 1989),
          ("Clásicas", 1, 1979)]
NOTAS = [("Más de 6", 6), ("Más de 7", 7), ("Más de 8", 8)]
CALIDADES = ["4K", "Dolby Vision", "Dolby Atmos", "En español"]
SIN_VER, CORTA = "Sin ver", "Menos de 2 h"
# TMDB junta en las series lo que en el cine va separado: así se filtra igual en todo
JUNTOS = {"Acción y aventura": ("Acción", "Aventura"), "Ciencia ficción y fantasía": ("Ciencia ficción", "Fantasía"), "Bélica y política": ("Bélica",)}
CORTOS = {"Película de TV": "Para TV"}


class Ocupado(Exception):
    """Nebula está escribiendo en su catálogo y ahora no se puede leer."""


def _catalogo(consulta):
    r = completo._leer(completo.CATALOG, consulta, (), .1)
    if r is None:
        raise Ocupado
    return r


def _de_calidad(cual, serie):
    """Los títulos que tienen algún enlace así."""
    tabla = "rb_episode_links" if serie else "rb_movie_links"
    leer = lambda donde: {t for t, in _catalogo(f"SELECT DISTINCT title_id FROM {tabla} WHERE {donde}")}  # noqa: E731
    if cual == "4K":
        return leer("lower(quality) IN ('4k', '2160p')")
    if cual == "Dolby Vision":
        return leer("hdr = 1 AND (mediainfo LIKE '%\"DV%' OR upper(raw_quality) LIKE '%DV%' OR upper(raw_quality) LIKE '%DOLBY%VISION%')")
    if cual == "Dolby Atmos":
        return leer("mediainfo LIKE '%atmos%' OR info LIKE '%atmos%' OR raw_quality LIKE '%atmos%' OR filename LIKE '%atmos%'")
    out = leer("mediainfo LIKE '%\"spa\"%' OR mediainfo LIKE '%\"es\"%'")
    return out | {t for t, a, i, r in _catalogo(f"SELECT DISTINCT title_id, audio, info, raw_quality FROM {tabla}")
                  if t not in out and audio.ESPANOL.search(f"{a or ''} {i or ''} {r or ''}")}


class Catalogo:
    """Los títulos de un tipo, y cuáles pasan unos filtros."""

    def __init__(self, tipo):
        self.titulos = _catalogo(
            "SELECT id, media_type, title, year, genres, poster, rating, popularity, duration_sec, tmdb_id, release_date FROM rb_titles"
            f" WHERE links > 0 AND poster != '' AND {TIPOS[tipo][1]} ORDER BY popularity DESC")
        no = gustos.ocultos()
        self.titulos = [f for f in self.titulos if str(f[0]) not in no]
        self.solo_series = all(f[1] != "movie" for f in self.titulos)
        cuantos = {}
        self.generos = {}
        for f in self.titulos:
            suyos = {x for g in (f[4] or "").split(",") if g.strip()
                     for x in JUNTOS.get(adornos.INGLES.get(g.strip(), g.strip()), (adornos.INGLES.get(g.strip(), g.strip()),))}
            self.generos[f[0]] = suyos
            for g in suyos:
                cuantos[g] = cuantos.get(g, 0) + 1
        obvios = {"Documental"} if TIPOS[tipo][0] == "Documentales" else {"Animación"} if TIPOS[tipo][0] in ("Dibujos", "Anime") else set()
        self.lista_generos = sorted([g for g in sorted(cuantos, key=cuantos.get, reverse=True) if g not in obvios][:12], key=adornos.simple)
        self._calidad, self._imdb, self._vistos = {}, None, None

    def calidad(self, cual):
        if cual not in self._calidad:
            out = set()
            if any(f[1] == "movie" for f in self.titulos):
                out |= _de_calidad(cual, False)
            if any(f[1] != "movie" for f in self.titulos):
                out |= _de_calidad(cual, True)
            self._calidad[cual] = out
        return self._calidad[cual]

    def nota(self, f):
        if self._imdb is None:
            self._imdb = {(t, i): n for t, i, n in completo._leer(notas.CARPETA + "notas.sqlite", "SELECT tipo, tmdb, imdb FROM notas WHERE imdb > 0", ())}
        n = self._imdb.get(("movie" if f[1] == "movie" else "show", int(f[9] or 0))) or f[6] or 0
        return float(n) / 10 if float(n) > 10 else float(n)

    def vistos(self):
        if self._vistos is None:
            self._vistos = {t for t, in completo._leer(completo.USUARIO, "SELECT DISTINCT title_id FROM progress", ())}
        return self._vistos

    def filtrar(self, m):
        """m: {control: {marcados}}"""
        out = self.titulos
        if m[GENERO]:
            out = [f for f in out if m[GENERO] <= self.generos[f[0]]]
        if m[EPOCA]:
            tramos = [(a, b) for n, a, b in EPOCAS if n in m[EPOCA]]
            out = [f for f in out if any(a <= int(f[3] or 0) <= b for a, b in tramos)]
        for c in m[CALIDAD]:
            suyos = self.calidad(c)
            out = [f for f in out if f[0] in suyos]
        if SIN_VER in m[ADEMAS]:
            out = [f for f in out if f[0] not in self.vistos()]
        if CORTA in m[ADEMAS]:
            out = [f for f in out if f[1] != "movie" or 0 < int(f[8] or 0) < 7200]
        if m[NOTA]:
            minimo = next(v for n, v in NOTAS if n in m[NOTA])
            out = [f for f in out if self.nota(f) >= minimo]
        return out


class Filtros(ventana.Ventana):
    XML = "script-nebulaflix-filtros.xml"

    def preparar(self, seccion=""):
        self.tipo = next((n for n, (t, _) in enumerate(TIPOS) if t == seccion), 0)
        self.m = {c: set() for c in (GENERO, EPOCA, NOTA, CALIDAD, ADEMAS)}
        if seccion == "4K":
            self.m[CALIDAD].add("4K")
        self.catalogo, self.hecho, self.toca, self.ids = None, None, None, None
        self.toco = False
        self.luego = 0  # el catálogo estaba ocupado: cuándo volver a mirar

    def empezar(self):
        self.poner(TIPO, [t for t, _ in TIPOS], {TIPOS[self.tipo][0]})
        self.poner(EPOCA, [e[0] for e in EPOCAS], set())
        self.poner(NOTA, [n for n, _ in NOTAS], set())
        self.poner(CALIDAD, CALIDADES, self.m[CALIDAD])
        self.setFocusId(TIPO)  # lo demás, en la primera vuelta

    def cargar(self):
        self.catalogo = Catalogo(self.tipo)
        self.m[GENERO] &= set(self.catalogo.lista_generos)
        self.poner(GENERO, self.catalogo.lista_generos, self.m[GENERO])
        self.m[ADEMAS] &= {SIN_VER} if self.catalogo.solo_series else {SIN_VER, CORTA}
        self.poner(ADEMAS, [SIN_VER] if self.catalogo.solo_series else [SIN_VER, CORTA], self.m[ADEMAS])
        self.hecho = None
        if not self.toco and self.getFocusId() == TIPO:  # recién abierta
            self.setFocusId(GENERO)

    def poner(self, control, nombres, marcados):
        c = self.getControl(control)
        c.reset()
        out = []
        for n in nombres:
            li = xbmcgui.ListItem(CORTOS.get(n, n), offscreen=True)
            li.setProperties({"id": n, "si": "1" if n in marcados else ""})
            out.append(li)
        c.addItems(out)

    def vuelta(self):
        if self.toca:  # un filtro pulsado
            control, n = self.toca
            self.toca, self.toco, self.luego = None, True, 0
            if control == TIPO:
                self.tipo = next(i for i, (t, _) in enumerate(TIPOS) if t == n)
                self.marcar(TIPO, {n})
                self.catalogo = None
            else:
                m = self.m[control]
                if n in m:
                    m.discard(n)
                elif control == NOTA:
                    m.clear()
                    m.add(n)
                else:
                    m.add(n)
                self.marcar(control, m)
                self.hecho = None
        if (self.catalogo is None or self.hecho is None) and time.time() >= self.luego:
            try:
                if self.catalogo is None:
                    self.cargar()
                filas = self.catalogo.filtrar(self.m)
            except Ocupado:  # se dice y se mira otra vez en un segundo
                self.luego = time.time() + 1
                self.setProperty("cuantos", "Un momento…")
                self.setProperty("espera", completo.ACTUALIZANDO)
                self.setProperty("nada", "")
                self.ids = []
                self.getControl(RESULTADOS).reset()
                return
            self.hecho = True
            self.setProperty("espera", "")
            nombre = TIPOS[self.tipo][0].lower()
            n = f"{len(filas):,}".replace(",", ".")
            uno = {"películas": "película", "dibujos": "título", "anime": "título", "documentales": "documental"}.get(nombre, "serie")
            self.setProperty("cuantos", f"{n} {uno if len(filas) == 1 else nombre if nombre not in ('dibujos', 'anime') else 'títulos'}" if filas else "Ninguno cumple todo")
            puestos = [x for c in (GENERO, EPOCA, NOTA, CALIDAD, ADEMAS) for x in sorted(self.m[c])]
            self.setProperty("puestos", " · ".join(puestos))
            self.setProperty("nada", "" if filas else "1")
            ids = [f[0] for f in filas[:CUANTOS]]
            if ids != self.ids:
                self.ids = ids
                c = self.getControl(RESULTADOS)
                c.reset()
                c.addItems([ficha.elemento(f) for f in filas[:CUANTOS]])

    def marcar(self, control, marcados):
        c = self.getControl(control)
        for i in range(c.size()):
            li = c.getListItem(i)
            li.setProperty("si", "1" if li.getProperty("id") in marcados else "")

    def onClick(self, control):
        if control == RESULTADOS:
            self.ver = self.elegido(RESULTADOS)
        elif control == QUITAR:
            for c, m in self.m.items():
                m.clear()
                self.marcar(c, m)
            self.hecho = None
        elif TIPO <= control <= ADEMAS:
            self.toca = (control, self.elegido(control))


def abrir(seccion=""):
    return ventana.abrir(Filtros, seccion)
