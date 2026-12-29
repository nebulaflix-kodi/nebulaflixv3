# -*- coding: utf-8 -*-
"""Elegir versión, más claro: Nebula enseña un enlace por línea y muchos son el mismo archivo.

Cuando Nebula abre su lista («… · Elige versión»), el servicio la lee, la agrupa por tamaño y enseña la suya encima
(script-nebulaflix-versiones.xml) y la de Nebula ni se ve (DialogSelect.xml): calidad, español, inglés, tamaño y cuál usaste. Lo elegido se marca en la lista de
Nebula, que sigue siendo quien reproduce. Si un enlace falla y Nebula vuelve a preguntar, se prueba otro igual.
Si ya la estabas viendo, sigue con la misma versión sin preguntar. Si algo no cuadra, queda la lista de Nebula.
"""
import json
import re
import time

import xbmc
import xbmcgui
import xbmcvfs

import completo

XML = "script-nebulaflix-versiones.xml"
TITULO = "· Elige versión"
ACTIVA = "Window.IsActive(selectdialog)"
ABIERTA = "Window.IsVisible(selectdialog)"  # aunque tenga otra encima
ELEGIR = "nbElegir"  # se ha pedido elegir a propósito: no se sigue con la de la última vez
ULTIMO = "el último que usaste"
LISTA, GRUPO, CAJA = 3100, 3000, 3001
FILA, CABEN = 106, 6  # alto de cada versión y cuántas se ven sin desplazar
VER_NEBULA = "nbListaNebula"  # que se vea la lista de Nebula
ELIGIENDO = "nbEligiendo"     # ya nos ocupamos: la skin quita «Buscando versiones…»
ATRAS = (9, 10, 92)
CANALES = {8: "7.1", 7: "6.1", 6: "5.1", 2: "2.0", 1: "Mono"}
LIMPIA = re.compile(r"\[/?(?:B|I|COLOR[^\]]*)\]")


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"[plugin.video.nebulaflix] versiones: {msg}", level)


def _etiquetas(*nombres):
    raw = xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "XBMC.GetInfoLabels", "params": {"labels": list(nombres)}}))
    try:
        r = json.loads(raw).get("result") or {}
    except ValueError:
        r = {}
    return [r.get(n, "") for n in nombres]


def _lista_de_nebula():
    """(número del control, [(línea 1, línea 2)]) de la ventana de selección abierta."""
    for control in (6, 3):  # 6: con detalles
        n = _etiquetas(f"Container({control}).NumItems")[0]
        if n.isdigit() and int(n) and xbmc.getCondVisibility(f"Control.IsVisible({control})"):
            n = int(n)
            x = _etiquetas(*[f"Container({control}).ListItemAbsolute({i}).{c}" for i in range(n) for c in ("Label", "Label2")])
            return control, [(LIMPIA.sub("", x[2 * i]), LIMPIA.sub("", x[2 * i + 1])) for i in range(n)]
    return 0, []


def _tamano(texto):
    """En GB, para ordenar; 0 si no lo dice."""
    m = re.search(r"([\d.,]+)\s*(TB|GB|MB)", texto)
    return float(m.group(1).replace(",", ".")) * {"TB": 1024, "GB": 1, "MB": 1 / 1024}[m.group(2)] if m else 0.0


def _pistas(nombre, tamanos):
    """{tamaño: {idioma: cómo suena}} de los enlaces del título, del catálogo de Nebula: ahí están los canales."""
    m = re.match(r"(.*?)(?:  (\d+)x(\d+))?$", nombre)
    if m.group(2):
        filas = completo._leer(completo.CATALOG, "SELECT l.file_size, l.mediainfo FROM rb_episode_links l JOIN rb_titles t ON t.id = l.title_id"
                               " WHERE t.title = ? AND l.season = ? AND l.episode = ?", (m.group(1), int(m.group(2)), int(m.group(3))))
    else:
        filas = completo._leer(completo.CATALOG, "SELECT l.file_size, l.mediainfo FROM rb_movie_links l JOIN rb_titles t ON t.id = l.title_id"
                               " WHERE t.title = ?", (m.group(1),))
    import audio
    out = {}
    for peso, medios in filas:
        for t in tamanos:
            if peso and abs(float(peso) / 2 ** 30 - t) < .006:
                for p in audio.pistas(medios):
                    idioma = {"spa": "es", "es": "es", "esp": "es", "cas": "es", "eng": "en", "en": "en"}.get(str(p.get("lang") or "").lower())
                    if idioma:
                        canales = audio.canales_de(p)
                        atmos = "atmos" in f"{p.get('title')} {p.get('profile')} {p.get('codec')}".lower()
                        d = out.setdefault(t, {})
                        d[idioma] = max(d.get(idioma, (0, "")), (canales + atmos * .5, ("Atmos " if atmos else "") + CANALES.get(canales, "Sí")))
    return {t: {i: v[1] for i, v in d.items()} for t, d in out.items()}


