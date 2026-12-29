# -*- coding: utf-8 -*-
"""python subir_version.py [carpeta fuente] : suma uno al último número de la versión de la skin y de Filas (también en Home.xml)."""
import re
import sys
from pathlib import Path

f = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent


def sube(archivo, patron):
    def mas(m):
        *antes, ultimo = m[2].split(".")
        return m[1] + ".".join([*antes, str(int(ultimo) + 1)])
    s = archivo.read_bytes().decode("utf-8")
    n, k = re.subn(patron, mas, s, count=1)
    assert k == 1, archivo
    archivo.write_bytes(n.encode("utf-8"))


sube(f / "skin.nebulaflix/addon.xml", r'(<addon [^>]*?version=")([\d.]+)')
sube(f / "plugin.video.nebulaflix/addon.xml", r'(<addon [^>]*?version=")([\d.]+)')
sube(f / "skin.nebulaflix/xml/Home.xml", r"(AddonVersion\(plugin\.video\.nebulaflix\),)([\d.]+)")
