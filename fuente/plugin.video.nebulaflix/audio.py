# -*- coding: utf-8 -*-
"""Cómo suena un título y en qué idioma, según lo que Nebula sabe de sus enlaces. Si no lo sabe, no se dice nada."""
import json
import re

ESPANOL = re.compile(r"\b(esp|spa|cas|es|español|castellano)\b", re.I)
IDIOMA = re.compile(r"\b(esp|spa|cas|eng|ing|fre|fra|ita|ger|deu|jpn|jap|kor|por|rus|chi|zho|cat|dut|nld|swe|dan|nor|hin|tur|pol|vo|vose)\b", re.I)
CANALES = {8: "7.1", 7: "6.1", 6: "5.1", 2: "2.0", 1: "MONO"}


def pistas(mediainfo):
    try:
        return [a for a in (json.loads(mediainfo or "{}").get("audio") or []) if isinstance(a, dict)]
    except (ValueError, AttributeError):
        return []


def canales_de(pista):
    try:
        return int(float(pista.get("channels") or 0))
    except (TypeError, ValueError):
        return 0


def etiquetas(filas):
    """(«ATMOS», «ESPAÑOL 5.1») de los enlaces [(audio, info, raw_quality, mediainfo)] de un título."""
    atmos = espanol = False
    sin_dato = False
    canales = 0
    for audio, info, crudo, medios in filas:
        texto = f"{audio or ''} {info or ''} {crudo or ''}"
        lista = pistas(medios)
        atmos = atmos or "atmos" in texto.lower() or any("atmos" in f"{a.get('title')} {a.get('profile')}".lower() for a in lista)
        suyas = [a for a in lista if str(a.get("lang") or "").lower() in ("spa", "es", "esp", "cas")]
        if suyas:
            espanol = True
            canales = max(canales, *(canales_de(a) for a in suyas))
        elif ESPANOL.search(texto):
            espanol = True
        elif not lista and not IDIOMA.search(texto):
            sin_dato = True
        elif lista and any(not a.get("lang") or a.get("lang") == "und" for a in lista):
            sin_dato = True
    if espanol:
        idioma = "ESPAÑOL" + (f" {CANALES[canales]}" if canales in CANALES else "")
    else:
        idioma = "SOLO V.O." if filas and not sin_dato else ""
    return "ATMOS" if atmos else "", idioma


def de(ids, serie=False):
    """{título: (atmos, idioma)}"""
    import completo
    ids = [int(i) for i in ids if str(i).isdigit()]
    out = {}
    for n in range(0, len(ids), 300):
        trozo = ids[n:n + 300]
        marcas = ",".join("?" * len(trozo))
        consulta = (f"SELECT DISTINCT title_id, audio, info, raw_quality, '' FROM rb_episode_links WHERE title_id IN ({marcas})" if serie else
                    f"SELECT title_id, audio, info, raw_quality, mediainfo FROM rb_movie_links WHERE title_id IN ({marcas})")
        grupos = {}
        for f in completo._leer(completo.CATALOG, consulta, trozo):
            grupos.setdefault(str(f[0]), []).append(f[1:])
        out.update({t: etiquetas(g) for t, g in grupos.items()})
    return out
