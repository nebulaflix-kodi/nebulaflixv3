# -*- coding: utf-8 -*-
"""Notas de IMDb y Rotten Tomatoes, guardadas en el equipo. (La de TMDB viene en el catálogo de Nebula.)

El complemento trae ya las de todo el catálogo (resources/notas.sqlite). El servicio solo pide lo que falta y
renueva lo antiguo, de 200 en 200 títulos por consulta:
- con clave de MDBList (resources/clave.txt): IMDb y Rotten Tomatoes;
- sin clave: solo IMDb, del fichero diario que IMDb publica para uso personal.
Sin internet o sin consultas no pasa nada: se enseñan las que haya.
"""
import gzip
import json
import os
import shutil
import sqlite3
import time
import urllib.request

import xbmc
import xbmcvfs

AQUI = os.path.dirname(os.path.abspath(__file__))
DE_SERIE = os.path.join(AQUI, "resources", "notas.sqlite")
CARPETA = "special://profile/addon_data/plugin.video.nebulaflix/"
CLAVE_DE_SERIE = os.path.join(AQUI, "resources", "clave.txt")  # solo en el zip privado: las actualizaciones no la llevan
CATALOGO = "special://profile/addon_data/plugin.video.nebula/catalog.sqlite"
IMDB = "https://datasets.imdbws.com/title.ratings.tsv.gz"
DIA = 86400
LOTE, LOTES = 200, 6   # títulos por consulta y consultas por tanda
AGENTE = {"User-Agent": "NebulaFlix (Kodi)", "Content-Type": "application/json"}


def _ruta():
    return xbmcvfs.translatePath(CARPETA + "notas.sqlite")


def fecha():
    """Cuándo cambió por última vez alguna nota de las que se ven."""
    try:
        return os.stat(xbmcvfs.translatePath(CARPETA + "notas.txt")).st_mtime
    except OSError:
        return 0.0


def log(texto):
    xbmc.log(f"[plugin.video.nebulaflix] notas: {texto}", xbmc.LOGDEBUG)


def quitar_si_esta_roto(ruta, tabla):
    """Un apagón puede dejar el fichero a medias, y así no se arreglaría nunca: se quita para que se rehaga. Si solo está
    ocupado, o no se puede leer ahora, no se toca."""
    if not os.path.exists(ruta):
        return
    try:
        con = sqlite3.connect(ruta, timeout=20)
        try:
            if con.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok" and con.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (tabla,)).fetchone():
                return
        finally:
            con.close()
    except sqlite3.OperationalError:
        return
    except sqlite3.DatabaseError:
        pass
    xbmc.log(f"[plugin.video.nebulaflix] {os.path.basename(ruta)} estaba dañado: se hace otra vez", xbmc.LOGWARNING)
    for sobra in (ruta + "-journal", ruta):
        if os.path.exists(sobra):
            os.remove(sobra)


