# -*- coding: utf-8 -*-
"""Caché de las respuestas de Nebula, para que las filas salgan al momento.

Cada fila pide una lista a Nebula a través de Kodi (Files.GetDirectory), y eso arranca Nebula y abre
su catálogo: con 16 filas por sección se nota. Aquí se guarda cada respuesta en el perfil del
complemento y se reutiliza mientras sea válida:

- Las listas normales valen 6 horas; las de azar de Nebula, 1 hora.
- «Seguir viendo» y «Mi lista» no se guardan nunca: cambian al ver algo.
- Si Nebula actualiza su catálogo, todo lo guardado antes deja de valer.
- El servicio del complemento las vuelve a pedir en segundo plano antes de que caduquen (warm), así
  que al entrar en una sección normalmente ya están listas.
"""
import hashlib
import html
import json
import os
import time
import re
from urllib.parse import parse_qsl, quote, urlencode, urlsplit

import xbmc
import xbmcvfs

import rapidas

PROPS = ["title", "art", "plot", "year", "rating", "votes", "genre", "uniqueid", "runtime", "mpaa",
         "showtitle", "season", "episode", "playcount", "resume", "studio", "premiered", "tagline",
         "originaltitle", "country", "director", "dateadded", "streamdetails"]
CATALOG = "special://profile/addon_data/plugin.video.nebula/catalog.sqlite"
NO_CACHE = {"continue", "mylist", "fav", "refresh", "search", "search_menu", "play", "show", "episodes", "seasons"}
TTL = {"random": 3600}
TTL_DEFAULT = 6 * 3600
TMDB_TTL = 7 * 24 * 3600  # datos de capítulos de TMDB: cambian poco
TMDB_HELPER = "plugin://plugin.video.themoviedb.helper/"
TMDB_PROPS = ["title", "plot", "firstaired", "premiered", "episode", "season", "art", "runtime"]
PREFETCH_PROP = "NebulaFlix.TMDB"  # temporadas que el servicio tiene que pedir a TMDB Helper
KEEP_UNUSED = 7 * 24 * 3600  # lo que no se usa en una semana se borra


SYNC_LOCK = CATALOG + ".sync.lock"  # Nebula lo crea mientras actualiza su catálogo
BUSY_MAX = 20 * 60  # un candado más viejo que esto es de un cierre a medias: no cuenta


def _log(msg, level=xbmc.LOGDEBUG):
    xbmc.log(f"[plugin.video.nebulaflix] caché: {msg}", level)


def folder():
    path = xbmcvfs.translatePath("special://profile/addon_data/plugin.video.nebulaflix/cache/")
    os.makedirs(path, exist_ok=True)
    return path


def action_of(path):
    return dict(parse_qsl(urlsplit(path).query)).get("action", "")


def is_tmdb(path):
    return path.startswith(TMDB_HELPER)


def tmdb_path(tmdb, season):
    return TMDB_HELPER + "?" + urlencode({"info": "episodes", "tmdb_type": "tv", "tmdb_id": tmdb, "season": season})


def ttl_for(path):
    if is_tmdb(path):
        return TMDB_TTL
    a = action_of(path)
    if a in NO_CACHE:
        return 0
    return TTL.get(a, TTL_DEFAULT)


def catalog_mtime():
    try:
        return os.path.getmtime(xbmcvfs.translatePath(CATALOG))
    except OSError:
        return 0


def _file(path):
    return os.path.join(folder(), hashlib.sha1(path.encode("utf-8")).hexdigest() + ".json")


def nebula_busy():
    """True mientras Nebula está actualizando su catálogo (su base de datos puede estar bloqueada)."""
    try:
        age = time.time() - os.path.getmtime(xbmcvfs.translatePath(SYNC_LOCK))
    except OSError:
        return False
    if age > 60:  # Nebula lo acompaña de una propiedad: sin ella, es de antes de un apagón
        import xbmcgui
        if not xbmcgui.Window(10000).getProperty("nebula.syncing"):
            return False
    return age < BUSY_MAX


def wait_nebula(max_wait=45, should_stop=None):
    """Espera a que Nebula termine de actualizar el catálogo (como mucho max_wait segundos)."""
    mon = xbmc.Monitor()
    end = time.time() + max_wait
    while nebula_busy() and time.time() < end:
        if mon.waitForAbort(1) or (should_stop and should_stop()):
            return False
    return not nebula_busy()


