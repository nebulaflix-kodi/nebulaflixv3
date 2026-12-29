# -*- coding: utf-8 -*-
"""Ajustes propios, sacados de una Estuary Palantir ya personalizada.

- Menú de apagado reducido: Apagar, Suspender, Hibernar y Reiniciar (cada uno solo si el equipo lo admite).
  Se quitan Salir, el temporizador de apagado, cambiar de perfil, modo maestro, prevenir apagado en reposo,
  reiniciar a eMMC/NAND y reiniciar Kodi.
- 35 títulos por fila por defecto (antes 15). Se puede cambiar en los ajustes de la skin.
- La música no entra en los Destacados de Inicio salvo que se active en los ajustes de la skin.

Uso: python pal2neb_personal.py <carpeta de la skin>   (después de pal2neb_final.py)
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])

POWER = """<content>
	<item>
		<label>$LOCALIZE[13016]</label>
		<onclick>Powerdown()</onclick>
		<visible>System.CanPowerDown</visible>
	</item>
	<item>
		<label>$LOCALIZE[13011]</label>
		<onclick>Suspend()</onclick>
		<visible>System.CanSuspend</visible>
	</item>
	<item>
		<label>$LOCALIZE[13013]</label>
		<onclick>Reset()</onclick>
		<visible>System.CanReboot</visible>
	</item>
</content>"""


def edit(rel, fn):
    p = ROOT / rel
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    new = fn(raw.replace("\r\n", "\n"))
    assert new != raw.replace("\r\n", "\n"), f"sin cambios en {rel}"
    p.write_bytes(new.replace("\n", nl).encode("utf-8"))


def power(s):
    assert s.count("<content>") == 1
    block = "\n".join("\t\t\t\t" + line for line in POWER.split("\n"))
    return re.sub(r"[ \t]*<content>.*?</content>", lambda m: block, s, count=1, flags=re.S)


edit("xml/DialogButtonMenu.xml", power)
edit("xml/Variables.xml", lambda s: s.replace(
    "$INFO[Skin.String(NumWidgetsItems)]</value>\n\t\t<value>15</value>",
    "$INFO[Skin.String(NumWidgetsItems)]</value>\n\t\t<value>35</value>", 1))
edit("xml/SkinSettings.xml", lambda s: s.replace(
    "<selected>!Skin.HasSetting(HideSpotLightPelis_Musica)</selected>\n"
    "\t\t\t\t\t\t\t\t\t\t\t<onclick>Skin.ToggleSetting(HideSpotLightPelis_Musica)</onclick>",
    "<selected>Skin.HasSetting(ShowSpotLightPelis_Musica)</selected>\n"
    "\t\t\t\t\t\t\t\t\t\t\t<onclick>Skin.ToggleSetting(ShowSpotLightPelis_Musica)</onclick>", 1))
print("personal ok")
