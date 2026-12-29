# -*- coding: utf-8 -*-
"""Monta NebulaFlix a partir de esta carpeta. Solo necesita Python 3.

  python fuente/publicar.py                 prepara lo público en la raíz: zips/, addons.xml y addons.xml.md5
  python fuente/publicar.py --privado SALIDA [--clave clave.txt] [--datos CARPETA]
                                            hace SALIDA/NebulaFlix-<versión>.zip para instalar a mano, con la clave de MDBList y
                                            los datos ya preparados (notas.sqlite, personas.sqlite). Ese zip NUNCA se publica.

La skin lleva dentro el complemento y el repositorio (resources/filas/), y al arrancar los instala (scripts/filas.py).
"""
import argparse
import hashlib
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
SKIN, FILAS, REPO = "skin.nebulaflix", "plugin.video.nebulaflix", "repository.nebulaflix"
PRIVADO = ("clave.txt", "notas.sqlite", "personas.sqlite")


def version(carpeta):
    return re.search(r'<addon [^>]*?version="([^"]+)"', (carpeta / "addon.xml").read_text(encoding="utf-8"))[1]


def comprobar():
    """La skin instala el complemento si su versión no es la que pone en Home.xml: tienen que coincidir."""
    quiere = re.search(r"System\.AddonVersion\(plugin\.video\.nebulaflix\),([\d.]+)\)", (AQUI / SKIN / "xml" / "Home.xml").read_text(encoding="utf-8"))[1]
    if quiere != version(AQUI / FILAS):
        sys.exit(f"Home.xml espera Filas {quiere} y su addon.xml dice {version(AQUI / FILAS)}: ponlas iguales.")
    for carpeta in (SKIN, FILAS, REPO):
        for nombre in PRIVADO:
            if list((AQUI / carpeta).rglob(nombre)):
                sys.exit(f"Hay un {nombre} en {carpeta}: eso no puede estar en el repositorio.")


def montar(destino):
    """La skin completa, con el complemento y el repositorio dentro."""
    skin = destino / SKIN
    sin = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(AQUI / SKIN, skin, ignore=sin)
    for x in (FILAS, REPO):
        shutil.copytree(AQUI / x, skin / "resources" / "filas" / x, ignore=sin)
    return skin


def comprimir(carpeta, archivo):
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archivo, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(carpeta.rglob("*")):
            if f.is_file():
                z.write(f, f"{carpeta.name}/{f.relative_to(carpeta).as_posix()}")


def publico(skin):
    trozos = []
    shutil.rmtree(RAIZ / "zips", ignore_errors=True)  # solo la última versión: las anteriores quedan en el historial
    for carpeta in (skin, skin / "resources" / "filas" / REPO):
        sitio = RAIZ / "zips" / carpeta.name
        archivo = sitio / f"{carpeta.name}-{version(carpeta)}.zip"
        comprimir(carpeta, archivo)
        archivo.with_name(archivo.name + ".sha256").write_text(hashlib.sha256(archivo.read_bytes()).hexdigest() + "\n")
        xml = (carpeta / "addon.xml").read_text(encoding="utf-8")
        for imagen in re.findall(r"<(?:icon|fanart|screenshot)>([^<]+)</", xml):
            if (carpeta / imagen).exists():
                (sitio / imagen).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(carpeta / imagen, sitio / imagen)
        trozos.append(re.sub(r"<\?xml[^>]*\?>\s*", "", xml).strip())
        print(archivo.relative_to(RAIZ))
    texto = '<?xml version="1.0" encoding="UTF-8"?>\n<addons>\n' + "\n".join(trozos) + "\n</addons>\n"
    (RAIZ / "addons.xml").write_text(texto, encoding="utf-8", newline="\n")
    (RAIZ / "addons.xml.md5").write_text(hashlib.md5(texto.encode()).hexdigest())


def privado(skin, salida, clave, datos):
    dentro = skin / "resources" / "filas" / FILAS / "resources"
    if clave:
        (dentro / "clave.txt").write_text("".join(Path(clave).read_text(encoding="utf-8-sig").split()))
    for nombre in PRIVADO[1:]:
        if datos and (Path(datos) / nombre).exists():
            shutil.copy(Path(datos) / nombre, dentro / nombre)
    archivo = Path(salida).resolve() / f"NebulaFlix-{version(skin)}.zip"
    if RAIZ in archivo.parents:
        sys.exit("El zip privado no puede quedar dentro del repositorio.")
    comprimir(skin, archivo)
    print(archivo)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--privado", metavar="SALIDA")
    p.add_argument("--clave")
    p.add_argument("--datos")
    a = p.parse_args()
    comprobar()
    with tempfile.TemporaryDirectory() as t:
        montada = montar(Path(t))
        privado(montada, a.privado, a.clave, a.datos) if a.privado else publico(montada)
