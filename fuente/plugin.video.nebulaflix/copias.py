# -*- coding: utf-8 -*-
"""Mantiene al día las copias de las filas (ver rapidas.py). Solo lo usa el servicio, y sin prisa.

- Una fila se rehace cuando cambia aquello de lo que sale: la respuesta guardada de Nebula, su catálogo
  (los estrenos) o las opciones del menú contextual (complementos instalados, proveedor de Nebula…).
- Las filas al azar se barajan de nuevo aquí, pero la tanda nueva no se estrena hasta la hora siguiente o
  hasta cerrar Kodi: así lo que se ve al entrar en una sección es siempre lo mismo que se veía en su copia.
- «NebulaFlix.Fila.<número>» avisa a la skin de que una fila que estaba vacía ya tiene algo.
"""
import functools
import os
import random
import threading
import time

from urllib.parse import urlencode

import xbmc
import xbmcgui
import xbmcvfs

import cache
import gustos
import helper_tmdb
import notas
import completo
import rapidas
from rapidas import PERSONALES, fecha as _fecha

AZAR = ("nb=shuffle", "nb=random", "nb=spotlight")
AJUSTE = "NebulaFlixFilasRapidas"  # ajuste de la skin: ya hay copias, se puede arrancar con ellas
FILA_PROP = "NebulaFlix.Fila."
DESTACADOS = 7  # títulos que van pasando en la portada de cada sección
SINOPSIS = 1500  # letras de sinopsis en la copia: se desplaza sola, así que va entera


def _linea(texto):
    return " ".join(str(texto).split())


def m3u(titulos):
    """La fila en M3U con propiedades de Kodi (#KODIPROP). Con un solo título Kodi no la trata como lista:
    se añade un hueco, que la skin no dibuja. Una fila vacía son dos huecos.
    Lleva lo que se ve; el menú contextual y el resto de datos llegan de Nebula en cuanto se entra en la sección."""
    out = ["#EXTM3U"]
    for t in titulos:
        p = t["p"]
        prop = {k: p.get(k) for k in ("nbt", "nbm", "nbq", "nb1", "nb2", "nbr", "nbw", "nby", "nbj", "nbh")}
        prop.update(nbc=t["a"].get("fila") or t["a"].get("poster"), nbf=t["a"].get("fanart"), nbp=p.get("nbp", "")[:SINOPSIS])
        if p.get("nbe"):  # tarjeta de «Seguir viendo» o número del Top 10
            prop.update({k: p.get(k) for k in ("nbe", "nbt", "nbd", "nbg", "nbl", "nba")})
        if t["d"]:
            prop["nbs"] = "1"
        if t["i"].get("playcount"):
            prop["nbv"] = "1"
        elif t["i"].get("resume"):
            prop["nbv"] = "2"
        out += [f"#KODIPROP:{k}={_linea(v)}" for k, v in prop.items() if v]
        out += ["#EXTINF:0," + _linea(t["l"]), t["u"]]
    for n in range(len(titulos), 2):
        out += ["#KODIPROP:nbx=1", "#EXTINF:0,hueco", f"{rapidas.CARPETA}hueco{n}"]
    return "\n".join(out) + "\n"


def _valor(t):
    """Cuánto merece un título salir en la portada: nota y novedad. Es un peso para el sorteo, no un orden."""
    p, i = t["p"], t["i"]
    nota = float((p.get("nbw") or p.get("nbr") or "5").replace(",", "."))
    ano = time.localtime().tm_year - int(i.get("year") or 0)
    return max(.3, nota - 5) * (2 if ano <= 1 else 1.3 if ano <= 3 else 1)


def _sortear(lista, cuantos):
    """Al azar, pero los que más valen salen más."""
    lista, out = list(lista), []
    while lista and len(out) < cuantos:
        x = random.choices(lista, [v for v, _, _ in lista])[0]
        lista.remove(x)
        out.append(x)
    return out


def _pausa(sinopsis):
    """Cuánto se queda en pantalla: con la sinopsis larga, lo que tarda en desplazarse."""
    lineas = len(sinopsis) / 58
    return "" if lineas <= 4 else "2" if lineas <= 8 else "3"


