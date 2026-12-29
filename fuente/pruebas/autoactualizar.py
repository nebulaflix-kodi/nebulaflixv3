# -*- coding: utf-8 -*-
"""La parte de autoactualizar.sh que mira a Kodi."""
from comun import *  # noqa: F403


def v():
    return tuple(labs("System.AddonVersion(skin.nebulaflix)", "System.AddonVersion(plugin.video.nebulaflix)", "Window(home).Property(NebulaFlix.Codigo)").values())


antes = x = v()
print(antes)
rpc("Settings.SetSettingValue", {"setting": "general.addonupdates", "value": 0})
ex("UpdateAddonRepos")
t = time.time()
while time.time() - t < 100 and any(a == b for a, b in zip(antes, x)):
    time.sleep(2)
    try:
        x = v()
    except Exception:
        pass
print(round(time.time() - t), "s", x)
time.sleep(10)
print(vent(), labs("System.CurrentControlID"))
