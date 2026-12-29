# -*- coding: utf-8 -*-
"""Instala o actualiza «NebulaFlix · Filas», que viaja dentro de la skin.

Se ejecuta al cargar el Inicio, una vez por sesión de Kodi y por versión de la skin. Si el complemento no está instalado,
está desactivado o es más viejo que el que trae la skin, lo copia a la carpeta de complementos,
lo activa y hace que las filas del Inicio se vuelvan a cargar.
Con «origen» solo repone de qué repositorio viene la skin: se lo pide el servicio cuando ve que falta.
"""
import glob
import json
import os
import shutil
import sqlite3
import sys
import time
import xml.etree.ElementTree as ET

import xbmc
import xbmcgui
import xbmcvfs

ADDON_ID = "plugin.video.nebulaflix"
SRC = xbmcvfs.translatePath(f"special://skin/resources/filas/{ADDON_ID}")
DST = xbmcvfs.translatePath(f"special://home/addons/{ADDON_ID}")
REPO_ID = "repository.nebulaflix"  # de donde Kodi saca las versiones nuevas de la skin
DONE_PROP = "NebulaFlix.FilasRevisado"
SERVICIO_PROP = "NebulaFlix.Codigo"  # versión del servicio que está en marcha (lo primero que hace al arrancar)


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"[skin.nebulaflix] {msg}", level)


def version(folder):
    try:
        v = ET.parse(os.path.join(folder, "addon.xml")).getroot().get("version", "0")
        return tuple(int(x) for x in v.split(".") if x.isdigit())
    except Exception:  # noqa: BLE001 - sin addon.xml legible cuenta como no instalado
        return ()


def rpc(method, params):
    raw = xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}))
    return json.loads(raw)


def copiar(src, dst):
    """addon.xml, lo último: si se va la luz a medias, la próxima vez se ve que falta y se copia otra vez."""
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=lambda carpeta, nombres: ["addon.xml"] if carpeta == src else [])
    shutil.copy2(os.path.join(src, "addon.xml"), os.path.join(dst, "addon.xml"))


def enabled(addon=ADDON_ID):
    res = rpc("Addons.GetAddonDetails", {"addonid": addon, "properties": ["enabled"]})
    return bool(res.get("result", {}).get("addon", {}).get("enabled"))


def poner_origen():
    """A lo que se instala con un zip, Kodi no le busca actualizaciones: solo a lo que sabe de qué repositorio viene. Se le
    apunta en su lista de complementos, y solo a los nuestros. Devuelve si ha cambiado algo."""
    bases = glob.glob(xbmcvfs.translatePath("special://database/") + "Addons*.db")
    if not bases:
        return False
    try:
        con = sqlite3.connect(max(bases, key=os.path.getmtime), timeout=10)
        try:
            n = con.execute("UPDATE installed SET origin = ? WHERE addonID IN ('skin.nebulaflix', ?) AND origin != ?", (REPO_ID, REPO_ID, REPO_ID)).rowcount
            con.execute("DELETE FROM update_rules WHERE addonID = 'skin.nebulaflix'")  # «no actualizar», si lo puso el zip
            con.commit()
            return n > 0
        finally:
            con.close()
    except sqlite3.Error as exc:  # se queda sin actualizarse sola, nada más
        log(f"No se ha podido apuntar el origen: {exc}", xbmc.LOGWARNING)
        return False


def repositorio():
    src, dst = SRC.replace(ADDON_ID, REPO_ID), DST.replace(ADDON_ID, REPO_ID)
    if not os.path.isdir(src):
        return
    nuevo = version(dst) < version(src)
    if nuevo:
        copiar(src, dst)
        xbmc.executebuiltin("UpdateLocalAddons", True)
        xbmc.sleep(1500)
    if not enabled(REPO_ID):
        rpc("Addons.SetAddonEnabled", {"addonid": REPO_ID, "enabled": True})
        xbmc.sleep(500)
    if poner_origen() or nuevo:
        xbmc.executebuiltin("UpdateLocalAddons", True)  # que Kodi lo vuelva a leer


def main():
    home = xbmcgui.Window(10000)
    if not os.path.isdir(SRC):
        return
    have, bundled = version(DST), version(SRC)
    # una vez por sesión y por versión: si la skin se actualiza sin reiniciar Kodi, se vuelve a revisar
    stamp = ".".join(map(str, bundled))
    if home.getProperty(DONE_PROP) == stamp:
        return
    home.setProperty(DONE_PROP, stamp)
    changed = False
    if have < bundled:
        log(f"Instalando {ADDON_ID} {'.'.join(map(str, bundled))} (había {'.'.join(map(str, have)) or 'nada'})")
        copiar(SRC, DST)
        xbmc.executebuiltin("UpdateLocalAddons", True)
        xbmc.sleep(1500)
        changed = True
    if not enabled():
        rpc("Addons.SetAddonEnabled", {"addonid": ADDON_ID, "enabled": True})
        xbmc.sleep(500)
        changed = True
        if not enabled():
            log(f"No se ha podido activar {ADDON_ID}; ¿está instalado Nebula?", xbmc.LOGWARNING)
    if changed and home.getProperty(SERVICIO_PROP) != stamp:
        # Kodi deja en marcha el servicio de la versión anterior hasta que se reinicia: se desactiva y se activa
        xbmc.sleep(2500)
        if home.getProperty(SERVICIO_PROP) != stamp:
            for on in (False, True):
                rpc("Addons.SetAddonEnabled", {"addonid": ADDON_ID, "enabled": on})
                xbmc.sleep(400)
    if changed:
        # todas las filas se vuelven a pedir con la versión nueva (de la caché, sin preguntar a Nebula);
        # otra vez unos segundos después, cuando ya ha arrancado el servicio nuevo
        for wait in (0, 6000):
            xbmc.sleep(wait)
            stamp = str(int(time.time()))
            home.setProperty("NebulaFlix.Reload", stamp)
            home.setProperty("NebulaFlix.Catalogo", stamp)
    repositorio()
    # si la skin se ha actualizado sola con el Inicio delante, Kodi la recarga y se queda sin foco
    if xbmc.getCondVisibility("Window.IsActive(home) + String.IsEmpty(System.CurrentControlID)"):
        xbmc.executebuiltin("SetFocus(9000)")


if __name__ == "__main__":
    if "origen" in sys.argv[1:]:
        if poner_origen():
            xbmc.executebuiltin("UpdateLocalAddons", True)
    else:
        main()