def fetch(path, props=None, retries=2):
    """Como _fetch_once, pero si falla lo reintenta unos segundos después: Nebula puede fallar mientras
    actualiza su catálogo («database is locked») o mientras se está actualizando a sí mismo. Lo normal es que
    conteste también entonces: primero se pregunta, y solo si no contesta se espera a que acabe."""
    mon = xbmc.Monitor()
    for attempt in range(retries + 1):
        ocupada = not is_tmdb(path) and nebula_busy()
        if ocupada and attempt:
            wait_nebula()
        files = _fetch_once(path, props)
        if files or files is not None and (not ocupada or attempt):  # vacía y a medio actualizar: se vuelve a mirar
            return files
        if attempt < retries and mon.waitForAbort(2 + 2 * attempt):
            break
    return None


def _fetch_once(path, props=None):
    """Pide la lista a Kodi (que arranca Nebula). Devuelve la lista de elementos o None si falla."""
    req = {"jsonrpc": "2.0", "id": 1, "method": "Files.GetDirectory",
           "params": {"directory": path, "media": "video", "properties": props or PROPS}}
    raw = xbmc.executeJSONRPC(json.dumps(req))
    try:
        data = json.loads(raw)
    except ValueError:
        _log(f"respuesta no válida para {path}", xbmc.LOGWARNING)
        return None
    if "error" in data:
        _log(f"error de Kodi al leer {path}: {data['error']}", xbmc.LOGWARNING)
        return None
    return (data.get("result") or {}).get("files") or []


def store(path, files, props=None):
    if not files or not ttl_for(path):
        return
    tmp = rapidas.tmp(_file(path))
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"path": path, "time": time.time(), "used": time.time(), "files": files, "props": props}, fh)
        os.replace(tmp, _file(path))
    except OSError as exc:
        _log(f"no se pudo guardar: {exc}")


def load_stale(path):
    """Lo último que se guardó de esa lista, aunque ya haya caducado (para no dejar una fila vacía)."""
    try:
        with open(_file(path), encoding="utf-8") as fh:
            return json.load(fh).get("files") or None
    except (OSError, ValueError):
        return None