def _tmdb(tid):
    r = completo._leer(completo.CATALOG, "SELECT CASE media_type WHEN 'movie' THEN 'movie' ELSE 'tv' END, tmdb_id FROM rb_titles WHERE id = ?", (int(tid),))
    return r[0] if r else ("movie", 0)


def porque_has_visto(fuera):
    """Un título parecido a algo de lo último que has visto: (propiedades, dirección) o None."""
    import ficha
    vistos = completo._leer(completo.USUARIO, "SELECT title_id, media_type, MAX(updated_at) u FROM progress GROUP BY title_id, media_type"
                            " ORDER BY u DESC LIMIT 6", ())
    empezados = {str(v[0]) for v in completo._leer(completo.USUARIO, "SELECT DISTINCT title_id FROM progress", ())}
    random.shuffle(vistos)
    for tid, _, _ in vistos:
        d = completo.ficha_catalogo(tid)
        lista = [f for f in (ficha.parecidos(d, 14) if d else []) if str(f[0]) not in empezados and str(f[0]) not in fuera]
        random.shuffle(lista)
        for f in lista[:5]:
            x = completo.ficha_catalogo(f[0])
            if not x or not x["fondo"] or len(x["sinopsis"]) < 60:
                continue
            serie = x["serie"]
            prop = {"nbt": x["titulo"], "nbm": x["meta"], "nbq": x["calidad"], "nb1": x["atmos"], "nb2": x["idioma"], "nbr": x["nota"], "nbw": x["imdb"], "nby": x["rt"],
                    "nbf": x["fondo"], "nbc": x["poster"], "nbp": " ".join(x["sinopsis"].split())[:SINOPSIS], "nbi": x["id"],
                    "nbs": "1" if serie else "", "nbo": "SERIE" if serie else "PELÍCULA", "nbk": f"Porque has visto {d['titulo']}"}
            if completo.hay(completo.CON_TRAILER) and x["tmdb"]:
                prop["nbj"] = urlencode({"kind": "tv" if serie else "movie", "tmdb": x["tmdb"]})
            url = f"{completo.SELF}?{urlencode({'nb': 'show', 'title_id': x['id']})}" if serie else completo.url_ver(x["id"])
            return prop, url
    return None


def portada(filas, inicio=False):
    """Títulos destacados de una sección, sacados de sus propias filas: con buen fondo y sinopsis, sin lo que ya has
    visto, y con más peso para lo nuevo y lo mejor valorado. En Inicio, además, lo más visto y uno parecido a algo que
    has visto. Vale también para un menú personalizado."""
    salidos, tops, resto = set(), [], []
    for q, titulos in filas:
        for n, t in enumerate(titulos[:20]):
            p = t["p"]
            if (t["u"] in salidos or t["m"] not in ("movie", "tvshow") or not t["a"].get("fanart") or len(p.get("nbp", "")) < 60
                    or t["i"].get("playcount") or not t["u"].partition("title_id=")[2].partition("&")[0].isdigit()):
                continue
            salidos.add(t["u"])
            serie = t["m"] == "tvshow"
            prop = {k: p.get(k) for k in ("nbt", "nbm", "nbq", "nb1", "nb2", "nbr", "nbw", "nby", "nbj")}
            prop.update(nbf=t["a"]["fanart"], nbc=t["a"].get("fila") or t["a"].get("poster"), nbp=p["nbp"][:SINOPSIS],
                        nbi=t["u"].partition("title_id=")[2].partition("&")[0], nbs="1" if serie else "",
                        nbo="SERIE" if serie else "PELÍCULA")
            if p.get("nbh"):
                prop["nbk"] = "Nuevos episodios"
            if p.get("nbe") == "top" and n < 10:
                prop.update(nbk=f"N.º {n + 1} en {'series' if serie else 'películas'} hoy", nbn="1")
                tops.append((_valor(t), prop, t["u"]))
            else:
                resto.append((_valor(t), prop, t["u"]))
    elegidos = [(p, u) for _, p, u in _sortear(tops, 4)]
    if inicio and (elegidos or resto):
        try:
            otro = porque_has_visto({p["nbi"] for p, _ in elegidos})
        except Exception as exc:  # noqa: BLE001 - es un extra: sin él, la portada sale igual
            xbmc.log(f"[plugin.video.nebulaflix] porque has visto: {exc}", xbmc.LOGWARNING)
            otro = None
        if otro:
            elegidos.append(otro)
    ya = {p["nbi"] for p, _ in elegidos}
    elegidos += [(p, u) for _, p, u in _sortear([x for x in resto if x[1]["nbi"] not in ya], DESTACADOS - len(elegidos))]
    random.shuffle(elegidos)
    out = ["#EXTM3U"]
    sabidos = helper_tmdb.logos()
    for prop, url in elegidos:
        prop["nb0"] = f",{prop['nbi']},"  # para saber si está en Mi lista (gustos.EN_LISTA)
        prop["nb3"] = helper_tmdb.logo(*_tmdb(prop["nbi"]), sabidos)
        prop["nbu"] = _pausa(prop["nbp"])
        if len(prop["nbt"] or "") > 34:  # título largo: letra más pequeña
            prop["nbz"] = "1"
        out += [f"#KODIPROP:{k}={_linea(v)}" for k, v in prop.items() if v] + ["#EXTINF:0," + _linea(prop["nbt"]), url]
    return "\n".join(out) + "\n" if len(elegidos) > 1 else ""