def agrupar(lineas, nombre=""):
    """[{calidad, hdr, es, en, tamano, gb, cuales, ultima, nota}] de las líneas de Nebula, de más a menos calidad."""
    grupos = {}
    for n, (uno, dos) in enumerate(lineas):
        gb = _tamano(dos)
        trozos = [x.strip() for x in uno.split("·") if x.strip()]
        calidad = trozos[0] if trozos else "?"
        clave = (calidad, round(gb, 2)) if gb else (calidad, f"?{uno}{dos}")
        g = grupos.setdefault(clave, {"calidad": calidad, "gb": gb, "hdr": "", "remux": "", "idiomas": set(), "cuales": [], "ultima": False, "codec": ""})
        g["cuales"].append((-len(uno) - len(dos), n))
        for t in trozos[1:]:
            if ULTIMO in t:
                g["ultima"] = True
            elif re.fullmatch(r"(DV|HDR\w*\+?|HLG|Dolby Vision).*", t):
                g["hdr"] = "Dolby Vision" if t.startswith(("DV", "Dolby")) else t
            elif t == "REMUX":
                g["remux"] = "REMUX"
            else:
                g["idiomas"] |= {x.strip(" …") for x in t.split(",")}
    pistas = _pistas(nombre, {g["gb"] for g in grupos.values() if g["gb"]}) if nombre else {}
    orden = {"4K": 4, "2160p": 4, "1080p": 3, "720p": 2}
    out = sorted(grupos.values(), key=lambda g: (-orden.get(g["calidad"], 1), -g["gb"]))
    con_peso = [g for g in out if g["gb"]]
    for g in out:
        p = next((v for t, v in pistas.items() if abs(t - g["gb"]) < .006), {})
        sabe = bool(g["idiomas"] or p)
        g["es"] = p.get("es") or ("Sí" if any("spañol" in i or "astellano" in i for i in g["idiomas"]) else "—" if sabe else "")
        g["en"] = p.get("en") or ("Sí" if any("ngl" in i for i in g["idiomas"]) else "—" if sabe else "")
        g["tamano"] = (f"{g['gb']:.1f}".replace(".", ",") + " GB") if g["gb"] else ""
        g["cuales"] = [n for _, n in sorted(g["cuales"])]
        g["nota"] = ""
        if len(con_peso) > 1:
            if g is out[0]:
                g["nota"] = "La mejor imagen"
            elif g is min(con_peso, key=lambda x: x["gb"]):
                g["nota"] = "La más ligera"
        n = len(g["cuales"])
        g["iguales"] = f"{n} enlaces iguales" if n > 1 else ""
    return out


