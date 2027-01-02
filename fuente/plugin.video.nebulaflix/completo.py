# -*- coding: utf-8 -*-
"""NebulaFlix · Filas

Convierte las listas de Nebula en filas limpias para la skin NebulaFlix.

    plugin://plugin.video.nebulaflix/?nb=<acción de Nebula>&<parámetros de Nebula>[&limit=N][&only=movie|tvshow|episode]
    plugin://plugin.video.nebulaflix/?nb=related&ref=<ruta del elemento de Nebula>   «Más como esta» en la ficha
    plugin://plugin.video.nebulaflix/?nb=spotlight                                    destacados de Inicio
    plugin://plugin.video.nebulaflix/?nb=facet&media=movie&field=collection&folders=1  carpetas (sagas, géneros…)

Pide la lista a Nebula a través de Kodi (JSON-RPC Files.GetDirectory), quita las entradas de menú
(«Ordenar y filtrar», «Página siguiente», «Otra tanda», avisos…) y devuelve solo títulos, con su URL original
de Nebula. No modifica Nebula ni sus datos: si Nebula se actualiza, esto sigue funcionando.

Aquí cada título es un diccionario de datos simples (u: dirección, d: es carpeta, l: nombre, a: imágenes,
i: información, p: propiedades, c: menú contextual, m: tipo); rapidas.py lo convierte en elemento de Kodi.
"""
import _thread
import json
import os
import sys
import time
from urllib.parse import parse_qsl, urlencode, urlsplit

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

import adornos
import audio
import cache
import gustos
import notas
import rapidas

_HAY = {}
_GUARDANDO = _thread.RLock()


def olvidar():
    """Para el servicio, que no se reinicia: lo que se preguntó a Kodi puede haber cambiado."""
    _HAY.clear()
    _PROV.clear()


def hay(condicion):
    """Condición de Kodi, preguntada una sola vez: cada pregunta espera al hilo que dibuja la pantalla,
    y en una fila de 35 títulos se repetían más de cien veces."""
    if condicion not in _HAY:
        _HAY[condicion] = xbmc.getCondVisibility(condicion)
    return _HAY[condicion]


NEBULA = "plugin://plugin.video.nebula/"
SELF = "plugin://plugin.video.nebulaflix/"
TITLE_ACTIONS = {"play", "show", "seasons", "episodes", "movie_links", "episode_links"}
CLASICO = "Skin.HasSetting(nbClasico)"  # ajuste de la skin: diseño anterior a la 5.0
SERIES = ("show", "episodes", "temporadas")
PREPARABLES = {"list", "facet", "random", "estrenos", "shuffle", "spotlight", "continue", "mylist"}  # filas de la portada
OWN_PARAMS = {"nb", "limit", "reload", "refresh", "do", "only", "ref", "folders", "mas", "skip", "bg"}
RELOAD_PROP = "NebulaFlix.Reload"
PROPS = ["title", "art", "plot", "year", "rating", "votes", "genre", "uniqueid", "runtime", "mpaa",
         "showtitle", "season", "episode", "playcount", "resume", "studio", "premiered", "tagline",
         "originaltitle", "country", "director", "dateadded", "streamdetails"]
MEDIATYPES = {"movie": "movie", "tvshow": "tvshow", "episode": "episode", "season": "season"}
CATALOG = "special://profile/addon_data/plugin.video.nebula/catalog.sqlite"
USUARIO = "special://profile/addon_data/plugin.video.nebula/user.sqlite"  # progreso y Mi lista
# Ajustes de la skin «Destacados de Inicio»: categorías que se pueden ocultar
SPOT_HIDE = {
    ("movie", "Película"): "HideSpotLightPelis_Pelicula", ("movie", "Dibujo"): "HideSpotLightPelis_Dibujo",
    ("movie", "Documental"): "HideSpotLightPelis_Documental", ("movie", "Anime"): "HideSpotLightPelis_Anime",
    ("tvshow", "General"): "HideSpotLightSeries_General",
    ("tvshow", "Dibujo"): "HideSpotLightSeries_Dibujo", ("tvshow", "Documental"): "HideSpotLightSeries_Documental",
    ("tvshow", "Anime"): "HideSpotLightSeries_Anime",
}
# La música va al revés: solo entra si se activa en los ajustes de la skin
SPOT_SHOW = {("movie", "Música"): "ShowSpotLightPelis_Musica"}


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"[plugin.video.nebulaflix] {msg}", level)


def nebula_url(action, params):
    query = {"action": action} if action else {}
    query.update({k: v for k, v in params.items() if k not in OWN_PARAMS})
    return NEBULA + ("?" + urlencode(query) if query else "")


def get_directory(path):
    """Lista de Nebula, desde la caché si sigue valiendo (ver cache.py)."""
    return cache.get(path)


def nebula_params(url):
    if not url.startswith(NEBULA):
        return None
    return dict(parse_qsl(urlsplit(url).query))


def categories(title_ids):
    """Categoría de Nebula (Película, Dibujo, Anime…) leyendo su catálogo en solo lectura.
    Si Nebula cambia su base de datos, simplemente no se muestra la categoría."""
    import sqlite3
    ids = sorted({int(t) for t in title_ids if str(t).isdigit()})
    if not ids:
        return {}
    path = xbmcvfs.translatePath(CATALOG)
    if not xbmcvfs.exists(path):
        return {}
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=20)
        try:
            out = {}
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                q = "SELECT id, category FROM rb_titles WHERE id IN (%s)" % ",".join("?" * len(chunk))
                out.update({str(r[0]): (r[1] or "") for r in con.execute(q, chunk)})
            return out
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001 - nunca debe romper la fila
        log(f"No se pudo leer la categoría: {exc}", xbmc.LOGDEBUG)
        return {}


CACHE_PROVIDERS = (("torbox_apikey", "TorBox"),)  # proveedores de Nebula que saben preparar caché
_PROV = []


def cache_provider():
    """Texto de la opción «Preparar caché» si Nebula (0.1.5 o posterior) tiene vinculado un proveedor que la admite; si no, ''."""
    if not _PROV:
        name = ""
        try:
            neb = xbmcaddon.Addon("plugin.video.nebula")
            ver = tuple(int(x) for x in neb.getAddonInfo("version").split(".")[:3] if x.isdigit())
            if ver >= (0, 1, 5):
                linked = [n for key, n in CACHE_PROVIDERS if (neb.getSetting(key) or "").strip()]
                name = f"Preparar caché en {linked[0]}" if len(linked) == 1 else ("Preparar caché…" if linked else "")
        except Exception:  # noqa: BLE001 - sin Nebula o sin ajuste: no hay opción
            name = ""
        _PROV.append(name)
    return _PROV[0]


def version():
    """La nuestra: con una nueva, las copias se rehacen (llevan dentro el menú contextual)."""
    return xbmcaddon.Addon("plugin.video.nebulaflix").getAddonInfo("version")


