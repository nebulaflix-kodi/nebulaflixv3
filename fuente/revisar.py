# -*- coding: utf-8 -*-
"""Revisión rápida antes de publicar: python fuente/revisar.py

Compila el Python, lee los XML y busca en la skin imágenes, variables, includes, letras, colores, temporizadores y destinos del
foco que no existan; y, en todo el repositorio, claves, correos o rutas de un equipo que no deban publicarse.
Lo que está en HEREDADO viene de la skin de la que parte esta: no molesta.
"""
import ast
import re
import sys
import xml.dom.minidom
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ, SKIN = AQUI.parent, AQUI / "skin.nebulaflix"
HEREDADO = {
    "EXP Vista56", "VAR NebulaFlixTitulo", "color panel_bg", "color texto_sombra", "destino ondown 12104", "destino onright 26000", "destino onright 27000",
    "imagen NebulaFlix/iconsVideoaudio/3D_1.png", "imagen backgrounds/primary.jpg", "imagen buttons/color-back.png", "imagen common/white.png",
    "imagen frame/InfoBar.png", "imagen frame/item-count.png", "imagen icons/OverlayLocal.png", "imagen icons/OverlayWatched.png",
    "imagen icons/profiles/profile-diffuse.png", "imagen icons/pvr/premiere.png", "imagen spinner.png", "imagen white.jpg",
    "imagen windows/pvr/epg_progress_vertical.png"}  # (NebulaFlixTitulo se compone al vuelo: existe con sufijo)
COLORES_DE_KODI = {"white", "black", "grey", "gray", "lightgrey", "red", "green", "blue", "yellow", "none", "blueviolet", "cyan", "magenta", "yellowgreen"}
mal = []


def codigo():
    for f in AQUI.rglob("*.py"):
        try:
            ast.parse(f.read_text(encoding="utf-8"), str(f))
        except SyntaxError as e:
            mal.append(f"{f.relative_to(RAIZ)}: {e}")
    for f in [*SKIN.rglob("*.xml"), *(AQUI / "plugin.video.nebulaflix").glob("*.xml"), *(AQUI / "repository.nebulaflix").glob("*.xml")]:
        try:
            xml.dom.minidom.parse(str(f))
        except Exception as e:  # noqa: BLE001
            mal.append(f"{f.relative_to(RAIZ)}: {e}")


def referencias():
    X = {f.name: re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.S) for f in (SKIN / "xml").glob("*.xml")}
    todo = "\n".join(X.values())
    hay = {k: set(re.findall(p, todo)) for k, p in (("include", r'<include name="([^"]+)"'), ("VAR", r'<variable name="([^"]+)"'), ("EXP", r'<expression name="([^"]+)"'))}
    letras = set(re.findall(r"<name>([^<]+)</name>", X["Font.xml"]))
    tiempos = set(re.findall(r"<name>(\w+)</name>", X["Timers.xml"]))
    colores = set(COLORES_DE_KODI)
    for f in (SKIN / "colors").glob("*.xml"):
        colores |= set(re.findall(r'<color name="([^"]+)"', f.read_text(encoding="utf-8")))
    dentro = (SKIN / "media" / "Textures.xbt").read_bytes()[:3000000].lower()
    ids = set(re.findall(r'\bid="(\d+)"', todo)) | set(re.findall(r'name="(?:id|list_id|header_id|group_id)" value="(\d+)"', todo))
    raro = defaultdict(set)
    for f, t in X.items():
        for a in re.findall(r'<include(?: condition="[^"]*")?>([^<$]+)</include>', t) + re.findall(r'<include[^>]* content="([^"$]+)"', t):
            if a.strip() not in hay["include"]:
                raro["include " + a].add(f)
        for clase, patron in (("VAR", r"\$(?:ESC)?VAR\[([^\],$]+)"), ("EXP", r"\$EXP\[([^\]$]+)\]")):
            for a in re.findall(patron, t):
                if a not in hay[clase]:
                    raro[f"{clase} {a}"].add(f)
        for a in re.findall(r"<font>([^<$]+)</font>", t):
            if a not in letras:
                raro["letra " + a].add(f)
        for a in re.findall(r"Timer(?:ElapsedSecs|IsRunning)\((\w+)\)", t):
            if a not in tiempos:
                raro["temporizador " + a].add(f)
        for a in re.findall(r"<(?:text|focused|disabled|selected|shadow)color>([^<$]+)<", t) + re.findall(r'colordiffuse="([^"$]+)"', t):
            if not re.fullmatch(r"[0-9A-Fa-f]{6,8}", a) and a not in colores:
                raro["color " + a].add(f)
        for a in (re.findall(r"<\w*texture\w*[^>]*>([^<$]+\.(?:png|jpg|gif))<", t) + re.findall(r'(?:diffuse|fallback|value)="([^"$]+\.(?:png|jpg))"', t)):
            if "://" not in a and not a.startswith("Default") and not (SKIN / "media" / a).exists() and a.lower().encode() + b"\0" not in dentro:
                raro["imagen " + a].add(f)
        if f.startswith(("script-nebulaflix", "Home", "VideoOSD", "DialogSelect", "DialogButtonMenu")):
            for orden, a in re.findall(r"<(onleft|onright|onup|ondown|onback)[^>]*>(\d+)<", t) + [("SetFocus", a) for a in re.findall(r"SetFocus\((\d+)", t)]:
                if a not in ids:
                    raro[f"destino {orden} {a}"].add(f)
    mal.extend(f"{k}  en {', '.join(sorted(v))}" for k, v in sorted(raro.items()) if k not in HEREDADO)


def privado():
    patrones = {"correo": r"[\w.+-]+@[\w-]+\.(?:com|es|net|org)\b", "ruta de un equipo": r"[A-Z]:\\Users\\|(?<!special:/)/home/(?!addons)\w+/|/Users/\w+/",
                "clave en una dirección": r"api_?key=[A-Za-z0-9]{10,}"}
    for f in RAIZ.rglob("*"):
        if not f.is_file() or ".git" in f.relative_to(RAIZ).parts or f == Path(__file__).resolve():
            continue
        if f.name in ("clave.txt", "notas.sqlite", "personas.sqlite"):
            mal.append(f"{f.relative_to(RAIZ)}: esto no se publica")
        if f.name != "noto_license.txt" and f.suffix.lower() in (".py", ".xml", ".md", ".sh", ".txt", ".json", ".po"):
            t = f.read_text(encoding="utf-8", errors="ignore")
            mal.extend(f"{f.relative_to(RAIZ)}: {n}: {x}" for n, p in patrones.items() for x in set(re.findall(p, t)))


codigo()
referencias()
privado()
print("\n".join(mal) or "Todo bien.")
sys.exit(bool(mal))
