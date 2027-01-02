# -*- coding: utf-8 -*-
"""Las páginas que se abren con «Más» y desde los menús de Nebula: todo el catálogo en mosaico, con los mismos datos que las filas del Inicio.

Los títulos los da Nebula, página a página, y los adorna completo.fila() como los de cualquier fila. Aquí está lo demás: convertir las
direcciones de Nebula en las nuestras (propia), lo que se lee arriba a la derecha (RUBRO) y las tarjetas que no son títulos («Página
siguiente», «Ordenar y filtrar», «Ir a la letra», «Otra tanda»). La vista es View_509_Mosaico.xml.
"""
import re
from urllib.parse import urlencode

import xbmc
import xbmcgui

import adornos
import completo

LISTAS = {"list", "random", "similar", "mylist", "continue", "facet", "search"}  # se abren en mosaico
MENUS = {"", "movies", "series", "search_menu"}  # se ven como siempre, pero llevan a las nuestras
NOMBRES = {"Película": "Películas", "Dibujo": "Dibujos", "Documental": "Documentales", "General": "Series", "Anime": "Anime", "Música": "Música"}
ORDENES = (("popular", "Populares"), ("recent", "Novedades"), ("rating", "Mejor valoradas"), ("title", "Título (A-Z)"),
           ("year", "Año: más recientes primero"), ("year_asc", "Año: más antiguas primero"))
CORTOS = {"popular": "populares", "recent": "novedades", "rating": "mejor valoradas", "title": "de la A a la Z", "year": "más recientes primero",
          "year_asc": "más antiguas primero"}
CAMPOS = {"genre": "Géneros", "decade": "Por décadas", "collection": "Sagas y colecciones", "category": "Categorías"}
ARTICULOS = ("el", "la", "los", "las", "the", "un", "una", "a", "an")
RUBRO = [""]
PRIMERO = [0]  # cuántas tarjetas hay delante del primer título


def direccion(**q):
    return f"{completo.SELF}?{urlencode(q)}"


def propia(url):
    """La dirección de NebulaFlix que enseña lo mismo que una de Nebula. Lo que no es una lista o un menú (ajustes…) se queda igual."""
    if not url.startswith(completo.NEBULA):
        return url
    q = completo.nebula_params(url)
    accion = q.pop("action", "")
    if accion in LISTAS:
        if accion == "facet":
            q["folders"] = "1"
        return direccion(nb=accion, **{k: v for k, v in q.items() if v}, mas="1")
    if accion in MENUS:
        return direccion(nb="menu", de=accion, **{k: v for k, v in q.items() if v})
    if accion == "search_new":
        return direccion(do="teclado", **q)
    return url


def tarjeta(nombre, url, detalle="", texto="", carpeta=False):
    return {"u": url, "d": carpeta, "l": nombre, "m": "", "c": [], "a": {}, "i": {"title": nombre},
            "p": {k: v for k, v in (("nbt", nombre), ("nbd", detalle), ("nbp", texto)) if v}}


def _numero(texto):
    return int(texto.replace(".", ""))


def _puntos(n):
    return f"{n:,}".replace(",", ".") if n > 9999 else str(n)


def _quita_vistas(params):
    if params.get("media", "movie") != "movie":
        return False
    if params.get("unseen") in ("0", "1"):
        return params["unseen"] == "1"
    try:
        import xbmcaddon
        return xbmcaddon.Addon("plugin.video.nebula").getSettingBool("hide_watched")
    except Exception:  # noqa: BLE001 - si no se puede saber, no se dice nada
        return False


def _filtros(params):
    return {k: params[k] for k in ("media", "sort", "genre", "category", "decade", "collection", "quality", "unseen") if params.get(k)}


def _decada(d):
    return "sin año" if int(d) <= 0 else f"años {d if int(d) >= 2000 or int(d) < 1900 else str(d)[2:]}"


