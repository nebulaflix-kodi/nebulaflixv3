# -*- coding: utf-8 -*-
"""Lo que TMDB Helper sabe de un título: logotipo, reparto y próximo capítulo.

Se le pide la ficha por la vía normal de Kodi y luego se lee, en solo lectura, lo que ha guardado: en la respuesta no lo
da todo. La versión 6 lo guarda en tablas (ItemDetails.db); la 5, la del repositorio de Kodi, guarda tal cual lo que contesta
TMDB (TMDb.db). Si TMDB Helper no está o cambia, simplemente no hay esos datos.
Solo lo usa el servicio (de uno en uno y cediendo el paso) o una ventana que ya está abierta.
"""
import datetime
import glob
import json
import os
import time
import zlib
from urllib.parse import unquote, urlencode

import xbmc
import xbmcaddon
import xbmcvfs

import completo
import rapidas
from adornos import simple

LOGOS = "special://profile/addon_data/plugin.video.nebulaflix/logos.json"
CARPETA = "special://profile/addon_data/plugin.video.themoviedb.helper/"
DIA = 86400


def _es_la_5():
    try:
        return int(xbmcaddon.Addon("plugin.video.themoviedb.helper").getAddonInfo("version").split(".")[0]) < 6
    except (RuntimeError, ValueError):
        return False


def leer(consulta, args=(), base="ItemDetails.db"):
    """La carpeta lleva el número de versión: vale la última que se haya usado."""
    todas = glob.glob(xbmcvfs.translatePath(CARPETA) + "*/" + base)
    return completo._leer(max(todas, key=os.path.getmtime), consulta, args) if todas else []


def _cruda(tipo, tmdb):
    """Lo que contestó TMDB, según lo guarda la versión 5."""
    clave = f"TMDb_{tipo}_{tmdb}_append"
    r = leer("SELECT data FROM simplecache WHERE id >= ? AND id < ? ORDER BY expires DESC LIMIT 1", (clave, clave + "~"), "TMDb.db")
    try:
        d = json.loads(zlib.decompress(r[0][0])) if r else {}
    except (zlib.error, ValueError, TypeError):
        d = {}
    return d if isinstance(d, dict) else {}


def directorio(propiedades=("title", "art"), **q):
    peticion = {"jsonrpc": "2.0", "id": 1, "method": "Files.GetDirectory",
                "params": {"directory": "plugin://plugin.video.themoviedb.helper/?" + urlencode(q), "media": "video", "properties": list(propiedades)}}
    try:
        return (json.loads(xbmc.executeJSONRPC(json.dumps(peticion))).get("result") or {}).get("files") or []
    except ValueError:
        return []


def pedir(tipo, tmdb):
    """Hace que TMDB Helper tenga la ficha al día y devuelve lo que contesta de ella; {} si no tiene nada (sin red contesta
    igual, pero sin imágenes). tipo: movie o tv."""
    lista = directorio(("title", "art", "cast", "director", "customproperties"), info="details", tmdb_type=tipo, tmdb_id=tmdb)
    return lista[0] if lista and lista[0].get("art") else {}


# ---------------------------------------------------------------- logotipos
def _json(ruta, valor=None):
    ruta = xbmcvfs.translatePath(ruta)
    try:
        if valor is None:
            with open(ruta, encoding="utf-8") as fh:
                return json.load(fh)
        with open(rapidas.tmp(ruta), "w", encoding="utf-8") as fh:
            json.dump(valor, fh, ensure_ascii=False)
        os.replace(rapidas.tmp(ruta), ruta)
    except (OSError, ValueError):
        pass
    return {}


def logos():
    """{«movie.603»: [dirección o "", cuándo se miró]}"""
    return _json(LOGOS)


def logo(tipo, tmdb, sabidos=None):
    """El logotipo si ya se conoce; None si aún no se ha buscado."""
    x = (logos() if sabidos is None else sabidos).get(f"{tipo}.{tmdb}")
    return x[0] if x and (x[0] or time.time() - x[1] < 60 * DIA) else None


