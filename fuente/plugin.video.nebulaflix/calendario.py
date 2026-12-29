# -*- coding: utf-8 -*-
"""Próximos capítulos de las series que sigues (las empezadas y las de Mi lista) y de aquella desde la que se abre.

Las fechas son de TMDB, a través de TMDB Helper: el servicio las mira una vez al día y las deja apuntadas, así que la
ventana (script-nebulaflix-calendario.xml) abre al momento.
"""
import datetime
import json
import os
import time

import xbmcgui
import xbmcvfs

import completo
import helper_tmdb
import rapidas
import ventana

ARCHIVO = "special://profile/addon_data/plugin.video.nebulaflix/calendario.json"
CADA = 20 * 3600
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
MUDOS = 3  # seguidas sin contestar: TMDB no está, y no se insiste
VIVA = ("Returning Series", "In Production", "Planned", "Pilot")


def leer():
    try:
        with open(xbmcvfs.translatePath(ARCHIVO), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _guardar(datos):
    ruta = xbmcvfs.translatePath(ARCHIVO)
    paso = rapidas.tmp(ruta)
    try:
        with open(paso, "w", encoding="utf-8") as fh:
            json.dump(datos, fh, ensure_ascii=False)
        os.replace(paso, ruta)
    except OSError:  # se volverán a mirar
        rapidas.borrar(paso)


def _caducada(x):
    """Las terminadas se miran una vez al mes; el resto, cada día."""
    lejos = x and x.get("estado") and x["estado"] not in VIVA and not x.get("fecha")
    return not x or time.time() - x.get("mirado", 0) >= (30 * 86400 if lejos else CADA)


def mirar(tid):
    """Pregunta por una serie. None si TMDB Helper no contesta."""
    tmdb = completo._tmdb_of(tid)
    x = helper_tmdb.proximo(tmdb) if tmdb else {"estado": ""}
    if x is None:
        return None
    x["estado"] = x["estado"] or leer().get(tid, {}).get("estado", "")
    return {**x, "mirado": int(time.time())}


def apuntar(nuevas, siguen):
    antes = leer()
    ahora = {t: x for t, x in {**antes, **nuevas}.items() if t in siguen}
    if ahora != antes:
        _guardar(ahora)


def actualizar(parar):
    """Desde el servicio, de una en una."""
    if not completo.tmdb_enabled():
        return
    antes, nuevas, mudos = leer(), {}, 0
    siguen = completo._series_seguidas()
    for tid in siguen:
        if _caducada(antes.get(tid)):
            if mudos == MUDOS or parar():
                break
            x = mirar(tid)
            mudos = 0 if x else mudos + 1
            if x:
                nuevas[tid] = x
    apuntar(nuevas, siguen)


def _dia(fecha, hoy):
    n = (fecha - hoy).days
    largo = f"{DIAS[fecha.weekday()]} {fecha.day}"
    if n < 0:
        return "Ya emitidos", ""
    if n == 0:
        return "Hoy", largo
    if n == 1:
        return "Mañana", largo
    if n < 7:
        return f"Este {DIAS[fecha.weekday()]}", f"{fecha.day} de {MESES[fecha.month - 1]}"
    return f"{fecha.day} de {MESES[fecha.month - 1]}", DIAS[fecha.weekday()] + (f", {fecha.year}" if fecha.year != hoy.year else "")


def entradas(hoy=None, otras=None):
    """[(grupo, subtítulo del grupo, serie, línea, cuándo, id, imagen)] en orden. otras: {serie: datos} recién mirados, se sigan o no."""
    hoy = hoy or datetime.date.today()
    out = []
    siguen = completo._series_seguidas()
    for tid, x in {**leer(), **(otras or {})}.items():
        if tid not in siguen and tid not in (otras or {}):
            continue
        r = completo._leer(completo.CATALOG, "SELECT title, backdrop, poster FROM rb_titles WHERE id = ?", (int(tid),))
        if not r:
            continue
        titulo, fondo, poster = r[0]
        imagen = completo._img(fondo, "w300") if fondo else completo._img(poster, "w342")
        try:
            fecha = datetime.date.fromisoformat(x.get("fecha") or "")
        except ValueError:
            fecha = None
        if not fecha:
            if x.get("estado") in VIVA:
                out.append(((2, 0, titulo), "Sin fecha todavía", "", titulo,
                            f"Temporada {x['temporada']} confirmada" if x.get("temporada") else "Habrá más capítulos", "Renovada", tid, imagen))
            continue
        tem, cap = x["temporada"], x["episodio"]
        hay = completo._leer(completo.CATALOG, "SELECT 1 FROM rb_episode_links WHERE title_id = ? AND season = ? AND episode = ? LIMIT 1", (int(tid), tem, cap))
        n = (fecha - hoy).days
        if n < -10 or (hay and siguen.get(tid, [0, 0]) >= [tem, cap]):  # pasado, o ya visto
            continue
        cuando = "Ya disponible" if hay else "Aún no ha llegado" if n < 0 else "Hoy" if n == 0 else "Mañana" if n == 1 else f"En {n} días"
        nombre = "Estreno de temporada" if cap == 1 and not x.get("titulo") else x.get("titulo") or f"Episodio {cap}"
        grupo, sub = _dia(fecha, hoy)
        out.append(((0 if n < 0 else 1, fecha.toordinal(), titulo), grupo, sub, titulo, f"T{tem} E{cap} · {nombre}", cuando, tid, imagen))
    return [x[1:] for x in sorted(out, key=lambda x: x[0])]


class Calendario(ventana.Ventana):
    """Abre con lo que ya se sabe; lo que falte se mira entonces, a la vista, empezando por la serie desde la que se abre."""
    XML = "script-nebulaflix-calendario.xml"

    def preparar(self, tid=""):
        self.tid, self.nuevas, self.siguen = tid, {}, completo._series_seguidas()
        sabidas = leer()
        self.faltan = [t for t in dict.fromkeys(([tid] if tid else []) + list(self.siguen)) if _caducada(sabidas.get(t))] if completo.tmdb_enabled() else []
        self.total, self.filas, self.mudos = len(self.faltan), None, 0

    def empezar(self):
        self.pintar()

    def vuelta(self):
        if not self.faltan:
            return
        t = self.faltan.pop(0)
        x = mirar(t)
        self.mudos = 0 if x else self.mudos + 1
        if x:
            self.nuevas[t] = x
        elif self.mudos == MUDOS:
            self.faltan = []
        if not self.faltan:
            apuntar(self.nuevas, self.siguen)
        if self.abierta:
            self.pintar()

    def pintar(self):
        self.avisar()
        filas = entradas(otras=self.nuevas)
        if filas == self.filas:
            return
        antes = self.elegido(3100) if self.filas else ""
        primera, self.filas = self.filas is None, filas
        out, anterior = [], None
        for grupo, sub, titulo, linea, cuando, tid, imagen in filas:
            li = xbmcgui.ListItem(titulo, offscreen=True)
            li.setProperties({"id": tid, "linea": linea, "cuando": cuando, "imagen": imagen, "ya": "1" if cuando == "Ya disponible" else "",
                              "grupo": grupo if grupo != anterior else "", "sub": sub if grupo != anterior else ""})
            anterior = grupo
            out.append(li)
        ids = [f[5] for f in filas]
        c = self.getControl(3100)
        c.reset()
        c.addItems(out)
        if ids:
            quiere = self.tid if self.tid in ids and (primera or antes in ("", self.tid) or self.tid in self.nuevas and self.total - len(self.faltan) == 1) else antes
            c.selectItem(ids.index(quiere) if quiere in ids else 0)
            self.setFocusId(3100)

    def avisar(self):
        filas = [f[5] for f in entradas(otras=self.nuevas)]
        if self.faltan:
            aviso = f"Mirando las fechas de tus series: {self.total - len(self.faltan) + 1} de {self.total}…"
        elif self.tid and self.tid not in filas and filas:
            r = completo._leer(completo.CATALOG, "SELECT title FROM rb_titles WHERE id = ?", (int(self.tid),))
            aviso = f"«{r[0][0] if r else 'Esta serie'}» no tiene capítulos anunciados. Estos son los de las demás que sigues"
        else:
            aviso = "De las series que has empezado y las de Mi lista"
        self.setProperty("aviso", aviso)
        self.setProperty("nada", "" if filas or self.faltan else "Para ver las fechas hace falta el complemento TMDB Helper." if not completo.tmdb_enabled() else
                         "TMDB no contesta ahora mismo. Prueba en un rato." if self.total and not self.nuevas and not leer() else
                         "Ahora mismo no hay capítulos anunciados.")

    def onClick(self, control):
        if control == 3100:
            self.ver = self.elegido(3100)


def abrir(tid=""):
    return ventana.abrir(Calendario, str(tid))