def context_menu(p, mediatype, tmdb=""):
    """Atajos a acciones de Nebula; si Nebula las cambia, solo dejan de hacer algo.
    Si están instalados, añade también Embuary Info y TMDB Helper (con el número de TMDB del título)."""
    items = []
    tid = p.get("title_id")
    if not tid:
        return items
    media = "movie" if mediatype == "movie" else "series"
    if not hay(CLASICO) and mediatype in ("movie", "tvshow", "episode"):
        items.append(("Ver ficha", f"RunPlugin({SELF}?{urlencode({'do': 'ficha', 'title_id': tid})})"))
    if p.get("action") == "play":
        q = {"do": "poner", "title_id": tid, "choose": "1"}
        if p.get("season"):
            q.update(season=p["season"], episode=p.get("episode", ""))
        items.append(("Elegir versión…", f"RunPlugin({SELF}?{urlencode(q)})"))
    prov = cache_provider()
    if prov and mediatype in ("movie", "tvshow", "episode"):
        q = {"action": "prepare_cache", "title_id": tid}
        if mediatype == "episode" and p.get("season"):
            q.update(season=p["season"], episode=p.get("episode", ""))
        items.append((prov, f"RunPlugin({NEBULA}?{urlencode(q)})"))
    if mediatype != "episode":
        items.append(("Añadir o quitar de Mi lista",
                      f"RunPlugin({SELF}?{urlencode({'do': 'fav', 'title_id': tid, 'media': media})})"))
    if mediatype in ("tvshow", "episode"):
        items.append(("Calendario", f"RunPlugin({SELF}?{urlencode({'do': 'calendario', 'title_id': tid})})"))
    if mediatype in ("movie", "tvshow"):
        items.append(("No me interesa", f"RunPlugin({SELF}?{urlencode({'do': 'ocultar', 'title_id': tid})})"))
    if mediatype in ("tvshow", "episode"):
        items.append(("Ir a la serie", f"ActivateWindow(Videos,{SELF}?{urlencode({'nb': 'show', 'title_id': tid})},return)"))
    else:
        items.append(("Más como esta", f"ActivateWindow(Videos,{SELF}?{urlencode({'nb': 'similar', 'title_id': tid, 'mas': '1'})},return)"))
    if tmdb and mediatype in ("movie", "tvshow"):
        kind = "movie" if mediatype == "movie" else "tv"
        if hay("System.AddonIsEnabled(script.embuary.info)"):
            # ficha completa: reparto con fotos, tráilers, colecciones, críticas y similares
            items.append(("Ficha completa (Embuary Info)",
                          f"RunScript(script.embuary.info,call={kind},tmdb_id={tmdb})"))
        if hay("System.AddonIsEnabled(plugin.video.themoviedb.helper) + "
                                  "System.AddonIsEnabled(plugin.video.youtube)"):
            items.append(("Ver tráiler",
                          f"RunPlugin({SELF}?{urlencode({'do': 'trailer', 'kind': kind, 'tmdb': tmdb})})"))
        if hay("System.AddonIsEnabled(plugin.video.themoviedb.helper)"):
            # menú de TMDB Helper con recomendaciones, similares, reparto, colecciones…
            items.append(("Listas relacionadas (TMDB Helper)",
                          f"RunScript(plugin.video.themoviedb.helper,related_lists,tmdb_type={kind},tmdb_id={tmdb})"))
    return items


def build_item(f):
    """Datos de un título, a partir de lo que responde Nebula (JSON-RPC)."""
    label = f.get("label") or f.get("title") or ""
    art = dict(f.get("art") or {})
    if art.get("poster"):
        art["fila"] = cache.imagen_fila(art["poster"])
    mediatype = MEDIATYPES.get(f.get("type") or "") or ("tvshow" if f.get("filetype") == "directory" else "movie")
    i, p = {"title": f.get("title") or label}, {}
    for key in ("originaltitle", "plot", "tagline", "premiered", "mpaa", "showtitle"):
        if f.get(key):
            i[key] = f[key]
    for key in ("genre", "studio", "country", "director"):
        if f.get(key):
            i[key] = list(f[key])
    for key in ("year", "runtime", "playcount"):
        if f.get(key):
            i[key] = int(f[key])
    if f.get("rating"):
        i["rating"] = (float(f["rating"]), int(f.get("votes") or 0), "tmdb", True)
    if f.get("uniqueid"):
        ids = {k: str(v) for k, v in f["uniqueid"].items() if v}
        if ids:
            i["ids"] = (ids, "tmdb" if "tmdb" in ids else next(iter(ids)))
            if ids.get("tmdb"):
                p["NebulaFlix.tmdb"] = ids["tmdb"]
    if mediatype in ("season", "episode") and f.get("season", -1) >= 0:
        i["season"] = int(f["season"])
    if mediatype == "episode" and f.get("episode", -1) >= 0:
        i["episode"] = int(f["episode"])
    res = f.get("resume") or {}
    if res.get("position") and res.get("total"):
        i["resume"] = (float(res["position"]), float(res["total"]))
        p["ResumeTime"], p["TotalTime"] = str(int(res["position"])), str(int(res["total"]))
    sd = f.get("streamdetails") or {}
    video = [(int(v.get("width") or 0), int(v.get("height") or 0), v.get("codec") or "", v.get("hdrtype") or "")
             for v in (sd.get("video") or [])[:1]]
    audio = [(int(a.get("channels") or 2), a.get("codec") or "", a.get("language") or "") for a in (sd.get("audio") or [])[:4]]
    if video:
        i["video"] = video
    if audio:
        i["audio"] = audio
    return {"u": f.get("file") or "", "d": f.get("filetype") == "directory", "l": label, "a": art, "i": i, "p": p,
            "c": [], "m": mediatype}


def collect(files, only=None, folders=False):
    """De la respuesta de Nebula, solo los títulos (y el tipo pedido), cada uno con los parámetros de su dirección.
    Con folders=True deja también las carpetas de listas (una saga, un género, una década)."""
    out = []
    for f in files:
        p = nebula_params(f.get("file") or "")
        if not p:
            continue
        if folders and p.get("action") == "list" and f.get("filetype") == "directory" and "offset" not in p:
            info = {"title": f.get("label") or ""}
            if f.get("plot"):
                info["plot"] = f["plot"]
            out.append(({"u": f"{SELF}?{urlencode({'nb': 'list', **{k: v for k, v in p.items() if k != 'action'}, 'mas': '1'})}", "d": True, "l": f.get("label") or "", "l2": f.get("label2") or "",
                         "a": dict(f.get("art") or {}), "i": info, "p": {"nbp": adornos.ETIQUETA.sub("", info.get("plot", "")).replace("\n\n", " · "), "nbro": "1"}, "c": [], "m": "set"}, p))
            continue
        if p.get("action") not in TITLE_ACTIONS:
            continue
        t = build_item(f)
        if only and t["m"] != only:
            continue
        out.append((t, p))
    return out


def spotlight():
    """Destacados de Inicio: mezcla al azar de películas y series bien valoradas de Nebula,
    sin las categorías que se hayan desactivado en los ajustes de la skin."""
    import random
    rows = collect(get_directory(nebula_url("random", {"media": "movie"})))
    rows += collect(get_directory(nebula_url("random", {"media": "series"})))
    cats = categories([p.get("title_id") for _, p in rows])
    keep = []
    for r in rows:
        cat = cats.get(str(r[1].get("title_id")), "")
        setting = SPOT_HIDE.get((r[0]["m"], cat))
        if setting and hay(f"Skin.HasSetting({setting})"):
            continue
        opt_in = SPOT_SHOW.get((r[0]["m"], cat))
        if opt_in and not hay(f"Skin.HasSetting({opt_in})"):
            continue
        keep.append(r)
    random.shuffle(keep)
    return keep[:20], cats


TMDB = "https://image.tmdb.org/t/p"


def _img(path, size):
    p = (path or "").strip()
    if not p or p.startswith(("http://", "https://")):
        return p
    return f"{TMDB}/{size}{p if p.startswith('/') else '/' + p}"


