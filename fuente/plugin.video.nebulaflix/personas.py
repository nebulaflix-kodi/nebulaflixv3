# -*- coding: utf-8 -*-
"""Quién sale y quién dirige, para buscar por persona. Nebula no lo guarda: viene ya preparado con el complemento y el
servicio completa los títulos nuevos con TMDB Helper."""
import os
import shutil
import sqlite3
import time

import xbmc
import xbmcvfs

import completo

AQUI = os.path.dirname(os.path.abspath(__file__))
DE_SERIE = os.path.join(AQUI, "resources", "personas.sqlite")
RUTA = "special://profile/addon_data/plugin.video.nebulaflix/personas.sqlite"
ESQUEMA = ("CREATE TABLE IF NOT EXISTS persona (id INTEGER PRIMARY KEY, nombre TEXT, norm TEXT, titulos INTEGER);"
           "CREATE TABLE IF NOT EXISTS sale (persona INTEGER, titulo INTEGER, orden INTEGER, PRIMARY KEY (persona, titulo)) WITHOUT ROWID;"
           "CREATE TABLE IF NOT EXISTS hechos (titulo INTEGER PRIMARY KEY);"
           "CREATE TABLE IF NOT EXISTS meta (clave TEXT PRIMARY KEY, valor TEXT);")
# titulo = tmdb * 2 + (1 si es serie); orden 0 = dirige


def preparar():
    """Copia la de serie la primera vez, y otra vez si la que trae el complemento es más nueva."""
    from notas import quitar_si_esta_roto  # aquí, para que la búsqueda no tenga que cargarlo
    ruta = xbmcvfs.translatePath(RUTA)
    try:
        quitar_si_esta_roto(ruta, "sale")
        sello = str(os.path.getsize(DE_SERIE)) if os.path.exists(DE_SERIE) else ""
        if os.path.exists(ruta):
            con = sqlite3.connect(ruta, timeout=20)
            r = con.execute("SELECT valor FROM meta WHERE clave = 'sello'").fetchone()
            con.close()
            if not sello or (r and r[0] == sello):
                return
        if sello:
            shutil.copyfile(DE_SERIE, ruta + ".tmp")
        con = sqlite3.connect(ruta + ".tmp")
        con.executescript(ESQUEMA)
        con.execute("INSERT OR REPLACE INTO meta VALUES ('sello', ?)", (sello,))
        con.commit()
        con.close()
        os.replace(ruta + ".tmp", ruta)
    except (OSError, sqlite3.Error) as exc:
        xbmc.log(f"[plugin.video.nebulaflix] personas: {exc}", xbmc.LOGWARNING)


def buscar(texto, cuantas=6):
    """[(id, nombre, títulos)]: cada palabra tiene que ser el principio de una del nombre."""
    from adornos import simple
    palabras = simple(texto).split()
    if len("".join(palabras)) < 3:
        return []
    donde = " AND ".join("instr(' ' || norm, ?)" for _ in palabras)
    filas = completo._leer(RUTA, f"SELECT id, nombre, titulos, norm FROM persona WHERE {donde} ORDER BY titulos DESC LIMIT 60", [" " + p for p in palabras])
    q = " ".join(palabras)
    return [f[:3] for f in sorted(filas, key=lambda f: (f[3] != q, not f"{f[3]} ".startswith(q + " "), not f[3].startswith(q), -f[2]))[:cuantas]]


def titulos(persona):
    """[(id de Nebula, dirige)] de una persona, de lo que hay ahora en el catálogo; None si está ocupado."""
    codigos = dict(completo._leer(RUTA, "SELECT titulo, orden FROM sale WHERE persona = ?", (int(persona),)))
    out = []
    for serie in (0, 1):
        tm = {c // 2: o for c, o in codigos.items() if c % 2 == serie}
        ids = list(tm)
        for n in range(0, len(ids), 400):
            trozo = ids[n:n + 400]
            tipo = "!= 'movie'" if serie else "= 'movie'"
            filas = completo._leer(
                completo.CATALOG, f"SELECT id, tmdb_id FROM rb_titles WHERE media_type {tipo} AND links > 0 AND CAST(tmdb_id AS INTEGER) IN ({','.join('?' * len(trozo))})", trozo, .1)
            if filas is None:
                return None
            out += [(t, tm.get(int(i)) == 0) for t, i in filas]
    return out


def faltan(cuantos=30):
    """Títulos del catálogo de los que aún no se sabe quién sale, los más populares primero: [(tipo, tmdb, código)]."""
    hechos = {t for t, in completo._leer(RUTA, "SELECT titulo FROM hechos", ())}
    out = []
    for medio, tmdb in completo._leer(completo.CATALOG, "SELECT media_type, tmdb_id FROM rb_titles WHERE links > 0 AND tmdb_id > 0 ORDER BY popularity DESC", ()):
        codigo = int(tmdb) * 2 + (medio != "movie")
        if codigo not in hechos:
            out.append(("movie" if medio == "movie" else "tv", int(tmdb), codigo))
            if len(out) == cuantos:
                break
    return out


def completar(parar):
    """Desde el servicio: unos pocos títulos nuevos cada vez."""
    import helper_tmdb
    from adornos import simple
    if not completo.tmdb_enabled():
        return
    mudos, bien = [], 0
    for tipo, tmdb, codigo in faltan():
        if parar():
            return
        gente = helper_tmdb.reparto(tipo, tmdb)
        if gente is None:
            mudos.append(codigo)
            if len(mudos) == 10 and not bien:  # TMDB no está: más tarde
                return
            continue
        bien += 1
        con = sqlite3.connect(xbmcvfs.translatePath(RUTA), timeout=20)
        try:
            for nombre, orden, dirige in gente:
                r = con.execute("SELECT id FROM persona WHERE nombre = ? ORDER BY titulos DESC LIMIT 1", (nombre,)).fetchone()
                pid = r[0] if r else con.execute("INSERT INTO persona (nombre, norm, titulos) VALUES (?, ?, 0)", (nombre, simple(nombre))).lastrowid
                if con.execute("INSERT OR IGNORE INTO sale VALUES (?, ?, ?)", (pid, codigo, 0 if dirige else orden + 1)).rowcount:
                    con.execute("UPDATE persona SET titulos = titulos + 1 WHERE id = ?", (pid,))
            con.execute("INSERT OR IGNORE INTO hechos VALUES (?)", (codigo,))
            con.commit()
        finally:
            con.close()
        time.sleep(1)
    if mudos and bien:  # los demás sí: de estos TMDB no tiene nada, y no hay que volver a preguntar
        con = sqlite3.connect(xbmcvfs.translatePath(RUTA), timeout=20)
        try:
            con.executemany("INSERT OR IGNORE INTO hechos VALUES (?)", [(c,) for c in mudos])
            con.commit()
        finally:
            con.close()