def montar(nb, params, archivos, titulos):
    """Añade a los títulos las tarjetas de la página y deja en RUBRO dónde estamos."""
    antes, despues = [], []
    pelis = params.get("media", "movie") == "movie"
    if nb == "list":
        desde, orden, hasta, total = int(params.get("offset") or 0), params.get("sort") or "title", 0, 0
        for f in archivos:
            p = completo.nebula_params(f.get("file") or "")
            if p.get("action") == "list" and f.get("filetype") == "directory" and int(p.get("offset") or 0) > desde:
                m = re.search(r"T[ií]tulos ([\d.]+.[\d.]+) de ([\d.]+)", f.get("plot") or "")
                hasta, total = int(p["offset"]), _numero(m[2]) if m else 0
                despues = [tarjeta("Página siguiente", propia(f["file"]), m[1] if m else "", f"Títulos {m[1]} de {_puntos(total)}" if m else "", True)]
        if "_total" in params:  # A-Z: la hacemos nosotros (a_z)
            total = params["_total"]
            hasta = min(desde + _por_pagina(), total)
            if hasta < total:
                tramo = f"{hasta + 1}–{min(hasta + _por_pagina(), total)}"
                despues = [tarjeta("Página siguiente", direccion(nb="list", **_filtros(params), offset=str(hasta), mas="1"), tramo, f"Títulos {tramo} de {_puntos(total)}", True)]
        if not hasta:
            hasta = total = desde + sum(1 for f in archivos if completo.nebula_params(f.get("file") or "").get("action") in completo.TITLE_ACTIONS)
        sin_vistas = _quita_vistas(params)
        if not desde:
            if not params.get("collection"):
                antes.append(tarjeta("Ordenar y filtrar", direccion(do="ordenar", **_filtros(params)), CORTOS.get(orden, "") + (" · sin las vistas" if sin_vistas else ""),
                                     "Cambia el orden o esconde lo que ya has visto."))
            if orden == "title" and despues:
                antes.append(tarjeta("Ir a la letra", direccion(do="letra", **_filtros(params)), "", "Salta a los títulos que empiezan por una letra."))
        que = (params.get("collection") or NOMBRES.get(params.get("category")) or ("Películas" if pelis else "Series"))
        if params.get("genre"):
            que += " · " + adornos.generos([params["genre"]], 1)
        if params.get("decade"):
            que += " · " + _decada(params["decade"])
        if params.get("quality") == "4k":
            que += " en 4K"
        tramo = f"{_puntos(desde + 1)}–{_puntos(hasta)}" + (f" de {_puntos(total)}" if despues or desde else "") if hasta > desde else ""
        RUBRO[0] = " · ".join(x for x in (que, CORTOS.get(orden), "sin las vistas" if sin_vistas else "", tramo) if x)
    elif nb in ("random", "shuffle"):
        antes.append(tarjeta("Otra tanda", direccion(do="otra"), "", "Mezcla de nuevo y saca otra selección."))
        RUBRO[0] = "Sorpréndeme"
    elif nb == "facet":
        titulos = sorted(titulos, key=lambda t: not adornos.simple(t["l"]))  # en otros alfabetos no hay letra para escribirlos: al final
        RUBRO[0] = CAMPOS.get(params.get("field") or "genre", "") + (" · películas" if pelis else " · series")
    elif nb == "similar":
        fila = completo._leer(completo.CATALOG, "SELECT title FROM rb_titles WHERE id = ?", (int(params.get("title_id") or 0),))
        RUBRO[0] = f"Como «{fila[0][0]}»" if fila else "Más como esta"
    elif nb == "search":
        n = len(titulos)
        antes.append(tarjeta("Buscar otra cosa", direccion(do="teclado", q=params.get("q", ""), media=params.get("media", "")), "", "Abre el teclado con esta búsqueda."))
        RUBRO[0] = f"«{params.get('q', '')}» · {n} resultado{'s' if n != 1 else ''}"
    else:
        RUBRO[0] = {"mylist": "Mi lista", "continue": "Seguir viendo", "estrenos": "Últimos estrenos"}.get(nb, "")
    if not titulos:
        despues.insert(0, tarjeta("No hay nada aquí", direccion(do="nada"), "", "Prueba con otro orden o filtro." if nb == "list" else ""))
    PRIMERO[0] = len(antes) if titulos else 0
    return antes + titulos + despues


def mas_acciones(p, t):
    """Lo que lleva el menú contextual de Nebula y no el de las filas."""
    tid, serie = p.get("title_id"), t["m"] == "tvshow"
    if not tid or t["m"] not in ("movie", "tvshow"):
        return []
    visto = bool(t["i"].get("playcount"))
    q = {"action": "watched", "title_id": tid, "media": "series" if serie else "movie", "value": "0" if visto else "1"}
    return [("Marcar como no vista" if visto else "Marcar como vista", f"RunPlugin({completo.NEBULA}?{urlencode(q)})")]


def menu(params):
    """Un menú de Nebula tal cual, pero que lleva a nuestras páginas."""
    q = {k: v for k, v in params.items() if k not in ("nb", "de")}
    archivos = completo.cache.fetch(completo.nebula_url(params.get("de", ""), q)) or []
    return "videos", [{"u": propia(f["file"]), "d": f.get("filetype") == "directory", "l": f.get("label") or "", "a": dict(f.get("art") or {}),
                       "i": {"title": f.get("label") or "", "plot": f.get("plot") or ""}, "p": {}, "c": [], "m": ""} for f in archivos if f.get("file")]


def ordenar(params):
    filtros = _filtros(params)
    actual, textos, hace = filtros.get("sort") or "title", [], []
    for k, v in ORDENES:
        textos.append(f"{v}  ·  ahora" if k == actual else v)
        hace.append(("sort", k))
    if filtros.get("media", "movie") == "movie":
        quita = _quita_vistas(filtros)
        textos.append("Mostrar también las que ya he visto" if quita else "Ocultar las que ya he visto")
        hace.append(("unseen", "0" if quita else "1"))
        en4k = filtros.get("quality") == "4k"
        textos.append("Ver todas las calidades" if en4k else "Solo en 4K")
        hace.append(("quality", "" if en4k else "4k"))
    n = xbmcgui.Dialog().select("Ordenar y filtrar", textos, preselect=[k for k, _ in ORDENES].index(actual) if actual in CORTOS else 0)
    if n >= 0:  # sin «replace»: Kodi olvidaría de dónde se venía y Atrás acabaría en la raíz de Vídeos
        filtros[hace[n][0]] = hace[n][1]
        xbmc.executebuiltin(f"Container.Update({direccion(nb='list', **{k: v for k, v in filtros.items() if v}, mas='1')})")