def estrenos(media, category, want, genre=None, quality=None):
    """Últimos estrenos por fecha de estreno (Nebula solo ordena por año o por fecha de llegada).
    Lee su catálogo en solo lectura y abre cada título con Nebula. Las fechas futuras no cuentan."""
    import sqlite3
    path = xbmcvfs.translatePath(CATALOG)
    if not xbmcvfs.exists(path):
        return []
    q = (f"SELECT {COLUMNAS}"
         " FROM rb_titles WHERE media_type = ? AND links > 0 AND release_date != ''"
         " AND release_date <= date('now')")
    args = [media]
    if category:
        q += " AND category = ?"
        args.append(category)
    if genre:  # igual que filtra Nebula: género exacto dentro de la lista separada por comas
        q += " AND instr(',' || replace(genres, ', ', ',') || ',', ',' || ? || ',') > 0"
        args.append(genre)
    if quality and media == "movie":
        q += " AND id IN (SELECT title_id FROM rb_movie_links WHERE lower(quality) = ?)"
        args.append(quality.lower())
    q += " ORDER BY release_date DESC, popularity DESC LIMIT ?"
    args.append(int(want))
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=20)
    try:
        found = con.execute(q, args).fetchall()
    finally:
        con.close()
    return del_catalogo(found, media)


COLUMNAS = ("id, title, original_title, year, release_date, category, genres, overview, poster, backdrop,"
            " rating, duration_sec, tmdb_id, imdb_id")
PUESTOS = {"4k": 5, "2160p": 5, "1080p": 4, "hd": 3, "720p": 3, "sd": 2, "480p": 2}


def _tecnica(ids, serie):
    """{id: «4K DV» o «12 episodios»}: lo que Nebula escribe delante de la sinopsis."""
    donde = ",".join("?" * len(ids))
    if serie:
        return {t: f"{n} episodio{'s' if n != 1 else ''}" for t, n in _leer(
            CATALOG, f"SELECT title_id, COUNT(DISTINCT season * 100000 + episode) FROM rb_episode_links WHERE title_id IN ({donde}) GROUP BY title_id", ids)}
    mejor = {}
    for tid, calidad, hdr, cruda, medios in _leer(CATALOG, f"SELECT title_id, quality, hdr, raw_quality, mediainfo FROM rb_movie_links WHERE title_id IN ({donde})", ids):
        puesto = (PUESTOS.get(str(calidad or "").lower(), 0), bool(hdr))
        if puesto[0] and puesto > mejor.get(tid, ((0,),))[0]:
            tipo = ""
            if hdr:
                try:
                    tipo = str((json.loads(medios or "{}").get("video") or {}).get("hdr") or "").strip()
                except (ValueError, AttributeError):
                    pass
                cruda = str(cruda or "").upper()
                tipo = tipo or ("DV" if "DV" in cruda or "DOLBY" in cruda else "HDR10+" if "HDR10+" in cruda else "HDR")
            mejor[tid] = (puesto, f"{str(calidad).replace('2160p', '4K')} {tipo}".strip())
    return {t: v[1] for t, v in mejor.items()}


def _progreso(ids):
    """{id: (vista, posición, total)} de las películas."""
    return {t: (w, p or 0, d or 0) for t, w, p, d in _leer(
        USUARIO, f"SELECT title_id, watched, position, total FROM progress WHERE media_type = 'movie' AND title_id IN ({','.join('?' * len(ids))})", ids)}


def del_catalogo(found, media):
    """Títulos leídos del catálogo (COLUMNAS), tal como los daría Nebula."""
    ids = [f[0] for f in found]
    tecnica, progreso = (_tecnica(ids, media != "movie"), _progreso(ids) if media == "movie" else {}) if ids else ({}, {})
    rows = []
    for (tid, title, orig, year, rel, cat, genres, plot, poster, backdrop, rating, dur, tmdb, imdb) in found:
        series = media != "movie"
        p = {"action": "show" if series else "play", "title_id": str(tid)}
        art, props = {}, {}
        if poster:
            art.update(poster=_img(poster, "w500"), thumb=_img(poster, "w500"), icon=_img(poster, "w500"),
                       fila=cache.imagen_fila(_img(poster, "w500")))
        if backdrop:
            art.update(fanart=_img(backdrop, "w1280"), landscape=_img(backdrop, "w780"))
        info = {"title": title}
        for key, v in (("originaltitle", orig), ("premiered", rel), ("plot", plot)):
            if v:
                info[key] = v
        if year:
            info["year"] = int(year)
        if tecnica.get(tid):
            info["plot"] = f"[COLOR FFB79CFF][B]{tecnica[tid]}[/B][/COLOR]\n\n{plot or ''}"
        vista, pos, largo = progreso.get(tid, (0, 0, 0))
        if vista:
            info["playcount"] = 1
        elif pos > 0 and (largo or dur):
            info["resume"] = (float(pos), float(largo or dur))
            props["ResumeTime"], props["TotalTime"] = str(int(pos)), str(int(largo or dur))
        if rating:
            info["rating"] = (float(rating),)
        if dur:
            info["runtime"] = int(dur)
        if genres:
            info["genre"] = [g.strip() for g in genres.split(",") if g.strip()]
        ids = {k: str(v) for k, v in (("tmdb", tmdb), ("imdb", imdb)) if v}
        if ids:  # lo usan TMDB Helper, Embuary Info y la ficha de Kodi
            info["ids"] = (ids, "tmdb" if "tmdb" in ids else "imdb")
            if tmdb:
                props["NebulaFlix.tmdb"] = str(tmdb)
        rows.append(({"u": f"{NEBULA}?{urlencode(p)}", "d": series, "l": title, "a": art, "i": info, "p": props, "c": [],
                      "m": "tvshow" if series else "movie"}, p))
    return rows


def _tmdb_of(title_id):
    import sqlite3
    path = xbmcvfs.translatePath(CATALOG)
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=20)
        try:
            r = con.execute("SELECT tmdb_id FROM rb_titles WHERE id = ?", (int(title_id),)).fetchone()
        finally:
            con.close()
        return str(r[0]) if r and r[0] else ""
    except Exception:  # noqa: BLE001
        return ""


def tmdb_enabled():
    return hay("System.AddonIsEnabled(plugin.video.themoviedb.helper)")


def tmdb_episodes(tmdb, season):
    """Fecha, título, sinopsis e imagen de cada capítulo, de TMDB a través de TMDB Helper (si está).
    Solo lo que ya está guardado: si falta, se encarga al servicio y la lista se completa sola al llegar
    (TMDB Helper tarda bastante la primera vez y no hay que hacer esperar a la lista)."""
    if not tmdb or not tmdb_enabled():
        return {}
    files = cache.load(cache.tmdb_path(tmdb, season))
    if files is None:
        PENDIENTE.append(season)
        if ENCARGAR[0]:
            cache.request_tmdb(tmdb, [season], refresh=CURRENT[0])
        return {}
    out = {}
    for f in files:
        ep = f.get("episode")
        if isinstance(ep, int) and ep >= 0:
            out[ep] = f
    return out


ENCARGAR = [True]
PENDIENTE = []  # temporadas de las que aún no han llegado los datos de TMDB
CURRENT = [""]  # dirección de la lista que se está montando (para recargarla cuando llegue TMDB)


def _fecha(iso):
    try:
        y, m, d = iso[:10].split("-")
        return f"{d}/{m}/{y}"
    except ValueError:
        return ""


