# -*- coding: utf-8 -*-
"""Genera el menú de la skin con el propio Skin Shortcuts, fuera de Kodi, y lo deja dentro de la skin.

Así la skin funciona aunque Skin Shortcuts no esté instalado (como en LibreELEC sin él), y el menú es
exactamente el mismo que generaría Kodi (comprobado byte a byte con el que generó Kodi en el PC).
Kodi se simula con los módulos de kodi_simulado/.

Uso: python herramientas/menu.py <carpeta de la skin> <carpeta de script.skinshortcuts>
Requiere: pip install unidecode simpleeval   (las dos librerías que usa Skin Shortcuts)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

skin = Path(sys.argv[1]).resolve()
addon = Path(sys.argv[2]).resolve()
here = Path(__file__).resolve().parent
inc = skin / "xml" / "script-skinshortcuts-includes.xml"
before = inc.read_bytes() if inc.exists() else b""
with tempfile.TemporaryDirectory() as env:
    os.makedirs(os.path.join(env, "profile"))
    os.makedirs(os.path.join(env, "home"))
    code = (
        "import sys; sys.argv=['script.skinshortcuts','type=buildxml&mainmenuID=9000&group=mainmenu'];"
        "from skinshorcuts import skinshortcuts; skinshortcuts.Script().route();"
        "import xbmc; print('ok' if 'ReloadSkin()' in xbmc.BUILTINS else 'FALLO')"
    )
    r = subprocess.run(
        [sys.executable, "-c", code], cwd=addon, capture_output=True, text=True,
        env=dict(os.environ, SS_SKIN=str(skin), SS_ENV=env, SS_ADDON=str(addon),
                 PYTHONPATH=os.pathsep.join([str(here / "kodi_simulado"), str(addon / "resources" / "lib")])),
    )
out = (r.stdout + r.stderr).strip()
assert r.returncode == 0 and out.endswith("ok"), out[-2000:]
assert inc.read_bytes() != before and inc.stat().st_size > 50000, "el menú no se ha generado"
print("menú generado con Skin Shortcuts:", inc.stat().st_size, "bytes")
