# -*- coding: utf-8 -*-
"""Arranca Kodi N veces y mira si se cierra solo: python arranques.py 10"""
import sys

from comun import *  # noqa: F403

mal = []
for i in range(int(sys.argv[1])):
    kodi("stop")
    t = time.time()
    kodi("start")
    while time.time() - t < 26:
        time.sleep(.7)
        if subprocess.run(["pgrep", "kodi.bin"], capture_output=True).returncode:
            mal.append((i, round(time.time() - t, 1)))
            break
print(sys.argv[1], "arranques; cierres:", mal)
