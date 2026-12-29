# -*- coding: utf-8 -*-
"""Pulido final: rendimiento del menú de Complementos, errores del registro de Kodi y carrusel.

- Complementos: antes cargaba a la vez las 8 listas (vídeo, música, juegos, programas, imágenes,
  TODOS los complementos de todos los repositorios y los instalados). Ahora cada lista se carga solo
  al ponerse encima de su categoría, y «Descargar» muestra los repositorios en lugar de todo su
  contenido (era lo que más tardaba).
- Quita la inclusión de script-skinshortcuts.xml en Includes.xml: es una ventana, no un archivo de
  includes, y Kodi daba un error al arrancar («Root element <includes> required»).
- Quita una animación sin condición de la vista NebulaFlix («Control has invalid animation type»).
- Carrusel (Descubre): avanza solo cada 8 segundos y entra solo si te quedas 4 segundos sobre él
  en el menú.
- Ajustes de la skin: «Destacados de Inicio» pasa a llamarse «Descubre (carrusel)».

Uso: python pal2neb_polish.py <carpeta de la skin>   (al final, después de pal2neb_filas.py)
"""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])


def edit(rel, pairs):
    p = ROOT / rel
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:70])
        s = s.replace(a, b)
    p.write_bytes(s.replace("\n", nl).encode("utf-8"))


# --- Complementos: carga bajo demanda
PANELS = {
    "video": "addons://sources/video/", "music": "addons://sources/audio/", "game": "addons://sources/game/",
    "addons": "addons://sources/executable/", "android": "androidapp://sources/apps/",
    "pictures": "addons://sources/image/", "download": "addons://repos/", "manage": "addons://user",
}
old = {
    "video": "addons://sources/video/", "music": "addons://sources/audio/", "game": "addons://sources/game/",
    "addons": "addons://sources/executable/", "android": "androidapp://sources/apps/",
    "pictures": "addons://sources/image/", "download": "addons://all/", "manage": "addons://user",
}
pairs = []
for pid, path in old.items():
    pairs.append((f'<param name="id" value="{pid}" />\n\t\t\t\t\t<param name="container_path" value="{path}" />',
                  f'<param name="id" value="{pid}" />\n\t\t\t\t\t<param name="container_path" value="$VAR[NebulaFlixAddonPanel_{pid}]" />'))
edit("xml/Custom_1100_AddonLauncher.xml", pairs)
var = ["\t<!-- Complementos: cada lista se carga solo al ponerse encima de su categoría -->"]
for pid, path in PANELS.items():
    var += [f'\t<variable name="NebulaFlixAddonPanel_{pid}">',
            f'\t\t<value condition="String.IsEqual(Container(9000).ListItem.Property(id),{pid})">{path}</value>',
            "\t</variable>"]
inc = ROOT / "xml" / "Includes_Nebula.xml"
s = inc.read_text(encoding="utf-8")
s = s.replace("</includes>", "\n".join(var) + "\n</includes>")
inc.write_text(s, encoding="utf-8")

# --- errores del registro de Kodi
edit("xml/Includes.xml", [('\t<include file="script-skinshortcuts.xml" />\n', "")])
edit("xml/View_504_NebulaFlix.xml",
     [('\t\t\t\t<animation effect="slide" start="0,0" end="0,-90" time="2000" >Conditional</animation>\n', "")])

# --- carrusel: más ágil y entra solo
edit("xml/Timers.xml", [
    ("Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(autoscroll_spotlight), 15)",
     "Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(autoscroll_spotlight), 8)"),
    ("</timers>", """    <timer>
        <name>entrar_carrusel</name>
        <description>Si te quedas sobre una sección de carrusel en el menú, el carrusel coge el foco y empieza a pasar solo</description>
        <start reset="true">Window.IsActive(home) + Control.HasFocus(9000) + String.IsEqual(Container(9000).ListItem.Property(widget),NebulaSpotlight) + System.IdleTime(4) + !System.HasActiveModalDialog</start>
        <stop>true</stop>
        <onstart>SetFocus(25000)</onstart>
    </timer>
</timers>"""),
])

