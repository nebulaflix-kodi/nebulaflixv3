# -*- coding: utf-8 -*-
"""Salvapantallas de NebulaFlix, pensado para teles OLED.

Lo arranca y lo para Kodi, con su propio tiempo de espera. Enseña fondos del catálogo oscurecidos, con un zoom muy lento;
el título y la hora cambian de esquina con cada imagen, así que nada se queda quieto en el mismo punto. Tras diez minutos,
negro (píxeles apagados) con un reloj tenue que va cambiando de sitio.
Los fondos son los de las filas ya preparadas: no pregunta nada a Nebula.
"""
import json
import os
import random
import time

import xbmc
import xbmcgui
import xbmcvfs

ID = "plugin.video.nebulaflix"
SKIN = "skin.nebulaflix"
XML = "script-nebulaflix-salvapantallas.xml"
CADA = 14          # segundos con cada imagen
A_NEGRO = 600      # a partir de aquí, solo el reloj
RELOJ_CADA = 25    # y cada cuánto se mueve
AJUSTE = "nbSalvapantallas"  # ajuste de la skin: el salvapantallas elegido en Kodi es este
DE_KODI = ("", "screensaver.xbmc.builtin.dim", "screensaver.xbmc.builtin.black")


def _rpc(metodo, **params):
    try:
        return json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params}))).get("result")
    except ValueError:
        return None


# ---------------------------------------------------------------- ponerlo y quitarlo (servicio y ajustes de la skin)
def elegido():
    return ((_rpc("Settings.GetSettingValue", setting="screensaver.mode") or {}).get("value") or "")


def poner(activo):
    """Lo elige en los ajustes de Kodi; con el vídeo en pausa también sale. Al quitarlo vuelve el de Kodi, que atenúa la pantalla."""
    bien = _rpc("Settings.SetSettingValue", setting="screensaver.mode", value=ID if activo else DE_KODI[1])
    _rpc("Settings.SetSettingValue", setting="screensaver.usedimonpause", value=not activo)
    reflejar()
    return bool(bien) and (elegido() == ID) == bool(activo)


def reflejar():
    xbmc.executebuiltin(f"Skin.SetBool({AJUSTE})" if elegido() == ID else f"Skin.Reset({AJUSTE})")


def estrenar(carpeta):
    """La primera vez se activa solo, si en Kodi está el que trae de serie. Si se ha elegido otro o se quita, se respeta."""
    if xbmc.getSkinDir() != SKIN:
        return
    marca = os.path.join(carpeta, "salvapantallas.txt")
    if not os.path.exists(marca) and (elegido() not in DE_KODI or poner(True)):
        with open(marca, "w", encoding="utf-8") as fh:
            fh.write("1")
    reflejar()


# ---------------------------------------------------------------- la ventana
def fondos():
    """[(imagen, título, datos)] de las filas preparadas, barajados y sin repetir."""
    import rapidas
    out = {}
    nombres = [n for n in os.listdir(rapidas.carpeta()) if n.startswith(("nb_list", "nb_estrenos")) and n.endswith(".fila")]
    random.shuffle(nombres)
    for n in nombres[:14]:
        for t in (rapidas.leer(rapidas.carpeta() + n) or ("", []))[1]:
            f = t["a"].get("fanart")
            if f and t["m"] in ("movie", "tvshow"):
                out[f] = (f, t["p"].get("nbt") or t["l"], t["p"].get("nbm", ""))
    lista = list(out.values())
    random.shuffle(lista)
    return lista[:80]


class Aviso(xbmc.Monitor):
    fin = False

    def onScreensaverDeactivated(self):
        self.fin = True


class Ventana(xbmcgui.WindowXMLDialog):
    pass


def hora():
    return time.strftime("%H:%M")


def en_negro(mon):
    """Con otra skin, que no tiene la ventana: pantalla negra y ya está."""
    v = xbmcgui.WindowDialog()
    v.addControl(xbmcgui.ControlImage(0, 0, v.getWidth(), v.getHeight(), xbmcvfs.translatePath(f"special://home/addons/{ID}/icon.png"), 0, "0xFF000000"))
    v.show()
    while not mon.fin and not mon.waitForAbort(.25):
        pass
    v.close()


def main():
    mon = Aviso()
    if xbmc.getSkinDir() != SKIN:
        return en_negro(mon)
    lista = fondos()
    v = Ventana(XML, xbmcvfs.translatePath("special://skin/"), "Default", "1080i")
    v.setProperty("hora", hora())
    v.show()
    empieza, turno, n, sitio = time.time(), 0.0, -1, 0
    try:
        while not mon.fin and not mon.waitForAbort(.2):
            ahora = time.time()
            if ahora < turno:
                continue
            negro = ahora - empieza >= A_NEGRO or not lista
            sitio = random.choice([s for s in range(1, 7 if negro else 5) if s != sitio])
            v.setProperty("hora", hora())
            if negro:
                v.setProperty("capa", "")
                v.setProperty("reloj", str(sitio))
                turno = ahora + RELOJ_CADA
                continue
            n += 1
            capa = "ab"[n % 2]
            img, titulo, datos = lista[n % len(lista)]
            for k, x in (("fondo", img), ("titulo", titulo), ("datos", datos), ("sitio", str(sitio))):
                v.setProperty(f"{capa}.{k}", x)
            v.setProperty("luego", lista[(n + 1) % len(lista)][0])  # la siguiente ya se va cargando
            if mon.waitForAbort(.4):
                break
            v.setProperty("capa", capa)
            turno = ahora + CADA
    finally:
        v.close()
        del v


if __name__ == "__main__":
    main()