def preparar(version):
    """La primera vez copia las notas que trae el complemento; al actualizarlo, incorpora las que sean más nuevas."""
    ruta = _ruta()
    try:
        quitar_si_esta_roto(ruta, "notas")
        if os.path.exists(CLAVE_DE_SERIE):  # se queda en el equipo, fuera del complemento, para que ninguna actualización la pierda
            shutil.copyfile(CLAVE_DE_SERIE, xbmcvfs.translatePath(CARPETA + "clave.txt"))
        if not os.path.exists(DE_SERIE):  # versión pública instalada desde cero: se empieza sin notas y se van pidiendo
            con = sqlite3.connect(ruta, timeout=20)
            con.execute("CREATE TABLE IF NOT EXISTS notas (tipo TEXT, tmdb INTEGER, imdb REAL, rt INTEGER, fecha INTEGER, PRIMARY KEY (tipo, tmdb)) WITHOUT ROWID")
            con.commit()
            con.close()
            return
        if not os.path.exists(ruta):
            shutil.copyfile(DE_SERIE, ruta + ".tmp")
            con = sqlite3.connect(ruta + ".tmp")
        else:
            con = sqlite3.connect(ruta, timeout=20)
            con.execute("CREATE TABLE IF NOT EXISTS meta (clave TEXT PRIMARY KEY, valor TEXT)")
            if con.execute("SELECT 1 FROM meta WHERE clave = 'version' AND valor = ?", (version,)).fetchone():
                con.close()
                return
            con.execute("ATTACH ? AS serie", (DE_SERIE,))
            con.execute("INSERT OR REPLACE INTO main.notas SELECT s.* FROM serie.notas s LEFT JOIN main.notas n"
                        " ON n.tipo = s.tipo AND n.tmdb = s.tmdb WHERE n.fecha IS NULL OR n.fecha < s.fecha")
        con.execute("CREATE TABLE IF NOT EXISTS meta (clave TEXT PRIMARY KEY, valor TEXT)")
        con.execute("INSERT OR REPLACE INTO meta VALUES ('version', ?)", (version,))
        con.commit()
        con.close()
        if not os.path.exists(ruta):
            os.replace(ruta + ".tmp", ruta)
        avisar()
    except (OSError, sqlite3.Error) as exc:
        log(f"no se pudieron preparar: {exc}")


def avisar():
    with open(xbmcvfs.translatePath(CARPETA + "notas.txt"), "w", encoding="utf-8") as fh:
        fh.write(str(int(time.time())))


def leer(pares):
    """{(tipo, tmdb): (imdb, rt)} de una lista de títulos; tipo es movie o show."""
    out = {}
    pares = {(t, int(i)) for t, i in pares if str(i).isdigit()}
    if not pares:
        return out
    try:
        con = sqlite3.connect(f"file:{_ruta()}?mode=ro", uri=True, timeout=5)
        try:
            for tipo in ("movie", "show"):
                ids = [i for t, i in pares if t == tipo]
                for n in range(0, len(ids), 400):
                    trozo = ids[n:n + 400]
                    for i, a, b in con.execute(f"SELECT tmdb, imdb, rt FROM notas WHERE tipo = ? AND tmdb IN ({','.join('?' * len(trozo))})",
                                               (tipo, *trozo)):
                        out[(tipo, i)] = (a, b)
        finally:
            con.close()
    except sqlite3.Error:
        pass
    return out


def textos(par):
    """(«8,7», «73 %») o vacío."""
    a, b = par or (None, None)
    return f"{a:.1f}".replace(".", ",") if a else "", f"{b} %" if b is not None else ""


# -- renovación, solo desde el servicio
def _clave():
    try:
        with open(xbmcvfs.translatePath(CARPETA + "clave.txt"), encoding="utf-8-sig") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _pendientes(con, ahora, solo_nuevos=False):
    """[(tipo, tmdb, imdb)] que faltan o tocan: cada dos semanas lo reciente, cada seis meses lo demás."""
    con.execute("ATTACH ? AS c", (f"file:{xbmcvfs.translatePath(CATALOGO)}?mode=ro",))
    try:
        reciente = time.gmtime(ahora).tm_year - 1
        filas = con.execute(
            "SELECT t.tipo, t.tmdb, t.imdb, n.fecha FROM (SELECT DISTINCT CASE media_type WHEN 'movie' THEN 'movie' ELSE 'show' END tipo,"
            " CAST(tmdb_id AS INTEGER) tmdb, imdb_id imdb, CAST(year AS INTEGER) ano FROM c.rb_titles WHERE links > 0 AND tmdb_id != '') t"
            " LEFT JOIN main.notas n ON n.tipo = t.tipo AND n.tmdb = t.tmdb"
            " WHERE n.fecha IS NULL" + ("" if solo_nuevos else f" OR n.fecha < CASE WHEN t.ano >= {reciente} THEN {int(ahora - 14 * DIA)} ELSE {int(ahora - 182 * DIA)} END")
            + " ORDER BY n.fecha IS NOT NULL, t.ano DESC").fetchall()
    finally:
        con.execute("DETACH c")
    return filas