# --- textos de ajustes
edit("xml/SkinSettings.xml", [("<label>\tDestacados de Inicio</label>", "<label>\tDescubre (carrusel)</label>")])
edit("xml/Variables.xml", [(">Activar/Desactivar Sección en Spotlight Random Nebula<",
                            ">Qué tipo de títulos entran en el carrusel de Descubre<")])
print("pulido ok")

# --- botón de apagado: solo abre el menú de apagado (en LibreELEC además salía de Kodi y parecía reiniciarse)
home = ROOT / "xml" / "Home.xml"
raw = home.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
txt = raw.replace("\r\n", "\n")
import re as _re
pat = _re.compile(r'<onclick condition="Skin\.HasSetting\(MenuApagadoAvanzado\) \| \[System\.Platform\.Linux \+ !System\.Platform\.Android\]">ActivateWindow\(shutdownmenu\)</onclick>\s*<onclick condition="!Skin\.HasSetting\(MenuApagadoAvanzado\) ">Quit\(\)</onclick>')
txt, n = pat.subn("<onclick>ActivateWindow(shutdownmenu)</onclick>", txt)
assert n == 2, n
home.write_bytes(txt.replace("\n", nl).encode("utf-8"))

# --- reproductor: el título en texto cuando no hay logo salía vacío (leía la lista, no lo que se reproduce)
edit("xml/View_504_NebulaFlix.xml", [
    ("<description>Titulo cuando no hay clearlogo</description>\n\t\t\t\t\t<label>$INFO[ListItem.Title]</label>",
     "<description>Titulo cuando no hay clearlogo</description>\n\t\t\t\t\t<label>$VAR[NebulaFlixTitulo$PARAM[objeto]]</label>"),
])
s2 = inc.read_text(encoding="utf-8")
s2 = s2.replace("</includes>", """\t<!-- Título en texto cuando no hay logo: de la lista o de lo que se está reproduciendo -->
\t<variable name="NebulaFlixTituloListItem">
\t\t<value>$INFO[ListItem.Title]</value>
\t</variable>
\t<variable name="NebulaFlixTituloPlayer">
\t\t<value condition="!String.IsEmpty(VideoPlayer.TVShowTitle)">$INFO[VideoPlayer.TVShowTitle]$INFO[VideoPlayer.Season, · ]$INFO[VideoPlayer.Episode,x]$INFO[VideoPlayer.Title, · ]</value>
\t\t<value>$INFO[VideoPlayer.Title]$INFO[VideoPlayer.Year, (,)]</value>
\t</variable>
\t<variable name="NebulaFlixTituloVideoPlayer">
\t\t<value condition="!String.IsEmpty(VideoPlayer.TVShowTitle)">$INFO[VideoPlayer.TVShowTitle]$INFO[VideoPlayer.Season, · ]$INFO[VideoPlayer.Episode,x]$INFO[VideoPlayer.Title, · ]</value>
\t\t<value>$INFO[VideoPlayer.Title]$INFO[VideoPlayer.Year, (,)]</value>
\t</variable>
</includes>""")
inc.write_text(s2, encoding="utf-8")

# --- fecha de cada capítulo (la de TMDB) junto a su duración
edit("xml/View_505_NebulaFlixSeasons.xml", [
    ("<label>$INFO[ListItem.Duration(mins)] min</label>",
     "<label>$INFO[ListItem.Duration(mins),, min]$INFO[ListItem.Property(NebulaFlix.FechaEp),  ·  ]</label>"),
])

# --- primera vez: audio en español y subtítulos solo forzados
import shutil as _sh
_sh.copy(Path(__file__).with_name("idioma.py"), ROOT / "scripts" / "idioma.py")
edit("xml/Home.xml", [
    ("<onload>RunScript(special://skin/scripts/filas.py)</onload>",
     "<onload>RunScript(special://skin/scripts/filas.py)</onload>\n"
     "\t<onload condition=\"!Skin.HasSetting(NebulaFlixIdiomaConfigurado)\">RunScript(special://skin/scripts/idioma.py)</onload>"),
])
print("apagado, reproductor, fechas e idioma ok")

