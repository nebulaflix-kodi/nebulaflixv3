# -*- coding: utf-8 -*-
"""Lo que se ha marcado a mano: «No me interesa» (nuestro) y qué hay en Mi lista (de Nebula, solo para pintar el ✓)."""
import json
import os
import re
import time

import xbmc
import xbmcgui
import xbmcvfs

import completo
import rapidas

ARCHIVO = "special://profile/addon_data/plugin.video.nebulaflix/ocultos.json"
EN_LISTA = "nbEnLista"           # «,12,345,»: lo mira el botón del título destacado
REHACER = "NebulaFlix.Rehacer"   # el servicio vuelve a preparar las filas
_leido = [None, {}]


def ocultos():
    """{título: nombre}"""
    ruta = xbmcvfs.translatePath(ARCHIVO)
    fecha = rapidas.fecha(ruta)
    if fecha != _leido[0]:
        try:
            with open(ruta, encoding="utf-8") as fh:
                _leido[1] = json.load(fh)
        except (OSError, ValueError):
            _leido[1] = {}
        _leido[0] = fecha
    return _leido[1]


def _guardar(datos):
    ruta = xbmcvfs.translatePath(ARCHIVO)
    with open(rapidas.tmp(ruta), "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False)
    os.replace(rapidas.tmp(ruta), ruta)
    _leido[0] = None


def _es(url, tid):
    return re.search(rf"[?&]title_id={tid}(?:&|$)", url) is not None


def releer_portada():
    """La portada que se está viendo ha cambiado: que la skin la lea otra vez."""
    home = xbmcgui.Window(10000)
    home.setProperty("nbPortadaPausa", "1")
    xbmc.sleep(250)
    home.clearProperty("nbPortadaPausa")


def _quitar_de_copias(tid):
    """Lo borra de lo que ya está preparado, para que desaparezca al momento y no solo al rehacer las filas."""
    carpeta, portada = rapidas.carpeta(), False
    for nombre in os.listdir(carpeta):
        ruta = carpeta + nombre
        if nombre.startswith(("nb_show", "nb_episodes", "nb_temporadas", "nb_continue", "nb_mylist")):
            continue
        if nombre.endswith((".fila", ".fila.sig")):
            datos = rapidas.leer(ruta)
            if datos and any(_es(t["u"], tid) for t in datos[1]):
                rapidas.escribir(ruta, datos[0], [t for t in datos[1] if not _es(t["u"], tid)], rapidas.fecha(ruta) + 1, datos[2])
        elif nombre.startswith("portada_") and nombre.endswith((".m3u8", ".m3u8.sig")):
            try:
                with open(ruta, encoding="utf-8") as fh:
                    texto = fh.read()
                bloques, bloque = [], []
                for linea in texto.splitlines()[1:]:
                    bloque.append(linea)
                    if not linea.startswith("#"):
                        bloques.append(bloque)
                        bloque = []
                quedan = [b for b in bloques if f"#KODIPROP:nbi={tid}" not in b]
                if len(quedan) != len(bloques) and len(quedan) > 1:
                    with open(rapidas.tmp(ruta), "w", encoding="utf-8", newline="\n") as fh:
                        fh.write("\n".join(["#EXTM3U"] + [x for b in quedan for x in b]) + "\n")
                    os.replace(rapidas.tmp(ruta), ruta)
                    portada = True
            except OSError:
                pass
    if portada:
        releer_portada()


def ocultar(tid):
    tid = str(int(tid))
    r = completo._leer(completo.CATALOG, "SELECT title, year FROM rb_titles WHERE id = ?", (int(tid),))
    nombre = f"{r[0][0]} ({r[0][1]})" if r and r[0][1] else r[0][0] if r else tid
    _guardar({**ocultos(), tid: nombre})
    _quitar_de_copias(tid)
    completo.todas()
    completo.bump_reload()
    xbmcgui.Window(10000).setProperty("NebulaFlix.Catalogo", str(int(time.time())))
    xbmcgui.Dialog().notification("Ya no saldrá", nombre, xbmcgui.NOTIFICATION_INFO, 4000, False)


def recuperar():
    """Lista para volver a enseñar lo que se ocultó (Ajustes → Diseño → Títulos ocultos)."""
    datos = sorted(ocultos().items(), key=lambda x: x[1].lower())
    if not datos:
        xbmcgui.Dialog().ok("Títulos ocultos", "No has ocultado ninguno. Se hace con «No me interesa», en el menú contextual de un título.")
        return
    cuales = xbmcgui.Dialog().multiselect("Marca los que quieras volver a ver", [n for _, n in datos])
    if not cuales:
        return
    fuera = {datos[i][0] for i in cuales}
    _guardar({t: n for t, n in datos if t not in fuera})
    for nombre in os.listdir(rapidas.carpeta()):  # sin borrarlas: siguen valiendo hasta que el servicio las rehaga
        if nombre.endswith(".fila") and not nombre.startswith(("nb_show", "nb_episodes", "nb_temporadas")):
            try:
                os.utime(rapidas.carpeta() + nombre, (1, 1))
            except OSError:
                pass
    xbmcgui.Window(10000).setProperty(REHACER, "1")
    xbmcgui.Dialog().notification("NebulaFlix", "Volverán a salir en unos minutos", xbmcgui.NOTIFICATION_INFO, 4000, False)


def pintar_lista():
    """Para el ✓ de «Mi lista»."""
    ids = [str(t) for t, in completo._leer(completo.USUARIO, "SELECT DISTINCT title_id FROM favorites", ())]
    xbmcgui.Window(10000).setProperty(EN_LISTA, "," + ",".join(ids) + "," if ids else "")
