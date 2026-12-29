# -*- coding: utf-8 -*-
"""Mete «NebulaFlix · Filas» dentro de la skin, para instalar todo con un solo zip.

La skin lleva una copia del complemento en resources/filas/ y, al cargar el Inicio, scripts/filas.py
lo instala, lo actualiza o lo activa si hace falta.

Uso: python pal2neb_filas.py <carpeta de la skin> <carpeta plugin.video.nebulaflix>
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
HELPER = Path(sys.argv[2])
assert (HELPER / "addon.xml").is_file(), HELPER

dst = ROOT / "resources" / "filas" / "plugin.video.nebulaflix"
shutil.copytree(HELPER, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
shutil.copytree(Path(__file__).with_name("repositorio"), ROOT / "resources" / "filas" / "repository.nebulaflix")
shutil.copy(Path(__file__).with_name("filas.py"), ROOT / "scripts" / "filas.py")
# el complemento lleva el mismo icono y fondo que la skin
for art in ("icon.png", "fanart.jpg"):
    shutil.copy(ROOT / "resources" / art, dst / art)
# imagen de «Más…» al final de las filas
(dst / "resources" / "media").mkdir(parents=True, exist_ok=True)
shutil.copy(ROOT / "media" / "NebulaFlix" / "mas.png", dst / "resources" / "media" / "mas.png")

home = ROOT / "xml" / "Home.xml"
raw = home.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
anchor = "<onload>SetProperty(CurrentSkin,skin.nebulaflix,home)</onload>"
assert raw.count(anchor) == 1
raw = raw.replace(anchor, anchor + nl + "\t<onload>RunScript(special://skin/scripts/filas.py)</onload>", 1)
home.write_bytes(raw.encode("utf-8"))
print("Filas dentro de la skin")