def series_rows(nb, params):
    """Temporadas y capítulos de Nebula, con los datos de cada capítulo de TMDB.
    Reproducir, elegir enlace y marcar como visto siguen siendo de Nebula."""
    tid = params.get("title_id", "")
    if nb == "show":
        url = nebula_url("show", {"title_id": tid})
    else:
        url = nebula_url("episodes", {"title_id": tid, "season": params.get("season", "")})
    rows = collect(cache.fetch(url) or [])
    tmdb = _tmdb_of(tid)
    if nb == "show" and tmdb and tmdb_enabled():  # al abrir la serie, se piden ya todas sus temporadas
        seasons = [p.get("season") for _, p in rows if p.get("action") == "episodes" and p.get("season")]
        missing = [s for s in seasons if cache.load(cache.tmdb_path(tmdb, s)) is None]
        if missing and ENCARGAR[0]:
            cache.request_tmdb(tmdb, missing)
    seasons_info = {}
    toca = capitulo_que_toca(tid) if tid else None
    for t, p in rows:
        i = t["i"]
        if p.get("action") == "episodes":  # temporada: se abre también a través de NebulaFlix
            sn = p.get("season", "")
            t["u"] = f"{SELF}?{urlencode({'nb': 'episodes', 'title_id': tid, 'season': sn})}"
            t["p"]["nbn"] = str(sn)
            t["p"]["nbd"] = " · ".join(d for d in adornos.partes(i.get("plot", ""))[0][:2]).replace(" · 1 vistos", " · 1 visto")
            if toca and str(toca[0]) == str(sn):  # la temporada por la que vas
                t["p"]["nbd"] = quedan_capitulos(tid, toca[0], toca[1])[0] or t["p"]["nbd"]
            q = {"action": "watched", "title_id": tid, "media": "series", "season": sn}
            t["c"] = [("Marcar temporada como vista", f"RunPlugin({NEBULA}?{urlencode(dict(q, value=1))})"),
                      ("Marcar temporada como no vista", f"RunPlugin({NEBULA}?{urlencode(dict(q, value=0))})")]
        elif t["m"] == "episode" and p.get("season") and p.get("episode") and p.get("action") == "play":
            sn, en = int(p["season"]), int(p["episode"])
            if sn not in seasons_info:
                seasons_info[sn] = tmdb_episodes(tmdb, sn)
            info = seasons_info[sn].get(en)
            if info:
                name = info.get("title") or ""
                if name:
                    i["title"] = name
                    t["l"] = f"{sn}x{en:02d}  {name}"
                aired = info.get("firstaired") or info.get("premiered") or ""
                if aired:
                    i["firstaired"] = i["premiered"] = aired[:10]
                    t["p"]["NebulaFlix.FechaEp"] = _fecha(aired)
                if info.get("plot"):
                    # Primero el castellano: si TMDB no tiene la sinopsis del capítulo en castellano (TMDB Helper
                    # da entonces la inglesa), se queda el resumen de la serie que da Nebula.
                    tecnica, _, resumen = i.get("plot", "").partition("\n\n")  # calidad e idioma de Nebula
                    if cache.es_castellano(info["plot"]) or not resumen.strip():
                        i["plot"] = (tecnica + "\n\n" + info["plot"]).strip()
                if info.get("runtime") and not i.get("runtime"):
                    i["runtime"] = int(info["runtime"])
                thumb = (info.get("art") or {}).get("thumb")
                if thumb:
                    t["a"]["thumb"] = thumb
            watched = bool(i.get("playcount"))
            q = {"action": "watched", "title_id": tid, "media": "series", "season": sn, "episode": en}
            t["c"] = [("Marcar como no visto" if watched else "Marcar como visto",
                       f"RunPlugin({NEBULA}?{urlencode(dict(q, value=0 if watched else 1))})"),
                      ("Marcar hasta aquí como visto",
                       f"RunPlugin({NEBULA}?{urlencode({'action': 'watched_until', 'title_id': tid, 'season': sn, 'episode': en})})")]
    return rows


ACTUALIZANDO = "Nebula está actualizando su catálogo. Los títulos saldrán solos en cuanto termine."


def _leer(base, consulta, args, espera=20):
    """Una consulta a los datos de Nebula, en solo lectura. Mientras Nebula escribe en su catálogo no se puede leer: se espera hasta
    20 segundos o, si se dice cuánto, se devuelve None para que quien pregunta lo diga y lo vuelva a intentar."""
    import sqlite3
    try:
        con = sqlite3.connect(f"file:{xbmcvfs.translatePath(base)}?mode=ro", uri=True, timeout=espera)
        try:
            return con.execute(consulta, args).fetchall()
        finally:
            con.close()
    except (sqlite3.Error, ValueError) as exc:
        log(f"No se pudo leer {base.rsplit('/', 1)[-1]}: {exc}", xbmc.LOGDEBUG)
        return None if espera < 20 and "locked" in str(exc) else []


def capitulo_que_toca(tid):
    """(temporada, capítulo, segundo, duración) por donde va una serie, o None si no se ha empezado."""
    tid = int(tid)  # sus columnas no tienen tipo: con texto no encuentra nada
    ult = _leer(USUARIO, "SELECT season, episode, position, total, watched FROM progress WHERE title_id = ? AND media_type = 'series'"
                " AND season IS NOT NULL ORDER BY updated_at DESC LIMIT 1", (tid,))
    if not ult:
        return None
    tem, cap, pos, total, visto = ult[0]
    if not visto or (pos or 0) >= 60:  # o se está volviendo a ver
        return tem, cap, pos or 0, total or 0
    sig = _leer(CATALOG, "SELECT season, episode FROM rb_episode_links WHERE title_id = ? AND (season > ? OR (season = ? AND episode > ?))"
                " AND (season > 0 OR ? = 0) ORDER BY season, episode LIMIT 1", (tid, tem, tem, cap, tem))
    return (*sig[0], 0, 0) if sig else (tem, cap, 0, 0)


SEGUIDAS = "special://profile/addon_data/plugin.video.nebulaflix/series.json"


def _series_seguidas():
    """{serie: último capítulo por el que vas}: las empezadas y las de Mi lista."""
    out = {str(t): [0, 0] for t, in _leer(USUARIO, "SELECT title_id FROM favorites WHERE media_type = 'series'", ())}
    for tid, tem, cap in _leer(USUARIO, "SELECT title_id, season, episode FROM progress WHERE media_type = 'series'"
                               " AND season IS NOT NULL ORDER BY season, episode", ()):
        out[str(tid)] = [tem, cap]
    return out