def load(path):
    """Lo guardado si sigue valiendo; si no, None."""
    ttl = ttl_for(path)
    if not ttl:
        return None
    try:
        with open(_file(path), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    if time.time() - data.get("time", 0) > ttl or (not is_tmdb(path) and data.get("time", 0) < catalog_mtime()):
        return None
    if time.time() - data.get("used", 0) > 12 * 3600:  # anota el uso (para la precarga), sin reescribir a cada rato
        data["used"] = time.time()
        try:
            with open(_file(path), "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        except OSError:
            pass
    return data.get("files") or []


def get(path, props=None):
    files = load(path)
    if files is not None:
        return files
    stale = load_stale(path) if ttl_for(path) else None
    if stale and not is_tmdb(path):
        # Ha caducado o Nebula ha actualizado el catálogo: la fila sale ya con lo último guardado y el
        # servicio la renueva por detrás. Nebula tarda casi un segundo por fila; así no se espera nunca.
        return stale
    files = fetch(path, props)
    if files is None:
        return stale or []
    store(path, files, props)
    return files


NEBULA = "plugin://plugin.video.nebula/"
OWN = {"nb", "limit", "reload", "refresh", "do", "only", "ref", "folders", "mas"}


def consulta(q):
    """Los parámetros de una consulta de la skin."""
    return dict(parse_qsl(q.lstrip("?"), keep_blank_values=True))


def peticiones(q):
    """Lo que hay que pedir a Nebula para llenar una fila de la skin. Los estrenos salen de su catálogo:
    no hay nada que pedir."""
    p = consulta(q)
    nb = p.get("nb", "")
    rest = {k: v for k, v in p.items() if k not in OWN}
    if nb in ("list", "facet", "random"):
        return [NEBULA + "?" + urlencode(dict({"action": nb}, **rest))]
    if nb == "shuffle":
        return [NEBULA + "?" + urlencode(dict({"action": "list"}, **rest))]
    if nb == "spotlight":
        return [NEBULA + "?action=random&media=movie", NEBULA + "?action=random&media=series"]
    return []


def filas_skin(xml):
    """[(número de lista, consulta)] de todas las filas del menú, en su orden. Se lee del menú generado, así
    que sirve también si se personaliza. El carrusel va al final, sin número."""
    try:
        with open(xml + "Includes_Nebula.xml", encoding="utf-8") as fh:
            rutas = {n: html.unescape(q) for n, q in re.findall(
                r'<variable name="nbPath(\w+)">\s*<value>plugin://plugin\.video\.nebulaflix/\?([^<\s]*)', fh.read())}
        with open(xml + "script-skinshortcuts-includes.xml", encoding="utf-8") as fh:
            menu = fh.read()
    except OSError:
        return []
    # nbF<lista>: 22N00/24N00 + número del menú
    patron = r'<variable name="nbF(2[24]\d00)(\d+)">(?:(?!</variable>).)*?\$VAR\[nbPath(\w+)\]'
    filas = {(int(m), int(n)): rutas[ruta] for n, m, ruta in re.findall(patron, menu, flags=re.S) if ruta in rutas}
    out = [(f"{n}{m}", filas[m, n]) for m, n in sorted(filas)]
    return out + [("", q) for q in rutas.values() if q.startswith("nb=spotlight")]


def seed(paths, should_stop):
    """Precarga: pide, de una en una, las filas que aún no están guardadas o ya no valen."""
    done = 0
    for path in paths:
        if should_stop() or nebula_busy():  # en segundo plano nunca se molesta a Nebula mientras actualiza
            break
        if load(path) is not None:
            continue
        files = fetch(path, retries=0)
        if files:
            store(path, files)
            done += 1
        xbmc.sleep(100)
    return done


def imagen_fila(url):
    """La carátula al tamaño al que se ve en las filas (unos 250 px), que pesa la mitad que la de w500.
    En pantallas de más de 1440 líneas se queda la grande."""
    if _pantalla_grande():
        return url
    return url.replace("/t/p/w500/", "/t/p/w342/").replace("%2ft%2fp%2fw500%2f", "%2ft%2fp%2fw342%2f")


_GRANDE = []


def _pantalla_grande():
    if not _GRANDE:
        import xbmcgui
        _GRANDE.append(xbmcgui.getScreenHeight() > 1440)
    return _GRANDE[0]


def actividad():
    import xbmcgui
    try:
        return float(xbmcgui.Window(10000).getProperty(rapidas.ACTIVIDAD) or 0)
    except ValueError:
        return 0.0


def guardar_imagen(url):
    """Al abrir una imagen por image://, Kodi la descarga, si no la tiene, a su propia caché de carátulas."""
    if url.startswith("http"):
        url = "image://" + quote(url, safe="") + "/"
    f = xbmcvfs.File(url)
    try:
        f.readBytes(1)
    finally:
        f.close()


def warm(should_stop, max_items=200):
    """Para el servicio: vuelve a pedir lo que se ha usado esta semana y va a caducar pronto
    (o ya no vale porque Nebula actualizó el catálogo). Borra lo que no se usa."""
    now, cat = time.time(), catalog_mtime()
    done = 0
    try:
        names = os.listdir(folder())
    except OSError:
        return 0
    for name in names:
        if not name.endswith(".json") or should_stop() or nebula_busy():
            continue
        full = os.path.join(folder(), name)
        try:
            with open(full, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        if now - data.get("used", 0) > KEEP_UNUSED:
            try:
                os.remove(full)
            except OSError:
                pass
            continue
        path = data.get("path", "")
        ttl = ttl_for(path)
        if not ttl or is_tmdb(path):  # lo de TMDB no se precarga: caduca solo a la semana
            continue
        if now - data.get("time", 0) < ttl * 0.8 and data.get("time", 0) >= cat:
            continue
        if "offset=" in path:  # una página de «Más»: se pide cuando se abre, no se renueva por si acaso
            try:
                os.remove(full)
            except OSError:
                pass
            continue
        files = fetch(path, data.get("props"), retries=0)
        if files:
            data.update(time=time.time(), files=files)
            try:
                with open(full, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
            except OSError:
                pass
            done += 1
        if done >= max_items:
            break
        xbmc.sleep(150)
    return done


def request_tmdb(tmdb, seasons, refresh=""):
    """Encarga al servicio pedir a TMDB Helper los capítulos de esas temporadas (en segundo plano).
    Si se da «refresh», al terminar recarga esa lista si sigue abierta."""
    import xbmcgui
    home = xbmcgui.Window(10000)
    try:
        queue = json.loads(home.getProperty(PREFETCH_PROP) or "[]")
    except ValueError:
        queue = []
    queue.append({"tmdb": str(tmdb), "seasons": [str(x) for x in seasons], "refresh": refresh})
    home.setProperty(PREFETCH_PROP, json.dumps(queue[-20:]))


_ES = set("el la los las de del que y en un una por con para se su sus al es lo como pero más tras sin sobre entre cuando le les ya muy".split())
_EN = set("the and of to a in is his her their with for on as at by from that this they he she it an be has have must after into".split())


def es_castellano(text):
    """Cálculo sencillo: ¿el texto parece castellano y no inglés?"""
    low = text.lower()
    words = [w.strip(".,;:!?¿¡\"'()«»—-") for w in low.split()]
    es = sum(w in _ES for w in words) + 2 * sum(low.count(c) for c in "áéíóúñ¿¡")
    en = sum(w in _EN for w in words)
    return es >= en