class Versiones(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.grupos, self.cabecera, self.elegida = [], "", None

    def onInit(self):
        nombre, _, cap = self.cabecera.partition("  ")
        self.setProperty("titulo", nombre)
        self.setProperty("cap", cap)
        out = []
        for g in self.grupos:
            li = xbmcgui.ListItem(g["calidad"], offscreen=True)
            li.setProperties({k: str(g[k] or "") for k in ("hdr", "remux", "es", "en", "tamano", "nota", "iguales")})
            li.setProperty("ultima", "1" if g["ultima"] else "")
            out.append(li)
        c = self.getControl(LISTA)
        c.reset()
        c.addItems(out)
        c.selectItem(next((n for n, g in enumerate(self.grupos) if g["ultima"]), 0))
        alto = 138 + FILA * min(CABEN, len(out)) + 24
        self.getControl(CAJA).setHeight(alto)
        self.getControl(GRUPO).setPosition(330, (1080 - alto) // 2)
        self.setProperty("lista", "1")
        self.setFocusId(LISTA)

    def onClick(self, control):
        if control == LISTA:
            self.elegida = self.getControl(LISTA).getSelectedPosition()
            self.close()

    def onAction(self, action):
        if action.getId() in ATRAS:
            self.elegida = -1
            self.close()


class Selector:
    """Lo lleva el servicio."""

    def __init__(self, mon, player):
        self.mon, self.player = mon, player
        self.lanzado = ""     # qué lanzamiento es (reanudar.lanzar): si es otro, se empieza de nuevo
        self.de = ""          # de qué título es lo que se está eligiendo
        self.grupo = None     # (calidad, tamaño) elegido
        self.probados = 0
        self.cuando = 0.0
        self.nuestra = True
        for p in (ELIGIENDO, VER_NEBULA, ELEGIR, "nbSigue"):  # si el servicio anterior se quedó a medias
            xbmcgui.Window(10000).clearProperty(p)

    def tick(self):
        if self.de and self.player.isPlaying():  # ha funcionado
            self.de, self.grupo = "", None
        if not xbmc.getCondVisibility(ACTIVA):
            return
        cabecera = LIMPIA.sub("", _etiquetas("Control.GetLabel(1)")[0])
        if TITULO not in cabecera or xbmc.getCondVisibility("Skin.HasSetting(nbClasico)"):
            return
        nombre = cabecera.partition(" " + TITULO)[0]
        lanzado = xbmcgui.Window(10000).getProperty("nbLanzando")
        repite = nombre == self.de and time.time() - self.cuando < 120 and lanzado == self.lanzado
        self.lanzado = lanzado
        casa = xbmcgui.Window(10000)
        if repite and not self.nuestra:
            casa.setProperty(VER_NEBULA, "1")
            return  # se ha dejado la de Nebula
        control, lineas = _lista_de_nebula()
        if not lineas:
            return
        casa.setProperty(ELIGIENDO, "1")
        try:
            self._elegir(nombre, control, lineas, repite)
        except Exception as exc:  # noqa: BLE001 - queda la lista de Nebula
            log(f"se queda la de Nebula: {exc}", xbmc.LOGWARNING)
            self.nuestra = False
        if not self.nuestra:
            casa.setProperty(VER_NEBULA, "1")
        casa.clearProperty(ELIGIENDO)
        self.de, self.cuando = nombre, time.time()

    def _elegir(self, nombre, control, lineas, repite):
        self.nuestra = True
        home = xbmcgui.Window(10000)
        a_proposito = home.getProperty(ELEGIR)
        grupos = agrupar(lineas, nombre)
        g = None
        if repite and self.grupo and "caché" not in nombre:  # el que se eligió ha fallado: otro igual
            g = next((x for x in grupos if (x["calidad"], round(x["gb"], 2)) == self.grupo), None)
            log("ha fallado; " + ("otro enlace igual" if g else "no quedan iguales"))
        elif not a_proposito:
            if len(grupos) == 1:
                g = grupos[0]
            elif home.getProperty("nbSigue"):  # se continúa algo empezado: con la misma versión
                g = next((x for x in grupos if x["ultima"]), None)
        home.clearProperty(ELEGIR)
        home.clearProperty("nbSigue")
        if g is None:
            g = self._preguntar(nombre, grupos)
            if g is None:  # se ha salido
                self.grupo, self.de = None, ""
                self._delante()
                if xbmc.getCondVisibility(ACTIVA):  # cerrarla con Dialog.Close vale como elegir la marcada
                    xbmc.executebuiltin("Action(Back)")
                return
        self.grupo = (g["calidad"], round(g["gb"], 2))
        # de los iguales: el último usado si está; si no, el que más datos trae
        n = next((i for i in g["cuales"] if ULTIMO in lineas[i][0]), g["cuales"][0])
        self._delante()
        xbmc.executebuiltin(f"SetFocus({control},{n},absolute)")  # sin esperar: si Kodi está abriendo un vídeo, se quedaría aquí parado
        for _ in range(12):
            if self.mon.waitForAbort(.05) or _etiquetas(f"Container({control}).CurrentItem")[0] == str(n + 1):
                break
        if xbmc.getCondVisibility(ACTIVA) and _etiquetas(f"Container({control}).CurrentItem")[0] == str(n + 1):
            xbmc.executebuiltin("Action(Select)")
            self.mon.waitForAbort(.4)
        else:
            self.nuestra = False

    def _delante(self):
        """Espera a que la lista de Nebula vuelva a ser la ventana de delante."""
        for _ in range(20):
            if xbmc.getCondVisibility(ACTIVA) and not xbmc.getCondVisibility("Window.IsVisible(" + XML + ")"):
                break
            self.mon.waitForAbort(.05)

    def _preguntar(self, nombre, grupos):
        v = Versiones(XML, xbmcvfs.translatePath("special://skin/"), "Default", "1080i")
        v.grupos, v.cabecera = grupos, nombre
        try:
            v.show()
            while v.elegida is None and not self.mon.waitForAbort(.08):
                if not xbmc.getCondVisibility(ABIERTA) or self.player.isPlaying():
                    break  # Nebula ha cerrado la suya: se pulsó antes de que saliera esta
            v.close()
            return grupos[v.elegida] if v.elegida is not None and v.elegida >= 0 else None
        finally:
            del v
