"""Último paso: identidad del complemento, licencia, sin vídeo de introducción y copia de seguridad."""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])

s = (ROOT / "addon.xml").read_text(encoding="utf-8")
s = re.sub(r'<addon id="skin.nebulaflix" version="[^"]*" name="NebulaFlix" provider-name="[^"]*">',
           '<addon id="skin.nebulaflix" version="6.1.1" name="NebulaFlix" provider-name="NebulaFlix (basada en Estuary de phil65 y Team Kodi, adaptación de The Lords Of Flix)">', s)
s = re.sub(r'<summary lang="es_ES">.*?</summary>', '<summary lang="es_ES">Portada estilo Netflix para Nebula: secciones, destacados y filas ya configurados.</summary>', s)
s = re.sub(r'<summary lang="en_GB">.*?</summary>', '<summary lang="en_GB">Netflix-style home for Nebula: sections, highlights and rows ready to use.</summary>\n\t\t<description lang="es_ES">Skin basada en Estuary y adaptada por completo al complemento Nebula. Necesita NebulaFlix · Filas (plugin.video.nebulaflix) para las filas del Inicio.</description>', s)
(ROOT / "addon.xml").write_text(s, encoding="utf-8")

lic = ROOT / "LICENSE.txt"
lic.write_text("NebulaFlix (skin.nebulaflix) is an adaptation for the Nebula add-on of Estuary Palantir by The Lords Of Flix,\n"
               "which is in turn based on the original work of phil65 & Team Kodi. The same licenses apply.\n\n"
               + lic.read_text(encoding="utf-8"), encoding="utf-8")

# Sin vídeo de introducción: se quitan el vídeo, su reproducción al arrancar y los ajustes de la intro
p = ROOT / "xml" / "Timers.xml"
t = p.read_text(encoding="utf-8")
t, n = re.subn(r"\n[ \t]*<onstart condition=\"[^\"]*SinVideoIntro[^\"]*\">PlayMedia\([^<]*</onstart>", "", t)
assert n == 2
t, n = re.subn(r"\n[ \t]*<on(start|stop) condition=\"Skin.HasSetting\(VideoStartupMute\)[^\"]*\">Action\(Mute\)</on(start|stop)>", "", t)
assert n == 2
p.write_text(t, encoding="utf-8")
p = ROOT / "xml" / "SkinSettings.xml"
t = p.read_text(encoding="utf-8")
i = t.index("<onclick>Skin.ToggleSetting(VideoStartupMute)</onclick>")
a = t.rfind("\n", 0, t.rfind('<control type="radiobutton"', 0, i))
b = t.index("</control>", i) + len("</control>")
p.write_text(t[:a] + t[b:], encoding="utf-8")
p = ROOT / "scripts" / "first_run.py"
t = p.read_text(encoding="utf-8")
t = t.replace('''    if xbmcvfs.exists("special://profile/addon_data/skin.nebulaflix/video_especial.mp4"):
        xbmcgui.Window(12999).setProperty('video_exists', 'true')

''', "")
p.write_text(t, encoding="utf-8")
(ROOT / "extras" / "video.mp4").unlink()

# la copia de seguridad no guarda el catálogo de Nebula (se descarga solo)
p = ROOT / "scripts" / "backup.py"
p.write_text(p.read_text(encoding="utf-8").replace("fname in ['cache.db']", "fname in ['cache.db', 'catalog.sqlite']"), encoding="utf-8")

print("final ok")


# Colores por defecto: el tema rojo y negro de la propia skin, con el foco también en rojo
red = (ROOT / "colors" / "los colores del Mal #U00a1Rojo!.xml").read_text(encoding="utf-8")
red = red.replace('<color name="button_focus">ff808080</color>', '<color name="button_focus">ffe50914</color>')
red = red.replace('<color name="dialog_tint">FF1A2123</color>', '<color name="dialog_tint">FF181818</color>')
assert '<color name="button_focus">ffe50914</color>' in red
(ROOT / "colors" / "defaults.xml").write_text(red, encoding="utf-8")
print("colores por defecto: rojo")


# El menú ya generado lo escribe pal2neb_genmenu.py (con el propio Skin Shortcuts), al final del todo.


# Vistas dentro de Nebula: sus menús no declaran tipo de contenido (o declaran «videos»), mientras que
# Palantir3 los marcaba como «files». Sin esto ninguna vista se activa y la pantalla queda en negro.
import re as _re
inc = ROOT / "xml" / "Includes.xml"
raw = inc.read_bytes().decode("utf-8")
pat = r"Container\.Content\(files\)(\s*\+\s*\[?\s*String\.IsEqual\(Skin\.String\(VistaNebula\))"
new, n = _re.subn(pat, r"[Container.Content(files) | Container.Content() | Container.Content(videos) | Container.Content(sets)]\1", raw)
assert n == 4, n
inc.write_bytes(new.encode("utf-8"))
print("vistas de menús de Nebula:", n)


# Aviso en el Inicio si falta el complemento de las filas (sin él el Inicio queda en negro sin explicación)
home = ROOT / "xml" / "Home.xml"
raw = home.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
anchor = "<include>skinshortcuts-template-NebulaSpotlight</include>"
# la primera aparición es la activa (la segunda está comentada)
assert raw.index(anchor) < raw.index("<!-- <include>skinshortcuts-template-NebulaSpotlight")
aviso = anchor + """
			<control type="group" description="AvisoFaltaFilas">
				<visible>!System.HasAddon(plugin.video.nebulaflix)</visible>
				<left>560</left>
				<top>380</top>
				<width>1200</width>
				<height>320</height>
				<control type="label">
					<height>70</height>
					<font>font45_title</font>
					<textcolor>button_focus_flix</textcolor>
					<align>center</align>
					<label>Falta el complemento «NebulaFlix · Filas»</label>
				</control>
				<control type="textbox">
					<top>100</top>
					<height>200</height>
					<font>font27</font>
					<textcolor>white</textcolor>
					<align>center</align>
					<label>Las filas del Inicio salen de él. La skin lo instala sola al arrancar: reinicia Kodi. Si el aviso sigue, comprueba que Nebula está instalado y activado.</label>
				</control>
			</control>""".replace("\n", nl)
home.write_bytes(raw.replace(anchor, aviso, 1).encode("utf-8"))
print("aviso de falta de Filas")


# Ya no hay secciones Especiales ni Top 10: sus interruptores pasan a Sorpréndeme y Estrenos
for rel, pairs in {
    "xml/SkinSettings.xml": [("Mostrar sección Especiales", "Mostrar sección Sorpréndeme"),
                             ("OcultarWidgetEspeciales)", "OcultarWidgetSorprendeme)"),
                             ("Mostrar sección Top 10", "Mostrar sección Estrenos"),
                             ("OcultarWidgetTop10)", "OcultarWidgetEstrenos)")],
    "xml/Variables.xml": [("Mostrar u ocultar la sección Especiales del menú (sagas, 4K, décadas y Sorpréndeme de Nebula)",
                           "Mostrar u ocultar la sección Sorpréndeme del menú (títulos al azar de Nebula)"),
                          ("Mostrar u ocultar la sección Top 10 del menú (lo más visto de Nebula)",
                           "Mostrar u ocultar la sección Estrenos del menú (los Top 10 están en Inicio)")],
}.items():
    f = ROOT / rel
    raw = f.read_bytes().decode("utf-8")
    for x, y in pairs:
        assert x in raw, x
        raw = raw.replace(x, y)
    f.write_bytes(raw.encode("utf-8"))
print("interruptor de Sorpréndeme")