def _mdblist(clave, tipo, ids):
    """{tmdb: (imdb, rt)}, o None si no se puede preguntar más por ahora."""
    pet = urllib.request.Request(f"https://api.mdblist.com/tmdb/{tipo}?apikey={clave}", data=json.dumps({"ids": ids}).encode(), headers=AGENTE)
    try:
        with urllib.request.urlopen(pet, timeout=40) as r:
            datos = json.load(r)
    except (OSError, ValueError) as exc:
        log(f"MDBList: {getattr(exc, 'code', type(exc).__name__)}")  # sin el mensaje: lleva la dirección, y ahí va la clave
        return None
    if not isinstance(datos, list):
        return None
    out = {i: (None, None) for i in ids}
    for x in datos:
        i = (x.get("ids") or {}).get("tmdb")
        if i in out:
            v = {q.get("source"): q.get("value") for q in x.get("ratings") or []}
            out[i] = (v.get("imdb") or None, v.get("tomatoes"))
    return out


def _fichero_imdb(quiero, parar):
    """Notas de IMDb de esos títulos, leyendo su fichero diario sin guardarlo."""
    out = {}
    try:
        with urllib.request.urlopen(urllib.request.Request(IMDB, headers=AGENTE), timeout=40) as r, gzip.GzipFile(fileobj=r) as fh:
            for n, linea in enumerate(fh):
                if n % 20000 == 0:
                    if parar():
                        return None
                    xbmc.sleep(5)
                t, _, resto = linea.partition(b"\t")
                if t in quiero:
                    out[t] = float(resto.partition(b"\t")[0])
    except (OSError, ValueError, EOFError) as exc:
        log(f"IMDb: {type(exc).__name__}")
        return None
    return out


def renovar(parar):
    """Una tanda. Devuelve cuántas notas han cambiado."""
    ahora, cambios = int(time.time()), 0
    clave = _clave()
    try:
        con = sqlite3.connect(f"file:{_ruta()}", uri=True, timeout=20)
    except sqlite3.Error:
        return 0
    try:
        filas = _pendientes(con, ahora)
        if not filas:
            return 0
        antes = {(t, i): (a, b) for t, i, a, b in con.execute("SELECT tipo, tmdb, imdb, rt FROM notas")}
        nuevas = []
        if clave:
            for tipo in ("show", "movie"):
                ids = [i for t, i, _, _ in filas if t == tipo]
                for n in range(0, min(len(ids), LOTE * LOTES // 2), LOTE):
                    if parar():
                        break
                    r = _mdblist(clave, tipo, ids[n:n + LOTE])
                    if r is None:
                        break
                    nuevas += [(tipo, i, a, b, ahora) for i, (a, b) in r.items()]
                    xbmc.sleep(1000)
        else:
            quiero = {str(im).encode(): (t, i) for t, i, im, _ in filas if im}
            r = _fichero_imdb(quiero, parar)
            if r is None:
                return 0
            for t, i, im, _ in filas:  # Rotten Tomatoes se queda con lo que hubiera
                nuevas.append((t, i, r.get(str(im).encode()) or antes.get((t, i), (None, None))[0], antes.get((t, i), (None, None))[1], ahora))
        con.executemany("INSERT OR REPLACE INTO notas VALUES (?, ?, ?, ?, ?)", nuevas)
        con.commit()
        cambios = sum(1 for t, i, a, b, _ in nuevas if antes.get((t, i), (None, None)) != (a, b))
    except sqlite3.Error as exc:
        log(f"no se pudieron renovar: {exc}")
    finally:
        con.close()
    if cambios:
        avisar()
    log(f"{cambios} notas puestas al día")
    return cambios