def de_uno_en_uno(f):
    """Estos archivos los tocan el bucle del servicio y sus hilos."""
    @functools.wraps(f)
    def g(self, *a, **k):
        with self.cerrojo:
            return f(self, *a, **k)
    return g


class Copias:
    def __init__(self):
        self.cerrojo = threading.RLock()
        self.menu = []       # [(número de lista, consulta)]
        self.menu_fecha = None
        self.firma = None
        self.sin_titulos = set()  # filas para las que Nebula no tiene nada: no hay que esperarlas
        self.marcadas = {}   # número de lista -> ¿tiene títulos?

    # -- qué filas tiene la skin
    def leer_menu(self):
        """De la skin instalada: qué consulta hace cada lista. Se relee si cambia el menú."""
        xml = xbmcvfs.translatePath("special://skin/xml/")
        fecha = (_fecha(xml + "script-skinshortcuts-includes.xml"), xbmc.getInfoLabel("Skin.String(NumWidgetsItems)"))
        if fecha == self.menu_fecha:
            return
        self.menu_fecha = fecha
        self.menu = [(lista, q.replace("$VAR[VARnumItemsWidgets]", fecha[1] or "35")) for lista, q in cache.filas_skin(xml)]

    def consultas(self):
        return list(dict.fromkeys(q for _, q in self.menu))

    # -- de qué depende cada copia
    def _firma(self):
        completo.olvidar()
        cond = ["System.AddonIsEnabled(script.embuary.info)", "System.AddonIsEnabled(plugin.video.themoviedb.helper)",
                "System.AddonIsEnabled(plugin.video.youtube)"]
        cond.append(completo.CLASICO)
        cond += [f"Skin.HasSetting({a})" for a in (*completo.SPOT_HIDE.values(), *completo.SPOT_SHOW.values())]
        return "".join("1" if completo.hay(c) else "0" for c in cond) + completo.cache_provider() + str(cache._pantalla_grande()) + completo.version()

    @staticmethod
    def _origen(q):
        """Fecha de lo más nuevo de lo que sale la fila."""
        if q.startswith("nb=estrenos"):
            return max(cache.catalog_mtime(), notas.fecha())
        return max([notas.fecha()] + [_fecha(cache._file(p)) for p in cache.peticiones(q)] or [0.0])

    def _hacer(self, q, archivo):
        desde = time.time()
        try:
            contenido, titulos = completo.fila(cache.consulta(q))[:2]
        except Exception as exc:  # noqa: BLE001 - una fila que falla se queda con la copia que tenía
            xbmc.log(f"[plugin.video.nebulaflix] copia de {q}: {exc}", xbmc.LOGWARNING)
            return False
        if not titulos and not q.startswith(PERSONALES):
            self.sin_titulos.add(q)
            return False
        return rapidas.escribir(archivo, contenido, titulos, desde)

    # -- revisión
    def revisar(self, parar, solo=None, ultima=False):
        """Rehace lo que haga falta (o solo una fila). «ultima»: ya se le ha pedido todo a Nebula. Entre fila y fila pregunta si tiene que parar.
        Devuelve cuántas ha rehecho."""
        if solo:
            hecha = self._hacer(solo, rapidas.ruta(solo))
            self.escribir_m3u()
            self.escribir_portadas(solo_nuevas=True)
            return int(hecha)
        self.leer_menu()
        if not self.menu:
            return 0
        n = 0
        firma = self._firma()
        guardada = rapidas.carpeta() + "firma.txt"
        if self.firma is None:
            try:
                with open(guardada, encoding="utf-8") as fh:
                    self.firma = fh.read()
            except OSError:
                self.firma = ""
        cambia = firma != self.firma
        for q in self.consultas():
            archivo = rapidas.ruta(q)
            hecha = _fecha(archivo)
            azar = q.startswith(AZAR)
            if azar and hecha and not cambia:
                archivo += ".sig"  # la tanda siguiente
                if _fecha(archivo):
                    continue
            elif q.startswith(PERSONALES):
                if hecha and not cambia and rapidas.vigente(q, archivo):
                    continue
            elif hecha and not cambia and hecha >= self._origen(q):
                continue
            if parar():
                self.escribir_portadas(solo_nuevas=True)
                return n
            if not q.startswith(("nb=estrenos", *PERSONALES)) and not any(cache.load_stale(p) for p in cache.peticiones(q)):
                if ultima:
                    self.sin_titulos.add(q)
                continue  # aún no hay nada de Nebula guardado: ya se hará al precargarla
            if self._hacer(q, archivo) and not archivo.endswith(".sig"):
                n += 1
        self.firma = firma
        if cambia:
            try:
                with open(guardada, "w", encoding="utf-8") as fh:
                    fh.write(firma)
            except OSError:
                pass
        self.escribir_m3u()
        self.escribir_portadas(forzar=cambia)
        return n

    @staticmethod
    def _hueca(archivo):
        try:
            with open(archivo, encoding="utf-8") as fh:
                return "nbx" in fh.read(40)
        except OSError:
            return False

    @de_uno_en_uno
    def escribir_portadas(self, solo_nuevas=False, forzar=False):
        """La portada de cada sección. Como las filas al azar: la tanda nueva se estrena al cerrar Kodi o a la hora.
        solo_nuevas: solo las secciones que aún no tienen ninguna. forzar: rehace la tanda siguiente aunque sea reciente."""
        menus, nuevas = {}, False
        for lista, q in self.menu:
            if lista:
                menus.setdefault(lista[5:], []).append(q)
        for num, consultas in menus.items():
            destino = f"{rapidas.carpeta()}portada_{num}.m3u8"
            hueca = self._hueca(destino)
            if _fecha(destino) and not hueca:
                if solo_nuevas:
                    continue
                destino += ".sig"
                if not forzar and _fecha(destino) and time.time() - _fecha(destino) < 3600:
                    continue
            propias = [q for q in consultas if not q.startswith("nb=continue")][:7]
            filas = [(q, (rapidas.leer(rapidas.ruta(q)) or ("", []))[1]) for q in propias]
            texto = portada(filas, any("nb=continue" in q for q in consultas) and any("limit=10" in q for q in consultas))
            if not texto and not _fecha(destino) and not destino.endswith(".sig"):
                # sin nada que destacar: un fichero vacío, porque si falta, Kodi deja puesta la portada de la sección anterior
                texto = m3u([])
            if texto:
                try:
                    with open(rapidas.tmp(destino), "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(texto)
                    os.replace(rapidas.tmp(destino), destino)
                    nuevas = nuevas or not destino.endswith(".sig")
                except OSError:
                    rapidas.borrar(rapidas.tmp(destino))
        todas = bool(menus) and all(_fecha(f"{rapidas.carpeta()}portada_{num}.m3u8") for num in menus)
        if todas != xbmc.getCondVisibility("Skin.HasSetting(nbPortadas)"):  # así la skin lo sabe desde el primer instante
            xbmc.executebuiltin("Skin.SetBool(nbPortadas)" if todas else "Skin.Reset(nbPortadas)")
        if nuevas:  # la skin ya buscó un fichero que no estaba: que vuelva a mirar
            gustos.releer_portada()

    @de_uno_en_uno
    def escribir_m3u(self):
        """Pone los .m3u8 a la par de los .fila (misma fecha en los dos)."""
        home = xbmcgui.Window(10000)
        completas = True
        for lista, q in self.menu:
            if not lista:  # el carrusel no lleva copia .m3u8
                continue
            if q.startswith(("nb=continue", "nb=mylist")) and not home.getProperty("nbPersonal." + lista):
                home.setProperty("nbPersonal." + lista, "1")  # la skin las pide siempre a Nebula
            fila, destino = rapidas.ruta(q), rapidas.carpeta() + lista + ".m3u8"
            fecha = _fecha(fila)
            if not fecha:
                completas = completas and q in self.sin_titulos
                continue
            huella = destino + ".de"  # de qué consulta es: si se personaliza el menú, cambia
            # con margen: Windows redondea la fecha de los archivos
            if abs(_fecha(destino) - fecha) > 0.01 or self._lee(huella) != q:
                datos = rapidas.leer(fila)
                if datos is None:
                    rapidas.borrar(fila)
                    completas = False
                    continue
                titulos = datos[1]
                self.marcadas[lista] = bool(titulos)
                try:
                    with open(rapidas.tmp(destino), "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(m3u(titulos))
                    os.utime(rapidas.tmp(destino), (fecha, fecha))
                    os.replace(rapidas.tmp(destino), destino)
                    if self._lee(huella) != q:
                        with open(huella, "w", encoding="utf-8") as fh:
                            fh.write(q)
                except OSError:
                    rapidas.borrar(rapidas.tmp(destino))
                    completas = False
                    continue
            elif lista not in self.marcadas:
                self.marcadas[lista] = os.path.getsize(destino) > 300  # con solo huecos no llega
            if self.marcadas[lista] != bool(home.getProperty(FILA_PROP + lista)):
                home.setProperty(FILA_PROP + lista, "1" if self.marcadas[lista] else "")
        if completas and self.menu and not xbmc.getCondVisibility(f"Skin.HasSetting({AJUSTE})"):
            xbmc.executebuiltin(f"Skin.SetBool({AJUSTE})")

    @staticmethod
    def _lee(archivo):
        try:
            with open(archivo, encoding="utf-8") as fh:
                return fh.read()
        except OSError:
            return ""

    def refrescar_personales(self):
        """«Seguir viendo» y «Mi lista» después de ver algo o de tocar la lista, si no se han pedido ya."""
        for q in self.consultas():
            if q.startswith(PERSONALES) and not rapidas.vigente(q, rapidas.ruta(q)):
                self._hacer(q, rapidas.ruta(q))
        self.escribir_m3u()

    def preparar_serie(self, consulta, seguir, temporadas=True):
        """Deja lista una serie y sus temporadas, para que se abran al momento. Se hace al pararse sobre ella y
        al abrirla; «seguir» dice si sigue teniendo sentido."""
        consulta = consulta.lstrip("?")
        if not consulta.startswith("nb=show&title_id="):
            return
        completo.olvidar()
        completo.ENCARGAR[0] = temporadas  # solo con pararse encima no se piden datos a TMDB
        try:
            if not rapidas.vigente(consulta, rapidas.ruta(consulta)):
                completo.guardar(consulta, cache.consulta(consulta))
        finally:
            completo.ENCARGAR[0] = True
        if not temporadas:
            return
        if not completo.hay(completo.CLASICO):  # la lista de temporadas va aparte
            consulta = consulta.replace("nb=show", "nb=temporadas", 1)
            if not rapidas.vigente(consulta, rapidas.ruta(consulta)):
                if not seguir():
                    return
                completo.guardar(consulta, cache.consulta(consulta))
        datos = rapidas.leer(rapidas.ruta(consulta))
        for t in datos[1] if datos else []:
            q = t["u"].partition("?")[2]
            if q.startswith("nb=episodes") and not rapidas.vigente(q, rapidas.ruta(q)):
                if not seguir():
                    return
                completo.guardar(q, cache.consulta(q))

    @staticmethod
    def tirar_viejas():
        """Las copias de series duran un día: las que no se abren no se acumulan."""
        for nombre in os.listdir(rapidas.carpeta()):
            archivo = rapidas.carpeta() + nombre
            if nombre.startswith(("nb_show", "nb_episodes", "nb_temporadas")) and time.time() - _fecha(archivo) > rapidas.UN_DIA or (
                    nombre.endswith(".tmp") and time.time() - _fecha(archivo) > 3600):  # y lo que dejó a medias un apagón
                rapidas.borrar(archivo)

    def imagenes(self, q, desde, hasta, fondos):
        """Carátulas de esos títulos de la fila, y los fondos de los primeros."""
        datos = rapidas.leer(rapidas.ruta(q))
        out = []
        for n, t in enumerate(datos[1][:hasta] if datos else []):
            if n >= desde:
                out.append(t["a"].get("fila") or "")
                if n < fondos:
                    out.append(t["a"].get("fanart") or "")
        return [u for u in out if u.startswith(("http", "image://http"))]

    def fondos_portada(self):
        """Los fondos de las portadas, para tenerlos ya en el equipo (los de ahora y los de la próxima vez)."""
        out = []
        for nombre in sorted(os.listdir(rapidas.carpeta())):
            if nombre.startswith("portada_"):
                out += [linea[14:].strip() for linea in self._lee(rapidas.carpeta() + nombre).splitlines() if linea.startswith("#KODIPROP:nbf=")]
        return [u for u in out if u.startswith(("http", "image://http"))]

    def logotipos(self, parar):
        """Busca los logotipos de los títulos de las portadas (los de ahora y los de la próxima vez) y los pone en su sitio."""
        if not completo.tmdb_enabled():
            return
        primera = xbmc.getInfoLabel("Skin.String(nbPrimera)")
        archivos = sorted((n for n in os.listdir(rapidas.carpeta()) if n.startswith("portada_") and n.endswith((".m3u8", ".sig"))),
                          key=lambda n: (n.endswith(".sig"), n.partition(".")[0] != f"portada_{primera}", n))
        vistos, mudos = {}, 0
        for n in archivos:  # de una en una: en cuanto está una sección, se le ponen
            a = rapidas.carpeta() + n
            for tid in dict.fromkeys(x[14:].strip() for x in self._lee(a).splitlines() if x.startswith("#KODIPROP:nbi=")):
                quien = _tmdb(tid)
                if tid in vistos or not quien[1]:
                    continue
                url = helper_tmdb.logo(*quien)
                if url is None and mudos < 3:  # con tres seguidos sin contestar, TMDB no está: más tarde
                    if parar():
                        return
                    url = helper_tmdb.buscar_logo(*quien)
                    mudos = 0 if url is not None else mudos + 1
                vistos[tid] = url or ""
            self._poner_logotipos(a, vistos)

    @de_uno_en_uno
    def _poner_logotipos(self, a, vistos):
        antes = self._lee(a)
        texto = antes
        for tid, url in vistos.items():
            suya = f"#KODIPROP:nbi={tid}\n"
            if url and suya in texto and f"{suya}#KODIPROP:nb3=" not in texto and f"#KODIPROP:nb3={url}\n" not in texto:
                texto = texto.replace(suya, f"{suya}#KODIPROP:nb3={url}\n")
        if texto != antes:  # se verán al volver a entrar en la sección: no cambia lo que hay en pantalla
            fecha = _fecha(a)
            with open(rapidas.tmp(a), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(texto)
            os.utime(rapidas.tmp(a), (fecha, fecha))
            os.replace(rapidas.tmp(a), a)

    @de_uno_en_uno
    def estrenar_azar(self):
        """Las tandas al azar que se habían barajado pasan a ser las que se ven."""
        for q in self.consultas():
            if q.startswith(AZAR):
                fila = rapidas.ruta(q)
                try:
                    os.replace(fila + ".sig", fila)
                    os.utime(fila)
                except OSError:
                    pass
        for nombre in os.listdir(rapidas.carpeta()):
            if nombre.startswith("portada_") and nombre.endswith(".sig"):
                try:
                    os.replace(rapidas.carpeta() + nombre, rapidas.carpeta() + nombre[:-4])
                except OSError:
                    pass
        self.escribir_m3u()
