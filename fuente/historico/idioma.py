# -*- coding: utf-8 -*-
"""Primera vez que se usa NebulaFlix en un equipo: audio en español y subtítulos solo forzados.

Kodi elige solo la pista de audio en español cuando un archivo trae varias (Español + Inglés...).
Las opciones se piden a Kodi en lugar de escribirlas a mano, para que funcione en cualquier equipo
y en cualquier idioma de la interfaz. Se hace una sola vez: si luego lo cambias en Ajustes →
Reproductor → Idioma, NebulaFlix no lo vuelve a tocar.
"""
import json

import xbmc

DONE = "NebulaFlixIdiomaConfigurado"


def rpc(method, params):
    return json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})))


def options(setting_id):
    res = rpc("Settings.GetSettings", {"level": "expert"})  # sin filtro: no depende de dónde lo ponga cada versión
    for s in (res.get("result") or {}).get("settings") or []:
        if s.get("id") == setting_id:
            return [(str(o.get("value")), str(o.get("label") or "")) for o in s.get("options") or []]
    return []


def pick_spanish(opts):
    """La opción de castellano: primero la de España, luego «Spanish» a secas."""
    for value, label in opts:
        if value.lower() in ("spanish", "spanish (spain)", "español", "español (españa)"):
            return value
    for value, label in opts:
        if "spanish" in value.lower() or "español" in label.lower() or "castellano" in label.lower():
            if "mexic" not in value.lower() and "argent" not in value.lower():
                return value
    return None


def main():
    if xbmc.getCondVisibility(f"Skin.HasSetting({DONE})"):
        return
    audio = pick_spanish(options("locale.audiolanguage"))
    if audio:
        rpc("Settings.SetSettingValue", {"setting": "locale.audiolanguage", "value": audio})
    else:  # sin opción de español: el idioma de la interfaz
        rpc("Settings.SetSettingValue", {"setting": "locale.audiolanguage", "value": "default"})
    subs = [v for v, _ in options("locale.subtitlelanguage")]
    if "forced_only" in subs:
        rpc("Settings.SetSettingValue", {"setting": "locale.subtitlelanguage", "value": "forced_only"})
    xbmc.executebuiltin(f"Skin.SetBool({DONE})")
    xbmc.log(f"[skin.nebulaflix] idioma de audio preferido: {audio or 'el de la interfaz'}", xbmc.LOGINFO)


if __name__ == "__main__":
    main()