# --- menú de apagado: «Salir de Kodi» solo en Windows (en LibreELEC salir es reiniciar Kodi)
edit("xml/DialogButtonMenu.xml", [
    ("\t\t\t\t\t\t<onclick>Reset()</onclick>\n\t\t\t\t\t\t<visible>System.CanReboot</visible>\n\t\t\t\t\t</item>",
     "\t\t\t\t\t\t<onclick>Reset()</onclick>\n\t\t\t\t\t\t<visible>System.CanReboot</visible>\n\t\t\t\t\t</item>\n"
     "\t\t\t\t\t<item>\n\t\t\t\t\t\t<label>Salir de Kodi</label>\n\t\t\t\t\t\t<onclick>Quit()</onclick>\n"
     "\t\t\t\t\t\t<visible>System.Platform.Windows</visible>\n\t\t\t\t\t</item>"),
])
print("menú de apagado ok")

# --- las series que se abren con NebulaFlix · Filas también cuentan como de Nebula (si no, la cabecera del Inicio salía en negro)
edit("xml/Includes.xml", [
    ("String.Contains(Window(home).Property(Control_HasFocusFP),plugin://plugin.video.nebula/?)",
     "String.Contains(Window(home).Property(Control_HasFocusFP),plugin://plugin.video.nebula)"),
])

# --- al empezar un vídeo, entre las dos líneas rojas sale lo que se está viendo
#     (antes solo salía «Calificación» con la edad recomendada, que Nebula no da, y quedaba vacío)
TITULO_INTRO = """\t\t\t\t<control type="label" description="Titulo">
\t\t\t\t\t<label>$VAR[NebulaFlixTituloPlayer]</label>
\t\t\t\t\t<height>60</height>
\t\t\t\t\t<width>auto</width>
\t\t\t\t\t<aligny>center</aligny>
\t\t\t\t\t<textcolor>white</textcolor>
\t\t\t\t\t<shadowcolor>sombra_texto</shadowcolor>
\t\t\t\t\t<font>font37_title</font>
\t\t\t\t\t<visible>Integer.IsGreater(Player.Time,7)</visible>
\t\t\t\t\t<animation type="VisibleChange">
\t\t\t\t\t<effect type="fade" start="0" end="100" time="500" tween="sine" easing="out" />
\t\t\t\t\t<effect type="slide" start="-320" end="0" time="400" tween="cubic" easing="out" />
\t\t\t\t</animation>
\t\t\t\t</control>

"""
edit("xml/Custom_1109_TopBarOverlay.xml", [
    ("<visible>!String.IsEmpty(VideoPlayer.Mpaa) + Integer.IsGreater(Player.Time,7) + Integer.IsLess(Player.Time,18)</visible>",
     "<visible>Integer.IsGreater(Player.Time,7) + Integer.IsLess(Player.Time,18)</visible>"),
    ("\t\t\t\t<control type=\"label\"> \t\n\t\t\t\t\t<label>Calificación</label>  \n\t\t\t\t\t<height>60</height>\n\t\t\t\t\t<width>auto</width>\n"
     "\t\t\t\t\t<aligny>center</aligny>\n\t\t\t\t\t<textcolor>amarillonebula</textcolor>\n\t\t\t\t\t<font>font37_title</font>\n"
     "\t\t\t\t\t<visible>Integer.IsGreater(Player.Time,7)</visible>",
     TITULO_INTRO +
     "\t\t\t\t<control type=\"label\"> \t\n\t\t\t\t\t<label>Calificación</label>  \n\t\t\t\t\t<height>60</height>\n\t\t\t\t\t<width>auto</width>\n"
     "\t\t\t\t\t<aligny>center</aligny>\n\t\t\t\t\t<textcolor>amarillonebula</textcolor>\n\t\t\t\t\t<font>font37_title</font>\n"
     "\t\t\t\t\t<visible>Integer.IsGreater(Player.Time,7) + !String.IsEmpty(VideoPlayer.Mpaa)</visible>"),
])
print("cabecera de series y título al empezar ok")

