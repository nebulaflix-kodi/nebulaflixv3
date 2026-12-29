# -*- coding: utf-8 -*-
"""Limpieza final: quita de la skin lo que se comprueba que no usa nada.

- Código comentado dentro de los XML (se quedan los comentarios que explican algo).
- <include> y <variable> que no se nombran en ningún sitio, y las definiciones repetidas que Kodi ignora
  (de dos con el mismo nombre se queda con la primera).
- Texturas sueltas y fuentes que no se nombran en ningún XML ni script.

No toca nada que se nombre de forma indirecta: las carpetas de las que se elige la imagen por un dato
(«widget/$INFO[…].png», los números del Top 10; se detectan solas), lo que usa Skin Shortcuts (nb*, skinshortcuts-*) ni los temas de color.

Uso: python pal2neb_limpieza.py <carpeta de la skin>   (el último paso, después de pal2neb_genmenu.py)
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
XML = ROOT / "xml"

# --- includes en el orden en que los carga Kodi, para saber cuál de dos repetidos es el que vale
orden = [XML / m for m in re.findall(r'<include file="([^"]+)"', (XML / "Includes.xml").read_text(encoding="utf-8"))]
orden = [p for p in orden if p.exists()] + [XML / "Includes.xml"]


def leer(p):
    return p.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


txt = {p: leer(p) for p in sorted(XML.glob("*.xml"))}
antes = sum(map(len, txt.values()))

# --- 1. código comentado
for p, s in txt.items():
    s = re.sub(r"[ \t]*<!--(?:(?!-->).)*?<(?:(?!-->).)*?-->[ \t]*(\n?)", lambda m: "" if m.group(1) else m.group(1), s, flags=re.S)
    txt[p] = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", s)

# --- huecos del menú generado: una sección con menos de 16 filas no tiene copia que leer en las que faltan
menu = XML / "script-skinshortcuts-includes.xml"
txt[menu], huecos = re.subn(r'(<variable name="nbF\d+">\s*)<value condition="[^"]*" />\s*<value condition="[^"]*">[^<]*</value>', r"\1<value />", txt[menu])

# --- 2. definiciones repetidas y sin usar
otros = "\n".join(p.read_text(encoding="utf-8", errors="replace") for d in ("shortcuts", "scripts", "resources/filas")
                  for p in (ROOT / d).rglob("*") if p.suffix in (".xml", ".py"))


def bloque(tipo, nombre):
    return re.compile(rf'[ \t]*<{tipo}\s+name="{re.escape(nombre)}"[^>]*>(?:(?!<{tipo}\s+name=).)*?\n[ \t]*</{tipo}>[ \t]*\n', re.S)


quitados = []
vistos = set()
for p in orden:
    for tipo, nombre in re.findall(r'<(include|variable)\s+name="([^"]+)"', txt[p]):
        if (tipo, nombre) in vistos:
            ms = list(bloque(tipo, nombre).finditer(txt[p]))
            if ms:
                m = ms[-1]
                txt[p] = txt[p][:m.start()] + txt[p][m.end():]
                quitados.append(f"{nombre} (repetido)")
        vistos.add((tipo, nombre))

while True:
    todo = "\n".join(txt.values()) + otros
    ronda = 0
    for p in orden:
        for tipo, nombre in re.findall(r'<(include|variable)\s+name="([^"]+)"', txt[p]):
            if nombre.startswith(("nb", "skinshortcuts")):
                continue
            if tipo == "variable":
                usado = re.search(rf"VAR\[{re.escape(nombre)}[\],]", todo, re.I) or re.search(r"VAR\[" + re.escape(nombre)[:12] + r"[^\]]*\$PARAM", todo, re.I)
            else:
                usado = re.search(rf'content="{re.escape(nombre)}"|>\s*{re.escape(nombre)}\s*</include>', todo, re.I)
            if usado:
                continue
            m = bloque(tipo, nombre).search(txt[p])
            # un include puede contener otros: solo se quita si el bloque queda bien cerrado
            if m and len(re.findall(rf"<{tipo}[ >](?![^>]*/>)", m.group(0))) == m.group(0).count(f"</{tipo}>"):
                txt[p] = txt[p][:m.start()] + txt[p][m.end():]
                quitados.append(nombre)
                ronda += 1
    if not ronda:
        break
for p, s in txt.items():
    p.write_text(s, encoding="utf-8")

# --- 3. texturas y fuentes
todo = ("\n".join(txt.values()) + otros + "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (ROOT / "colors").glob("*.xml"))
        + (ROOT / "addon.xml").read_text(encoding="utf-8")).lower().replace("\\", "/")
# carpetas de las que se elige la imagen por un dato, y la de iconos que se ofrecen al personalizar el menú
vivas = {d.rstrip("/") for d in re.findall(r'nebulaflix/((?:[\w]+/)+)\$', todo)} | {"iconsmenu", "sel/nebulaflix/iconsmenu"}
assert {"widget", "widget/spot", "mpaa", "iconsvideoaudio", "iconsidioma", "background"} <= vivas, vivas
kb = n = 0
for p in sorted((ROOT / "media" / "NebulaFlix").rglob("*")):
    rel = p.relative_to(ROOT / "media").as_posix()
    if p.is_file() and rel.lower() not in todo:
        carpeta = "/".join(rel.lower().split("/")[1:-1])
        if carpeta in vivas and (carpeta != "background" or re.search(rf">{re.escape(p.name.lower())}<", todo)):
            continue  # en background/ el nombre sale de una variable: vale si alguna lo da
        kb += p.stat().st_size // 1024
        n += 1
        p.unlink()
for p in (ROOT / "fonts").glob("*.ttf"):
    if p.name.lower() not in todo:
        kb += p.stat().st_size // 1024
        n += 1
        p.unlink()
for d in sorted((ROOT / "media").rglob("*"), reverse=True):
    if d.is_dir() and not any(d.iterdir()):
        d.rmdir()
print(f"limpieza: XML de {antes // 1024} a {sum(map(len, txt.values())) // 1024} KB; {len(quitados)} definiciones y {n} archivos ({kb} KB) fuera")
print("  " + ", ".join(quitados))
