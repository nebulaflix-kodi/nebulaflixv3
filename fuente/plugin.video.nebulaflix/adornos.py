# -*- coding: utf-8 -*-
"""Lo que el diseño nuevo enseña de cada título, ya redactado: la skin solo tiene que pintarlo.

Todo va en propiedades que empiezan por «nb», las mismas en los títulos de Nebula y en las copias .m3u8:
nbt título · nbm línea de datos · nbq calidad · nbp sinopsis limpia · nbe estilo de tarjeta (seguir, top) ·
nbd subtítulo de la tarjeta · nbg cuánto se ha visto (0-100) · nbl imagen apaisada
"""
import re
import unicodedata

TECNICA = re.compile(r"^\[COLOR[^\]]*\](.*?)\[/COLOR\]\s*", re.S)
ETIQUETA = re.compile(r"\[/?(?:B|I|COLOR[^\]]*)\]")


def partes(plot):
    """(datos técnicos que Nebula pone delante, sinopsis). A veces pone antes «Te quedaste en…»: eso ya lo dice la barra."""
    datos, resto = [], plot or ""
    while True:
        m = TECNICA.match(resto)
        if not m:
            resto = resto.strip()
            return datos, "" if resto == "Sin sinopsis." else resto
        for x in (ETIQUETA.sub("", x).strip() for x in m.group(1).split("·")):
            if x and not x.startswith("Te quedaste"):
                datos.append(x)
        resto = resto[m.end():]


def duracion(segundos):
    h, m = divmod(int(segundos or 0) // 60, 60)
    return f"{h} h {m} min" if h and m else f"{h} h" if h else f"{m} min" if m else ""


def estreno(fecha, ano):
    """La fecha de estreno en números (04/03/2026). Si falta, no cuadra con el año o es un 1 de enero, que suele ser relleno, solo el año."""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", str(fecha or ""))
    if m and m[1] == str(ano) and "00" not in m.groups()[1:] and m.groups()[1:] != ("01", "01"):
        return f"{m[3]}/{m[2]}/{m[1]}"
    return str(ano or "")


def calidad(datos):
    return next((d for d in datos if re.match(r"^(4K|2160p|1080p|720p|SD|DVD|HD)", d)), "")


def quedan(pos, total):
    m = max(1, round((total - pos) / 60))
    return f"Quedan {duracion(m * 60)}"


INGLES = {"Action & Adventure": "Acción y aventura", "Sci-Fi & Fantasy": "Ciencia ficción y fantasía", "War & Politics": "Bélica y política",
          "Kids": "Infantil", "Soap": "Telenovela", "Talk": "Entrevistas", "News": "Noticias", "Reality": "Telerrealidad"}


def generos(lista, cuantos):
    """TMDB no traduce algunos géneros de series."""
    return ", ".join(INGLES.get(g.strip(), g.strip()) for g in lista[:cuantos] if g.strip())


def basico(t):
    """Título, línea de datos, calidad y sinopsis."""
    i, p = t["i"], t["p"]
    datos, sinopsis = partes(i.get("plot", ""))
    p["nbt"] = i.get("title") or t["l"]
    q = calidad(datos)
    if q:
        p["nbq"] = q.replace("2160p", "4K")
    linea = []
    if i.get("year"):
        linea.append(estreno(i.get("premiered"), i["year"]))
    dur = duracion(i.get("runtime")) or next((d for d in datos if re.match(r"^\d+ (?:h|min)", d)), "")
    if dur:
        linea.append(dur)
    linea += [d for d in datos if re.match(r"^\d+ (?:episodio|temporada)", d)]
    if i.get("genre"):
        linea.append(generos(i["genre"], 2))
    if linea:
        p["nbm"] = " · ".join(linea)
    if i.get("rating") and i["rating"][0] >= 1:
        p["nbr"] = f"{i['rating'][0]:.1f}".replace(".", ",")
    if sinopsis:
        p["nbp"] = " ".join(sinopsis.split())


def seguir(t, imagen=""):
    """Tarjeta apaisada: qué es, por dónde vas y cuánto queda."""
    i, p = t["i"], t["p"]
    p["nbe"] = "seguir"
    p["nbl"] = imagen or t["a"].get("landscape") or t["a"].get("fanart") or t["a"].get("poster") or ""
    res = i.get("resume")
    resto = ""
    if res and res[1] > 0:
        p["nbg"] = str(max(2, min(98, round(100 * res[0] / res[1]))))
        resto = quedan(*res)
    if t["m"] == "episode":
        p["nbt"] = i.get("showtitle") or p.get("nbt", "")
        ep = f"T{i.get('season', 0)} E{i.get('episode', 0)}"
        p["nbd"] = f"{ep} · {resto or 'Siguiente episodio'}"
        p.pop("nbm", None)
    else:
        p["nbd"] = resto or p.get("nbm", "")
        p.pop("nbm", None)


def simple(texto):
    """Sin acentos, signos ni mayúsculas, para comparar."""
    t = unicodedata.normalize("NFKD", texto.lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).split())