def _clave(titulo, ano):
    """Como Nebula, sin tildes ni artículo inicial; pero lo que no empieza por letra (cifras, otros alfabetos), al final."""
    n = adornos.simple(titulo or "")
    trozos = n.split()
    if len(trozos) > 1 and trozos[0] in ARTICULOS:
        n = " ".join(trozos[1:])
    return (0 if n[:1].isalpha() else 1, n, -int(ano or 0))


def ordenadas(params):
    """[(clave, id)] de una lista de la A a la Z. La de Nebula no se usa: con el catálogo entero, su consulta no acaba nunca y deja Kodi ocupado."""
    f = _filtros(params)
    donde, args = ["media_type = ?", "links > 0"], [f.get("media", "movie")]
    if f.get("genre"):
        donde.append("instr(',' || replace(genres, ', ', ',') || ',', ',' || ? || ',') > 0")
        args.append(f["genre"])
    if f.get("category"):
        donde.append("category = ?")
        args.append(f["category"])
    if f.get("decade"):
        d = int(f["decade"])
        donde.append("year BETWEEN ? AND ?" if d > 0 else "(year IS NULL OR year BETWEEN ? AND ?)")
        args += [d, d + 9] if d > 0 else [-9999, 0]
    if f.get("quality") == "4k":
        donde.append("id IN (SELECT title_id FROM rb_movie_links WHERE lower(quality) IN ('4k', '2160p'))")
    filas = completo._leer(completo.CATALOG, f"SELECT id, title, year FROM rb_titles WHERE {' AND '.join(donde)}", args)
    if _quita_vistas(f):
        vistas = {t for t, in completo._leer(completo.USUARIO, "SELECT title_id FROM progress WHERE media_type = 'movie' AND watched = 1", ())}
        filas = [x for x in filas if x[0] not in vistas]
    return sorted((_clave(t, a), i) for i, t, a in filas)


def _por_pagina():
    try:
        import xbmcaddon
        n = xbmcaddon.Addon("plugin.video.nebula").getSetting("page_size")
    except Exception:  # noqa: BLE001
        n = ""
    return int(n) if n.isdigit() and int(n) else 50


def a_z(params):
    todas, desde = ordenadas(params), int(params.get("offset") or 0)
    ids = [i for _, i in todas[desde:desde + _por_pagina()]]
    filas = {f[0]: f for f in completo._leer(completo.CATALOG, f"SELECT {completo.COLUMNAS} FROM rb_titles WHERE id IN ({','.join('?' * len(ids))})", ids)} if ids else {}
    return completo.del_catalogo([filas[i] for i in ids if i in filas], params.get("media", "movie")), len(todas)


def letra(params):
    f = _filtros(params)
    letras = []
    for n, (clave, _) in enumerate(ordenadas(params)):
        c = clave[1][:1].upper()
        c = c if "A" <= c <= "Z" else "#"
        if not letras or letras[-1][0] != c:
            letras.append([c, n, 0])
        letras[-1][2] += 1
    if not letras:
        return
    n = xbmcgui.Dialog().select("Ir a la letra", [f"{c}   ·   {k} título{'s' if k != 1 else ''}" for c, _, k in letras])
    if n >= 0:
        f.update(sort="title", offset=str(letras[n][1]))
        xbmc.executebuiltin(f"Container.Update({direccion(nb='list', **{k: v for k, v in f.items() if v}, mas='1')})")


def teclado(params):
    """La búsqueda de Nebula: por saga, año, género o número de IMDb, y perdonando faltas."""
    k = xbmc.Keyboard(params.get("q", ""), {"movie": "Buscar películas", "series": "Buscar series"}.get(params.get("media"), "¿Qué quieres ver?"))
    k.doModal()
    q = (k.getText() or "").strip() if k.isConfirmed() else ""
    if q:
        xbmc.executebuiltin(f"Container.Update({direccion(nb='search', q=q, **({'media': params['media']} if params.get('media') else {}), mas='1')})")


def enfocar(aqui, n):
    """El foco, en el primer título y no en «Volver» u «Ordenar y filtrar». Si se vuelve atrás, Kodi ya lo ha dejado donde estaba."""
    dato = xbmc.getInfoLabel
    for _ in range(60):
        if dato("Container.FolderPath") == aqui and xbmc.getCondVisibility("Control.IsVisible(509) + !Container(509).IsUpdating") and dato("Container(509).NumItems") not in ("", "0"):
            if dato("Container(509).CurrentItem") in ("", "0", "1"):
                n += dato("Container(509).ListItemAbsolute(0).Label") == ".."
                xbmc.executebuiltin(f"SetFocus(509,{n},absolute)")
            return
        xbmc.sleep(40)