def _de_kodi(url):
    """La dirección de verdad de una imagen que Kodi da como image://…/"""
    return unquote(url[8:].rstrip("/")) if url.startswith("image://") else url


def buscar_logo(tipo, tmdb):
    """Lo pide, lo guarda y deja la imagen en la caché de Kodi. En español (mejor, de España); en inglés o sin idioma, solo si
    aquí se titula igual que el original: si no, pondría otro nombre. None si TMDB no ha contestado: se prueba otro día."""
    import cache
    hay = pedir(tipo, tmdb)
    if not (_cruda(tipo, tmdb) if _es_la_5() else leer(f"SELECT 1 FROM {'movie' if tipo == 'movie' else 'tvshow'} WHERE id = ?", (f"{tipo}.{tmdb}",))):
        # la versión 5 guarda la respuesta una semana, y lo que saca de ella, dos: entre medias no se sabe el idioma; otro día
        return "" if hay else None
    t = completo._leer(completo.CATALOG, "SELECT title, original_title FROM rb_titles WHERE tmdb_id = ? AND (media_type = 'movie') = ?", (str(tmdb), tipo == "movie"))
    igual = bool(t) and (not t[0][1] or simple(t[0][0]) == simple(t[0][1]))
    if _es_la_5():
        filas = [(x.get("file_path"), x.get("iso_639_1"), x.get("iso_3166_1"), x.get("vote_average"))
                 for x in (_cruda(tipo, tmdb).get("images") or {}).get("logos") or []]
    else:
        filas = leer("SELECT icon, iso_language, iso_country, rating FROM art WHERE parent_id = ? AND type = 'logos'", (f"{tipo}.{tmdb}",))

    def puntos(f):
        idioma = 6 if f[1] == "es" else {"en": 3, None: 2, "": 2}.get(f[1], 0) if igual else 0
        return idioma + (2 if f[1] == "es" and f[2] == "ES" else 0), float(f[3] or 0)

    filas = [f for f in filas if f[0] and not f[0].lower().endswith(".svg") and puntos(f)[0]]
    url = ""
    if filas:
        icono = max(filas, key=puntos)[0]
        url = icono if icono.startswith("http") else completo._img(icono, "w500")
    if url:
        cache.guardar_imagen(url)
    todos = logos()
    todos[f"{tipo}.{tmdb}"] = [url, int(time.time())]
    _json(LOGOS, todos)
    return url


def videos(tipo, tmdb):
    """[(nombre, país, clase, fecha, dirección)] de los tráileres en español de una ficha que ya se ha pedido."""
    if _es_la_5():
        return [(x.get("name"), x.get("iso_3166_1"), x.get("type"), x.get("published_at"), f"plugin://plugin.video.youtube/play/?video_id={x['key']}")
                for x in (_cruda(tipo, tmdb).get("videos") or {}).get("results") or []
                if x.get("iso_639_1") == "es" and x.get("type") in ("Trailer", "Teaser") and x.get("site") == "YouTube" and x.get("key")]
    return leer("SELECT name, iso_country, content, release_date, path FROM video WHERE parent_id = ? AND iso_language = 'es'"
                " AND content IN ('Trailer', 'Teaser')", (f"{tipo}.{tmdb}",))