def _apuntadas():
    try:
        with open(xbmcvfs.translatePath(SEGUIDAS), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def apuntar_series():
    """La llama el servicio al cambiar el catálogo o lo que sigues. Apunta hasta qué capítulo llega cada serie; si más
    tarde hay alguno posterior, es una novedad. (La fecha de alta de Nebula no sirve: es la de cuando importó la serie.)
    Devuelve si hay novedades que no había."""
    antes, ahora, cambia = _apuntadas(), {}, False
    for tid in _series_seguidas():
        r = _leer(CATALOG, "SELECT season, episode FROM rb_episode_links WHERE title_id = ? AND season > 0"
                  " ORDER BY season DESC, episode DESC LIMIT 1", (int(tid),))
        if not r:
            if tid in antes:  # Nebula puede estar rehaciendo el catálogo
                ahora[tid] = antes[tid]
            continue
        ultimo, x = list(r[0]), antes.get(tid)
        if x and ultimo > x["hasta"]:
            ahora[tid] = {"hasta": ultimo, "desde": x["hasta"], "cuando": int(time.time())}
            cambia = True
        else:
            ahora[tid] = x or {"hasta": ultimo}
    if ahora != antes:
        ruta = xbmcvfs.translatePath(SEGUIDAS)
        with open(rapidas.tmp(ruta), "w", encoding="utf-8") as fh:
            json.dump(ahora, fh)
        os.replace(rapidas.tmp(ruta), ruta)
    return cambia


POCOS = 5  # a partir de cuántos capítulos que falten se avisa


def quedan_capitulos(tid, temporada, capitulo):
    """Cuántos faltan de la temporada, contando este: (corto, largo), o ("", "") si quedan más de cinco.
    Que sea el último de verdad solo se dice si TMDB lo confirma: a una temporada en emisión aún le faltan capítulos en Nebula."""
    try:
        tid, temporada, capitulo = int(tid), int(temporada), int(capitulo)
    except (TypeError, ValueError):
        return "", ""
    if temporada < 1:
        return "", ""
    hay_caps = {e for e, in _leer(CATALOG, "SELECT DISTINCT episode FROM rb_episode_links WHERE title_id = ? AND season = ? AND episode >= ?",
                                  (tid, temporada, capitulo))}
    vistos = {e for e, in _leer(USUARIO, "SELECT episode FROM progress WHERE title_id = ? AND media_type = 'series' AND season = ?"
                                " AND watched = 1", (tid, temporada))}
    n = len((hay_caps - vistos) | {capitulo})
    if n > POCOS:
        return "", ""
    todos = [f.get("episode") for f in cache.load(cache.tmdb_path(_tmdb_of(tid), temporada)) or []]
    todos = [e for e in todos if isinstance(e, int)]
    ultimo = max(hay_caps | {capitulo})
    entera = bool(todos) and max(todos) <= ultimo
    if not entera and _leer(CATALOG, "SELECT 1 FROM rb_episode_links WHERE title_id = ? AND season > ? LIMIT 1", (tid, temporada)):
        entera = not todos  # si ya hay otra temporada, esta terminó
    if n == 1:
        return ("Último capítulo", "Último capítulo de la temporada") if entera else ("Último disponible", "Último capítulo disponible")
    if todos and not entera:
        return f"Quedan {n} disponibles", f"Quedan {n} capítulos disponibles"
    return f"Quedan {n} capítulos", f"Quedan {n} capítulos"


def novedades():
    """Series con capítulos nuevos que aún no has visto (durante tres semanas)."""
    datos = {t: x for t, x in _apuntadas().items() if x.get("cuando", 0) > time.time() - 21 * 86400}
    if not datos:
        return set()
    vas = _series_seguidas()
    return {t for t, x in datos.items() if t in vas and vas[t] <= x["desde"]}


def primer_capitulo(tid):
    r = _leer(CATALOG, "SELECT season, episode FROM rb_episode_links WHERE title_id = ? ORDER BY season = 0, season, episode LIMIT 1", (int(tid),))
    return (*r[0], 0, 0) if r else None


def temporada_que_toca(params):
    """La temporada con la que se abre una serie: la del capítulo que toca ver; si no se ha empezado, la primera."""
    toca = capitulo_que_toca(params.get("title_id")) or primer_capitulo(params.get("title_id"))
    if toca:
        return str(toca[0])
    filas = [p for _, p in series_rows("show", params) if p.get("action") == "episodes" and p.get("season")]
    return next((p["season"] for p in filas if p["season"] != "0"), filas[0]["season"] if filas else "1")


def imagen_capitulo(t, p):
    """Fotograma del capítulo si TMDB ya lo ha dado; si no, el fondo de la serie."""
    if t["m"] != "episode":
        return ""
    files = cache.load(cache.tmdb_path(_tmdb_of(p.get("title_id")), p.get("season"))) if tmdb_enabled() else None
    ep = t["i"].get("episode")
    return next(((f.get("art") or {}).get("thumb") or "" for f in files or [] if f.get("episode") == ep), "")


def adornar_capitulo(t):
    i, p = t["i"], t["p"]
    datos, sinopsis = adornos.partes(i.get("plot", ""))
    p["nbt"] = i.get("title") or t["l"]
    p["nbn"] = str(i.get("episode", ""))
    p["nbl"] = t["a"].get("thumb") or t["a"].get("landscape") or ""
    linea = [x for x in (adornos.duracion(i.get("runtime")), p.get("NebulaFlix.FechaEp"), adornos.calidad(datos)) if x]
    linea += [d for d in datos if d != adornos.calidad(datos) and not d[:1].isdigit()][:1]
    p["nbm"] = " · ".join(linea)
    p["nbp"] = " ".join(sinopsis.split())
    if i.get("playcount"):
        p["nbv"] = "1"
    elif i.get("resume"):
        pos, total = i["resume"]
        p["nbg"] = str(max(2, min(98, round(100 * pos / total))))
        p["nbd"] = adornos.quedan(pos, total)


def pantalla_serie(params, titulos):
    """Lo que la pantalla de series enseña fuera de la lista, y en qué capítulo se pone el foco."""
    caps = [t for t in titulos if t["m"] == "episode"]
    if not caps:
        return None
    import helper_tmdb
    tid = params.get("title_id", "")
    row = ficha_catalogo(tid)
    for t in caps:  # sin datos de TMDB, Nebula repite en cada capítulo la sinopsis de la serie: ahí sobra
        if t["p"].get("nbp", "") == " ".join(row.get("sinopsis", "").split()):
            t["p"]["nbp"] = ""
    foco = next((n for n, t in enumerate(caps) if t["i"].get("resume")), None)
    if foco is None:  # el primero que falta después del último visto
        vistos = [n for n, t in enumerate(caps) if t["i"].get("playcount")]
        foco = (vistos[-1] + 1) if vistos and vistos[-1] + 1 < len(caps) else 0
    return {"foco": foco, "nbSerie.id": tid, "nbSerie.temporada": str(caps[0]["i"].get("season", "")),
            "nbSerie.titulo": row.get("titulo") or caps[0]["i"].get("showtitle", ""), "nbSerie.meta": row.get("meta", ""),
            "nbSerie.nota": row.get("nota", ""), "nbSerie.imdb": row.get("imdb", ""), "nbSerie.rt": row.get("rt", ""), "nbSerie.sinopsis": row.get("sinopsis", ""),
            "nbSerie.logo": helper_tmdb.logo("tv", row.get("tmdb")) or "",
            "nbSerie.fondo": row.get("fondo") or caps[0]["a"].get("fanart", "")}


def ficha_catalogo(tid):
    """Datos de un título, leídos del catálogo de Nebula (en solo lectura)."""
    import sqlite3
    try:
        con = sqlite3.connect(f"file:{xbmcvfs.translatePath(CATALOG)}?mode=ro", uri=True, timeout=20)
        try:
            r = con.execute("SELECT media_type, title, year, genres, overview, poster, backdrop, rating, duration_sec, seasons,"
                            " tmdb_id, original_title, category, release_date FROM rb_titles WHERE id = ?", (int(tid),)).fetchone()
            if not r:
                return {}
            tabla = "rb_movie_links" if r[0] == "movie" else "rb_episode_links"
            enlaces = con.execute(f"SELECT DISTINCT quality, hdr, audio FROM {tabla} WHERE title_id = ?", (int(tid),)).fetchall()
            caps = con.execute("SELECT COUNT(DISTINCT season), COUNT(DISTINCT season || 'x' || episode) FROM rb_episode_links"
                               " WHERE title_id = ? AND season > 0", (int(tid),)).fetchone() if r[0] != "movie" else (0, 0)
        finally:
            con.close()
    except (sqlite3.Error, ValueError) as exc:
        log(f"No se pudo leer la ficha: {exc}", xbmc.LOGDEBUG)
        return {}
    serie = r[0] != "movie"
    linea = [adornos.estreno(r[13], r[2])] if r[2] else []
    if serie:
        linea += [f"{caps[0]} temporada{'s' if caps[0] != 1 else ''}", f"{caps[1]} capítulos"] if caps[0] else []
    elif r[8]:
        linea.append(adornos.duracion(r[8]))
    if r[3]:
        linea.append(adornos.generos(r[3].split(","), 2))
    calidades = {str(q or "").lower() for q, _, _ in enlaces}
    mejor = "4K" if calidades & {"4k", "2160p"} else "1080p" if "1080p" in calidades else "HD" if calidades else ""
    quien = ("show" if serie else "movie", r[10])
    puntos = notas.textos(notas.leer([quien]).get((quien[0], int(r[10])))) if str(r[10] or "").isdigit() else ("", "")
    hdr = " ".join(str(h or "").upper() for _, h, _ in enlaces)
    suena = audio.de([tid], serie).get(str(tid), ("", ""))
    return {"atmos": suena[0], "idioma": suena[1], "id": str(tid), "serie": serie, "titulo": r[1] or "", "ano": str(r[2] or ""), "generos": r[3] or "", "sinopsis": r[4] or "", "segundos": r[8] or 0,
            "poster": _img(r[5], "w500"), "fondo": _img(r[6], "w1280"), "nota": f"{r[7]:.1f}".replace(".", ",") if r[7] and r[7] >= 1 else "",
            "meta": " · ".join(linea), "imdb": puntos[0], "rt": puntos[1], "tmdb": str(r[10] or ""), "original": r[11] or "", "categoria": r[12] or "",
            "calidad": mejor, "hdr": "DOLBY VISION" if "DV" in hdr or "DOLBY" in hdr else "HDR" if "HDR" in hdr else ""}


def sin_aviso():
    """Antes de un tráiler: si el último vídeo de Nebula no llegó a empezar, su aviso sigue puesto y le apuntaría a él lo visto."""
    xbmcgui.Window(10000).clearProperty("nebula.pending")


def todas():
    """El catálogo ha cambiado: al volver al Inicio, todas las filas se piden una vez, en cadena (ver pal2neb_rapida.py)."""
    xbmcgui.Window(10000).setProperty("nbTodas", "1")


def ver(tid):
    """«Reproducir»: la película o, en una serie, el capítulo que toca (el primero si no se ha empezado)."""
    es_serie = _leer(CATALOG, "SELECT media_type != 'movie' FROM rb_titles WHERE id = ?", (int(tid),))
    toca = (capitulo_que_toca(tid) or primer_capitulo(tid)) if es_serie and es_serie[0][0] else None
    import reanudar
    reanudar.lanzar(tid, toca[:2] if toca else None)


def poner(params):
    """Un título o un capítulo concreto, tal como sale en una fila."""
    import reanudar
    toca = (int(params["season"]), int(params["episode"])) if params.get("season") and params.get("episode") else None
    reanudar.lanzar(params["title_id"], toca, **({"choose": 1} if params.get("choose") else {}))


def url_ver(tid, toca=None, **mas):
    q = {"action": "play", "title_id": tid}
    if toca:
        q.update(season=toca[0], episode=toca[1])
    return f"{NEBULA}?{urlencode({**q, **mas})}"


def shuffled(params, want):
    """Sorpréndeme por categoría: títulos al azar entre las primeras páginas de una lista de Nebula
    (Nebula solo da azar sin filtros). Se piden páginas hasta tener cuatro veces lo que se va a mostrar."""
    import random
    query = {k: v for k, v in params.items() if k not in OWN_PARAMS}
    pool, offset = [], 0
    for _ in range(4):
        page = collect(get_directory(nebula_url("list", dict(query, offset=str(offset)) if offset else query)))
        if not page:
            break
        pool += page
        offset += len(page)
        if len(pool) >= want * 4:
            break
    random.shuffle(pool)
    return pool[:want]


def more_url(nb, params, shown):
    """Adónde lleva «Más…»: a lo que viene después de lo que ya se ve en la fila (o a otra tanda, si es al azar)."""
    if nb == "list":  # Nebula pagina sus listas: se abre a partir del siguiente título
        q = {k: v for k, v in params.items() if k not in ("limit", "reload", "refresh", "mas", "skip")}
        q.update(offset=str(shown), mas="1")
        return f"{SELF}?{urlencode(q)}"
    if nb in ("estrenos", "continue", "mylist"):  # estas no las pagina Nebula: lo hace NebulaFlix
        q = {k: v for k, v in params.items() if k not in ("limit", "reload", "refresh", "mas", "skip")}
        q.update(skip=str(shown), mas="1", limit="300" if nb == "estrenos" else "0")
        return f"{SELF}?{urlencode(q)}"
    if nb == "shuffle":  # al azar: otra tanda nueva
        q = {k: v for k, v in params.items() if k not in ("limit", "reload", "refresh", "mas", "skip")}
        q.update(mas="1", limit="60")
        return f"{SELF}?{urlencode(q)}"
    if nb == "random":
        q = {k: v for k, v in params.items() if k not in ("limit", "reload", "refresh", "mas", "skip")}
        return f"{SELF}?{urlencode({**q, 'mas': '1'})}"
    if nb == "facet":
        return f"{SELF}?{urlencode({'nb': nb, **{k: params[k] for k in ('media', 'field') if params.get(k)}, 'folders': '1', 'mas': '1'})}"
    return None


def more_item(nb, params, limit, shown):
    """Último elemento de cada fila, salvo en los Top 10, el carrusel y la propia lista completa."""
    if nb in ("spotlight", "related") or params.get("mas") or (limit and limit <= 10):
        return None
    url = more_url(nb, params, shown)
    if not url:
        return None
    media = "special://home/addons/plugin.video.nebulaflix/resources/media/"
    art, fondo = media + "mas.png", media + "mas_fondo.jpg"
    return {"u": url, "d": True, "l": "Más…", "m": "", "c": [], "p": {"NebulaFlix.Mas": "true"},
            "a": {"poster": art, "fila": art, "thumb": art, "icon": art, "fanart": fondo, "landscape": fondo},
            "i": {"title": "Más…", "plot": "Ver más títulos de esta fila." if nb != "shuffle" else "Ver otra tanda al azar."}}


def bump_reload():
    xbmcgui.Window(10000).setProperty(RELOAD_PROP, str(int(time.time())))


CON_TRAILER = "System.AddonIsEnabled(plugin.video.themoviedb.helper) + System.AddonIsEnabled(plugin.video.youtube)"


def _trailer_en_castellano(kind, tmdb):
    """El tráiler en español, primero el de España, de lo que TMDB Helper acaba de guardar (en solo lectura). TMDB Helper da
    el último en español sin mirar de qué país es, así que a menudo sale el latino. "" si no hay ninguno en español."""
    import helper_tmdb
    mejor = (0, "", "")
    for nombre, pais, tipo, fecha, ruta in helper_tmdb.videos(kind, tmdb):
        nombre = (nombre or "").lower()
        latino = pais not in ("ES", None, "") or "latino" in nombre or "latam" in nombre
        espana = "castellano" in nombre or (pais == "ES" and not latino)
        puntos = (6 if espana else 2 if latino else 4) + (tipo == "Trailer")
        mejor = max(mejor, (puntos, fecha or "", ruta or ""))
    return mejor[2]


def trailer_url(kind, tmdb):
    """Tráiler de YouTube del título: el de España, otro en español o, si no hay, el que dé TMDB Helper."""
    path = ("plugin://plugin.video.themoviedb.helper/?" +
            urlencode({"info": "details", "tmdb_type": kind, "tmdb_id": tmdb}))
    try:
        req = {"jsonrpc": "2.0", "id": 1, "method": "Files.GetDirectory",
               "params": {"directory": path, "media": "video", "properties": ["trailer", "title"]}}
        files = (json.loads(xbmc.executeJSONRPC(json.dumps(req))).get("result") or {}).get("files") or []
        otro = next((f.get("trailer") for f in files if f.get("trailer")), "")
        return _trailer_en_castellano(kind, tmdb) or otro
    except Exception as exc:  # noqa: BLE001
        log(f"No se pudo pedir el tráiler a TMDB Helper: {exc}", xbmc.LOGWARNING)
        return ""


def play_trailer(params):
    xbmc.executebuiltin("ActivateWindow(busydialognocancel)")
    try:
        trailer = trailer_url(params.get("kind", "movie"), params.get("tmdb", ""))
    finally:
        xbmc.executebuiltin("Dialog.Close(busydialognocancel)")
    if trailer:
        sin_aviso()
        xbmc.executebuiltin(f"PlayMedia({trailer})")
    else:
        xbmcgui.Dialog().notification("NebulaFlix", "Este título no tiene tráiler en TMDB",
                                      xbmcgui.NOTIFICATION_INFO, 4000)


def toggle_fav(params):
    """Pasa el cambio a Nebula y luego refresca las filas de Mi lista."""
    q = {"action": "fav", "title_id": params.get("title_id", ""), "media": params.get("media", "movie")}
    xbmc.executebuiltin(f"RunPlugin({NEBULA}?{urlencode(q)})", True)
    xbmc.sleep(500)
    gustos.pintar_lista()
    bump_reload()


def quitar_de_seguir(params):
    """Lo hace Nebula con su propia orden, así que no se pierde por dónde ibas: si lo vuelves a ver, reaparece."""
    q = {"action": "hide_continue", "title_id": params.get("title_id", ""), "media": params.get("media", "movie")}
    xbmc.executebuiltin(f"RunPlugin({NEBULA}?{urlencode(q)})", True)
    xbmc.sleep(500)
    bump_reload()
    xbmcgui.Dialog().notification("NebulaFlix", "Quitado de Seguir viendo", xbmcgui.NOTIFICATION_INFO, 3000, False)


# Lo que se ve al abrir «NebulaFlix · Filas» desde Complementos: las filas principales, para probarlas
TEST_MENU = [
    ("Descubre (carrusel)", {"nb": "spotlight"}),
    ("Estrenos de cine", {"nb": "estrenos", "media": "movie", "category": "Película"}),
    ("Seguir viendo", {"nb": "continue"}),
    ("Mi lista", {"nb": "mylist"}),
    ("Películas · Novedades", {"nb": "list", "media": "movie", "sort": "recent"}),
    ("Series · Novedades", {"nb": "list", "media": "series", "sort": "recent"}),
    ("Top 10 películas", {"nb": "list", "media": "movie", "sort": "popular", "limit": "10"}),
    ("Sagas y colecciones", {"nb": "facet", "media": "movie", "field": "collection", "folders": "1"}),
]


def test_menu(handle):
    items = []
    for label, q in TEST_MENU:
        li = xbmcgui.ListItem(label=label, offscreen=True)
        li.setArt({"icon": "DefaultFolder.png", "thumb": "DefaultFolder.png"})
        items.append((f"{SELF}?{urlencode(q)}", li, True))
    xbmcplugin.addDirectoryItems(handle, items, len(items))
    xbmcplugin.endOfDirectory(handle, succeeded=True, cacheToDisc=False)


def main():
    import traceback
    params = dict(parse_qsl(sys.argv[2].lstrip("?"))) if len(sys.argv) > 2 else {}
    CURRENT[0] = sys.argv[0] + (sys.argv[2] if len(sys.argv) > 2 else "")
    if params.get("do") == "fav":
        return toggle_fav(params)
    if params.get("do") == "salva":
        import salvapantallas
        return salvapantallas.poner(salvapantallas.elegido() != salvapantallas.ID)
    if params.get("do") == "ocultar":
        return gustos.ocultar(params.get("title_id", "0"))
    if params.get("do") == "ocultos":
        return gustos.recuperar()
    if params.get("do") == "quitar":
        return quitar_de_seguir(params)
    if params.get("do") == "trailer":
        return play_trailer(params)
    if params.get("do") == "avance":  # el tráiler automático de la cabecera: lo pide Kodi como un vídeo más
        url = trailer_url(params.get("kind", "movie"), params.get("tmdb", ""))
        return xbmcplugin.setResolvedUrl(int(sys.argv[1]), bool(url), xbmcgui.ListItem(path=url or "", offscreen=True))
    if params.get("do") == "diseno":
        return cambiar_diseno()
    if params.get("do") in ("ordenar", "letra", "teclado"):
        import paginas
        return getattr(paginas, params["do"])(params)
    if params.get("do") == "otra":
        return xbmc.executebuiltin("Container.Refresh")
    if params.get("do") == "nada":
        return None
    if params.get("do") == "ver":
        return ver(params.get("title_id", ""))
    if params.get("do") == "poner":
        return poner(params)
    if params.get("do") == "filtros":
        import filtros
        return filtros.abrir(params.get("seccion", ""))
    if params.get("do") == "calendario":
        import calendario
        return calendario.abrir(params.get("title_id", ""))
    if params.get("do") == "apagado":
        import apagado
        return apagado.menu()
    if params.get("do") == "ficha":
        import ficha
        return ficha.abrir(params.get("title_id", ""))
    if params.get("do") == "buscar":
        import buscar
        return buscar.abrir()
    handle = int(sys.argv[1])
    if not params.get("nb"):
        return test_menu(handle)
    rapidas.anotar_actividad()
    try:
        real = rapidas.consulta_real(sys.argv[2])
        if real != sys.argv[2]:
            params = dict(parse_qsl(real.lstrip("?")))
        contenido, titulos, pantalla = guardar(real.lstrip("?"), params)
        if params.get("mas"):
            import paginas
            xbmcplugin.setPluginCategory(handle, paginas.RUBRO[0])
        rapidas.entregar(handle, contenido, titulos, pantalla)
        if params.get("mas"):
            paginas.enfocar(sys.argv[0] + sys.argv[2], paginas.PRIMERO[0])
        if sys.argv[2].startswith("?nb=show"):
            xbmcgui.Window(10000).setProperty(rapidas.SERIE, sys.argv[2].lstrip("?"))
    except Exception:  # noqa: BLE001 - una fila rota nunca debe colgar la portada
        log("Error al preparar la fila:\n" + traceback.format_exc(), xbmc.LOGERROR)
        xbmcplugin.endOfDirectory(handle, succeeded=False, cacheToDisc=False)


def cambiar_diseno():
    """Del diseño nuevo al clásico y al revés. Las series ya preparadas son distintas en cada uno."""
    for nombre in os.listdir(rapidas.carpeta()):
        if nombre.startswith(("nb_show", "nb_episodes", "nb_temporadas")):
            rapidas.borrar(rapidas.carpeta() + nombre)
    xbmcgui.Window(10000).clearProperty(rapidas.PIDE)
    xbmc.executebuiltin("Skin.ToggleSetting(nbClasico)", True)
    bump_reload()


def guardar(consulta, params):
    """Prepara la fila y deja la copia para la próxima vez, si es de la portada (lleva «refresh» o «reload»), una
    serie o una temporada. Si faltan datos de TMDB no se guarda: se completará cuando lleguen."""
    with _GUARDANDO:  # el servicio puede estar preparando otra
        PENDIENTE.clear()
        desde = time.time()
        contenido, titulos = fila(params)
        pantalla = pantalla_serie(params, titulos) if params["nb"] in ("show", "episodes") and not hay(CLASICO) else None
        portada = params["nb"] in PREPARABLES and ("refresh=" in consulta or "reload=" in consulta)
        if (portada and (titulos or "reload=" in consulta)) or (params["nb"] in SERIES and titulos and not PENDIENTE):
            rapidas.escribir(rapidas.ruta(consulta), contenido, titulos, desde, pantalla)
        return contenido, titulos, pantalla


def fila(params):
    """(tipo de contenido, títulos) de una consulta de la skin."""
    limit = int(params["limit"]) if params.get("limit", "").isdigit() else 0
    skip = int(params["skip"]) if params.get("skip", "").isdigit() else 0
    nb = params.get("nb", "")
    cats, archivos = None, []
    if nb == "menu":
        import paginas
        return paginas.menu(params)
    if nb == "spotlight":
        rows, cats = spotlight()
    elif nb == "estrenos":  # uno de más para saber si hace falta «Más…»
        rows = estrenos(params.get("media") or "movie", params.get("category"), skip + (limit or 30) + 1,
                        params.get("genre"), params.get("quality"))
    elif nb == "shuffle":
        rows = shuffled(params, limit or 35)
    elif nb == "show" and not hay(CLASICO):  # una sola pantalla: los capítulos de la temporada que toca
        rows = series_rows("episodes", dict(params, season=temporada_que_toca(params)))
    elif nb == "temporadas":
        rows = [r for r in series_rows("show", params) if r[1].get("action") == "episodes"]
    elif nb in ("show", "episodes"):
        rows = series_rows(nb, params)
    elif nb == "related":
        # «ref» es la ruta del elemento de Nebula; su title_id llega como parámetro suelto
        tid = params.get("title_id")
        rows = collect(get_directory(nebula_url("similar", {"title_id": tid}))) if tid else []
        rows = [r for r in rows if r[1].get("title_id") != tid]
    elif nb == "list" and params.get("mas") and (params.get("sort") or "title") == "title" and not params.get("collection"):
        import paginas
        rows, params["_total"] = paginas.a_z(params)
    else:
        camino = nebula_url(nb, params)
        archivos = cache.fetch(camino) or [] if nb == "random" and params.get("mas") else get_directory(camino)  # otra tanda es otra
        rows = collect(archivos, params.get("only") or None, params.get("folders") == "1")
    fuera = 0
    if nb not in SERIES and nb not in ("continue", "mylist", "search"):  # lo que se ha marcado como «No me interesa»
        no = gustos.ocultos()
        if no:
            antes = len(rows)
            rows = [r for r in rows if str(r[1].get("title_id")) not in no]
            fuera = antes - len(rows)
    rows = rows[skip:]
    total = len(rows)
    if limit:
        rows = rows[:limit]
    if cats is None:
        cats = categories([p.get("title_id") for _, p in rows])
    puntos = notas.leer([("movie" if t["m"] == "movie" else "show", t["p"]["NebulaFlix.tmdb"]) for t, _ in rows
                         if t["m"] in ("movie", "tvshow") and t["p"].get("NebulaFlix.tmdb")])
    suena = {}
    for serie in (False, True):  # ATMOS, ESPAÑOL 5.1…
        suena.update(audio.de([p.get("title_id") for t, p in rows if t["m"] == ("tvshow" if serie else "movie")], serie))
    con_novedades = novedades() if any(t["m"] == "tvshow" for t, _ in rows) else set()
    titulos, kinds = [], set()
    for t, p in rows:
        if t["m"] == "tvshow" and p.get("action") in ("show", "seasons") and p.get("title_id"):
            t["u"] = f"{SELF}?{urlencode({'nb': 'show', 'title_id': p['title_id']})}"
        if not t["d"]:
            t["p"]["IsPlayable"] = "true"
        cat = cats.get(str(p.get("title_id")), "")
        if cat:
            t["p"]["Categoria"] = cat
        if t["m"] != "set":
            ctx = context_menu(p, t["m"], t["p"].get("NebulaFlix.tmdb", ""))
            if nb in SERIES:  # ya estamos dentro de la serie
                ctx = [c for c in ctx if c[0] != "Ir a la serie"]
            if params.get("mas"):
                import paginas
                ctx += paginas.mas_acciones(p, t)
            t["c"] = ctx + t["c"]
            if nb == "episodes" or t["m"] == "episode" and nb in SERIES:
                adornar_capitulo(t)
            else:
                adornos.basico(t)
                if nb == "continue":
                    adornos.seguir(t, imagen_capitulo(t, p))
                    t["c"] = [("Quitar de Seguir viendo", f"RunPlugin({SELF}?{urlencode({'do': 'quitar', 'title_id': p['title_id'], 'media': 'movie' if t['m'] == 'movie' else 'series'})})")] + t["c"] if p.get("title_id") else t["c"]
                    corto = quedan_capitulos(p.get("title_id"), p.get("season"), p.get("episode"))[0] if t["m"] == "episode" else ""
                    if corto:
                        t["p"]["nba"] = corto
                elif limit == 10 and nb == "list":
                    t["p"]["nbe"] = "top"
                tmdb = t["p"].get("NebulaFlix.tmdb")
                if tmdb and t["m"] in ("movie", "tvshow"):
                    imdb, rt = notas.textos(puntos.get(("movie" if t["m"] == "movie" else "show", int(tmdb)))) if tmdb.isdigit() else ("", "")
                    t["p"].update({k: v for k, v in (("nbw", imdb), ("nby", rt)) if v})
                if str(p.get("title_id")) in suena and t["m"] in ("movie", "tvshow"):
                    t["p"].update({k: v for k, v in zip(("nb1", "nb2"), suena[str(p["title_id"])]) if v})
                if t["m"] == "tvshow" and str(p.get("title_id")) in con_novedades:
                    t["p"]["nbh"] = "1"
                if tmdb and t["m"] in ("movie", "tvshow") and hay(CON_TRAILER):
                    t["p"]["nbj"] = urlencode({"kind": "movie" if t["m"] == "movie" else "tv", "tmdb": tmdb})
                    t["i"]["trailer"] = f"{SELF}?do=avance&{t['p']['nbj']}"
        titulos.append(t)
        kinds.add(t["m"])
    if nb in ("shuffle", "random", "facet") or total > len(rows):
        # si se ha elegido cuántos caben en la fila, ese número cuenta también el «Más…»
        justo = bool(limit) and len(rows) == limit and xbmc.getInfoLabel("Skin.String(NumWidgetsItems)") == str(limit)
        more = more_item(nb, params, limit, len(rows) - justo + fuera)
        if more and rows:
            if justo:
                titulos.pop()
            titulos.append(more)
    if params.get("mas"):
        import paginas
        titulos = paginas.montar(nb, params, archivos, titulos)
    if kinds == {"movie"}:
        content = "movies"
    elif kinds == {"tvshow"}:
        content = "tvshows"
    elif "season" in kinds:
        content = "seasons"
    elif kinds and kinds <= {"episode"}:
        content = "episodes"
    elif kinds == {"set"}:
        content = "sets"
    else:
        content = "videos"
    return content, titulos