# ---------------------------------------------------------------- próximo capítulo
def proximo(tmdb):
    """{fecha, temporada, episodio, titulo, estado} de lo siguiente que se emite; sin «fecha» si no se sabe. None si no ha contestado."""
    hay = pedir("tv", tmdb)
    if _es_la_5():
        d = _cruda("tv", tmdb)
        if not d and hay:  # ya no guarda la respuesta entera, pero esto sí lo dice (menos el estado de la serie)
            p = hay.get("customproperties") or {}
            d = {"next_episode_to_air": {"season_number": p.get("next_aired.season") or None, "episode_number": p.get("next_aired.episode") or None,
                                         "air_date": p.get("next_aired.original"), "name": p.get("next_aired.name")}}
        if not d:
            return None
        out, e = {"estado": d.get("status") or ""}, d.get("next_episode_to_air") or {}
        if e.get("season_number") is not None and e.get("episode_number") is not None:
            out.update(temporada=int(e["season_number"]), episodio=int(e["episode_number"]), fecha=e.get("air_date") or "", titulo=e.get("name") or "")
    else:
        r = leer("SELECT status, next_episode_to_air_id FROM tvshow WHERE id = ?", (f"tv.{tmdb}",))
        if not r:
            return None
        out = {"estado": r[0][0] or ""}
        trozos = (r[0][1] or "").split(".")
        if len(trozos) == 4:
            e = leer("SELECT premiered, title FROM episode WHERE id = ?", (r[0][1],))
            out.update(temporada=int(trozos[2]), episodio=int(trozos[3]), fecha=(e[0][0] or "") if e else "", titulo=(e[0][1] or "") if e else "")
    return _siguiente(tmdb, out)


def _siguiente(tmdb, out):
    """TMDB Helper guarda la ficha dos semanas: si esa fecha ya ha pasado, lo que viene se saca de los capítulos de la temporada."""
    hoy = datetime.date.today().isoformat()
    if out.get("fecha") and out["fecha"] < hoy:
        for f in directorio(("title", "firstaired", "episode"), info="episodes", tmdb_type="tv", tmdb_id=tmdb, season=out["temporada"]):
            if (f.get("firstaired") or "")[:10] >= hoy and int(f.get("episode") or 0) > out["episodio"]:
                out.update(episodio=int(f["episode"]), fecha=f["firstaired"][:10], titulo=f.get("title") or "")
                break
    return out


# ---------------------------------------------------------------- personas
def reparto(tipo, tmdb):
    """[(nombre, orden, dirige)] de un título. None si TMDB no ha contestado."""
    hay = pedir(tipo, tmdb)
    if not hay:
        return None
    if _es_la_5():
        d = _cruda(tipo, tmdb)
        if not d:
            return ([(x["name"], x.get("order") or 0, 0) for x in (hay.get("cast") or [])[:10] if x.get("name")]
                    + [(n, 0, 1) for n in hay.get("director") or [] if n])
        gente = d.get("credits") or {}
        out = [(x["name"], x.get("order") or 0, 0) for x in (gente.get("cast") or [])[:10] if x.get("name")]
        jefes = [x.get("name") for x in gente.get("crew") or [] if x.get("job") == "Director"] + [x.get("name") for x in d.get("created_by") or []]
        return out + [(n, 0, 1) for n in dict.fromkeys(jefes) if n]
    clave = f"{tipo}.{tmdb}"
    out = [(n, o or 0, 0) for n, o in leer("SELECT p.name, c.ordering FROM castmember c JOIN person p ON p.tmdb_id = c.tmdb_id"
                                          " WHERE c.parent_id = ? ORDER BY c.ordering LIMIT 10", (clave,)) if n]
    out += [(n, 0, 1) for n, in leer("SELECT DISTINCT p.name FROM crewmember c JOIN person p ON p.tmdb_id = c.tmdb_id"
                                     " WHERE c.parent_id = ? AND c.role IN ('Director', 'Creator')", (clave,)) if n]
    return out


def foto(nombre):
    """La cara de alguien, por su nombre. None si TMDB no ha contestado (o no hay nadie que se llame así)."""
    hay = directorio(info="search", tmdb_type="person", query=nombre)
    for f in hay[:3]:
        a = f.get("art") or {}
        url = _de_kodi(a.get("thumb") or a.get("poster") or a.get("icon") or "")
        if simple(f.get("label") or f.get("title") or "") == simple(nombre) and "image.tmdb.org" in url:
            return completo._img("/" + url.rpartition("/")[2], "w235_and_h235_face")  # cuadrada, con la cara centrada
    return "" if hay else None
