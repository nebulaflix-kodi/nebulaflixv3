# -*- coding: utf-8 -*-
"""Diseño nuevo (5.0): portada, cabecera, tarjetas, pantalla de series, búsqueda, ficha y reproductor.

Va después de pal2neb_rapida.py y antes de pal2neb_genmenu.py. Todo se suma al diseño anterior, que sigue
entero detrás del ajuste «Diseño clásico» (nbClasico). Las piezas están en v5/ (Includes_V5.xml y las ventanas).

Uso: python pal2neb_v5.py <carpeta de la skin>   (pip install pillow)
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
XML = ROOT / "xml"
V5 = Path(__file__).resolve().parent / "v5"


def lee(p):
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n")


def cambia(nombre, pares):
    p = XML / nombre
    s = lee(p)
    for a, b, n in pares:
        assert s.count(a) == n, (nombre, s.count(a), a[:100])
        s = s.replace(a, b)
    p.write_text(s, encoding="utf-8")


# ------------------------------------------------------------------ 1. piezas, tipografía e imágenes
for f in V5.glob("*.xml"):
    shutil.copy(f, XML / f.name)
for f in (V5 / "fuentes").iterdir():
    shutil.copy(f, ROOT / "fonts" / f.name)
subprocess.run([sys.executable, str(V5 / "ventanas.py"), str(XML)], check=True)
subprocess.run([sys.executable, str(V5 / "dibujos.py"), str(ROOT / "media" / "NebulaFlix" / "v5")], check=True)
s = lee(XML / "Includes.xml")
i = s.index("<include file=")
(XML / "Includes.xml").write_text(s[:i] + '<include file="Includes_V5.xml"/>\n\t' + s[i:], encoding="utf-8")

FUENTES = [("nb_portada", "Black", 84, .92), ("nb_titulo", "ExtraBold", 60, .95), ("nb_fila", "Bold", 32, 1), ("nb_boton", "Bold", 28, 1), ("nb_menu", "Bold", 28, 1),
           ("nb_capitulo", "Bold", 29, 1), ("nb_tarjeta", "Bold", 26, 1), ("nb_dato_fuerte", "Bold", 26, 1), ("nb_dato", "Medium", 26, 1),
           ("nb_texto", "Texto", 27, 1), ("nb_texto_menor", "Texto", 24, 1), ("nb_menor", "Medium", 23, 1),
           ("nb_antetitulo", "Black", 25, 1), ("nb_pastilla", "Bold", 19, 1), ("nb_top_a", "Black", 12, 1), ("nb_top_b", "Black", 19, 1),
           ("nb_tecla", "Bold", 30, 1), ("nb_buscar", "Bold", 44, 1)]
nuevas = "".join(f"""\t\t<font>
\t\t\t<name>{n}</name>
\t\t\t<filename>Figtree-{p}.ttf</filename>
\t\t\t<size>{t}</size>
\t\t\t<linespacing>{l}</linespacing>
\t\t</font>
""" for n, p, t, l in FUENTES)
s = lee(XML / "Font.xml")
assert s.count("\t</fontset>") == 2
(XML / "Font.xml").write_text(s.replace("\t</fontset>", nuevas + "\t</fontset>"), encoding="utf-8")

# ------------------------------------------------------------------ 2. Inicio: portada, cabecera y menú
cambia("Home.xml", [
    ('<control type="group" description="ContenedorSuperior">\n\t\t\t\t<visible>', '<control type="group" description="ContenedorSuperior">\n\t\t\t\t<visible>!$EXP[V5]</visible>\n\t\t\t\t<visible>', 1),
    ('\t\t\t<control type="group" description="ContenedorInferior">', '\t\t\t<include>V5_Portada</include>\n\t\t\t<include>V5_Cabecera</include>\n\t\t\t<control type="group" description="ContenedorInferior">', 1),
    ('<control type="group" description="Widgets">\n', '<control type="group" description="Widgets">\n'
     '\t\t\t\t\t<!-- con la portada delante, las filas bajan y solo asoman -->\n'
     '\t\t\t\t\t<animation effect="slide" end="0,262" time="300" tween="cubic" easing="out" condition="$EXP[EnPortada]">Conditional</animation>\n', 1),
    ('<texture >NebulaFlix/overlays/menubgdiff3.png</texture>', '<visible>!$EXP[HayPortada]</visible>\n\t\t\t\t\t\t<texture >NebulaFlix/overlays/menubgdiff3.png</texture>', 1),
    ('PersonalWidgetList)">22000</onright>', 'PersonalWidgetList) + $EXP[HayPortada]">28000</onright>\n\t\t\t\t\t\t<onright condition="!Skin.HasSetting(touchmode) + String.IsEqual(Container(9000).ListItem.Property(widget),PersonalWidgetList) + !$EXP[HayPortada]">22000</onright>', 1),
])
s = lee(XML / "Home.xml")
a = s.index("<!--NEBULA: bkg menu-->")
s = s[:a] + """<control type="image">
\t\t\t\t\t\t<description>velo del menú sobre la portada</description>
\t\t\t\t\t\t<include>animacionMenu</include>
\t\t\t\t\t\t<visible>$EXP[HayPortada]</visible>
\t\t\t\t\t\t<width>600</width>
\t\t\t\t\t\t<height>1080</height>
\t\t\t\t\t\t<texture>NebulaFlix/v5/velo_menu.png</texture>
\t\t\t\t\t</control>
\t\t\t\t\t""" + s[a:]
(XML / "Home.xml").write_text(s, encoding="utf-8")
# los temporizadores no entienden $EXP: la condición va entera
EN_PORTADA = ("[!Skin.HasSetting(nbClasico) + !Skin.HasSetting(nbSinPortada) + Skin.HasSetting(nbPortadas)"
              " + String.IsEqual(Container(9000).ListItem.Property(widget),PersonalWidgetList)"
              " + !String.IsEmpty(Container(28100).ListItemAbsolute(0).Property(nbi)) + !ControlGroup(22000).HasFocus()]")
# con la sinopsis larga, el título se queda hasta que se ha podido leer
TOCA = ("[" + " | ".join(f"[Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(portada),{n}) + String.IsEqual(Container(28100).ListItem.Property(nbu),{v})]"
                         for n, v in ((18, 2), (30, 3)))
        + " | [Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(portada),9) + String.IsEmpty(Container(28100).ListItem.Property(nbu))]]")
cambia("Timers.xml", [("</timers>", """    <timer>
        <name>foco_portada</name>
        <description>Al arrancar (y solo entonces: al volver de una serie o de un vídeo se queda donde estaba), el foco va a «Reproducir» del título destacado</description>
        <start reset="true">Window.IsActive(home) + $EXP[EnPortada] + String.IsEmpty(System.CurrentControlID) + String.IsEmpty(Window(home).Property(nbFoco))</start>
        <stop>true</stop>
        <onstart>SetFocus(28001)</onstart>
        <onstart>SetProperty(nbFoco,1,home)</onstart>
    </timer>
    <timer>
        <name>primera</name>
        <description>Apunta con qué sección se abre el Inicio, para que la próxima vez su portada se lea la primera</description>
        <start reset="true">Window.IsActive(home) + String.IsEmpty(Window(home).Property(nbPrimera)) + !String.IsEmpty(Container(9000).ListItem.Property(id))</start>
        <stop>true</stop>
        <onstart>Skin.SetString(nbPrimera,$INFO[Container(9000).ListItem.Property(id)])</onstart>
        <onstart>SetProperty(nbPrimera,1,home)</onstart>
    </timer>
    <timer>
        <name>portada</name>
        <description>Pasa al siguiente título destacado</description>
        <start reset="true">Window.IsActive(home) + $EXP[EnPortada] + !System.HasActiveModalDialog + !Skin.HasSetting(nbPortadaQuieta) + !Player.HasMedia</start>
        <reset>!System.IdleTime(1)</reset>
        <stop>!Window.IsActive(home) | !$EXP[EnPortada] | System.HasActiveModalDialog | Player.HasMedia | $TOCA</stop>
        <onstop condition="$TOCA + Window.IsActive(home) + $EXP[EnPortada]">Control.Move(28100,1)</onstop>
    </timer>
    <timer>
        <name>trailer_portada</name>
        <description>Con el tráiler automático activado, también en el título destacado. Tras un minuto sin tocar nada no empieza otro</description>
        <start reset="true">Window.IsActive(home) + $EXP[EnPortada] + !System.HasActiveModalDialog + !Player.HasMedia + [Control.HasFocus(28001) | Control.HasFocus(28002) | Control.HasFocus(28003)] + !String.IsEmpty(Container(28100).ListItem.Property(nbj)) + !System.IdleTime(60) + [$ESPERA]</start>
        <stop>!System.IdleTime(1) | !Window.IsActive(home) | [!Player.HasMedia + Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(trailer_portada),15)]</stop>
        <onstart>PlayMedia(plugin://plugin.video.nebulaflix/?do=avance&amp;$INFO[Container(28100).ListItem.Property(nbj)],1)</onstart>
        <onstart>SetProperty(videoInWindow,true,home)</onstart>
        <onstop>ClearProperty(videoInWindow,home)</onstop>
        <onstop condition="Window.IsActive(home) + Player.HasMedia">Stop</onstop>
    </timer>
</timers>""".replace("$ESPERA", " | ".join(f"[System.IdleTime({n}) + String.IsEqual(Skin.String(timerautotrailer),{n})]" for n in (5, 7, 10, 15, 20, 30))).replace("$TOCA", TOCA).replace("$EXP[EnPortada]", EN_PORTADA), 1)])

# Kodi rehace las filas sin orden propio cada vez que empieza un vídeo. Con un orden puesto no lo hace: «pista» vale lo
# mismo en todos los títulos, así que se quedan como vienen
plantilla = ROOT / "shortcuts" / "template.xml"
s = lee(plantilla)
for n in dict.fromkeys(re.findall(r'<property name="sortby(\d+)"', s)):  # la última línea es la que vale si no se ha elegido otra
    s = re.sub(rf'((?:[ \t]*<property name="sortby{n}"[^\n]*\n)+)', lambda m: m.group(1) + f'\t\t<property name="sortby{n}">track</property>\n', s)
plantilla.write_text(s, encoding="utf-8")
s = lee(XML / "Timers.xml")
k = s.index("<name>autotrailer</name>")
t = s[k:s.index("</timer>", k)]
n = t
for a, b in (("!String.IsEmpty(ListItem.Trailer)", "[!String.IsEmpty(ListItem.Trailer) | !String.IsEmpty(ListItem.Property(nbj))]"),
             ("[String.IsEqual(ListItem.DBTYPE,movie) | String.IsEqual(ListItem.DBTYPE,tvshow)]",
              "[String.IsEqual(ListItem.DBTYPE,movie) | String.IsEqual(ListItem.DBTYPE,tvshow) | !String.IsEmpty(ListItem.Property(nbj))]"),
             ("PlayMedia($ESCINFO[ListItem.Trailer],1)</onstart>", "PlayMedia($VAR[nbTrailer],1)</onstart>")):
    assert n.count(a) == 1, a
    n = n.replace(a, b)
(XML / "Timers.xml").write_text(s.replace(t, n), encoding="utf-8")

# ------------------------------------------------------------------ 3. filas: tarjetas nuevas
tpl = ROOT / "shortcuts" / "template.xml"
s = tpl.read_text(encoding="utf-8")
s, k = re.subn(r'(<control type="grouplist" id="22001">\s*<include>WidgetGroupListCommon</include>\n)', r'\1\t\t\t\t\t<onup condition="$EXP[HayPortada]">28000</onup>\n', s)
assert k >= 1
tpl.write_text(s, encoding="utf-8")

s = lee(XML / "Includes_Home.xml")
i = s.index('<include name="WidgetListPoster">')
j = s.index('<itemlayout width="290" height="400">', i)
PRIMERO = "Container($PARAM[list_id]).ListItemAbsolute(0).Property(nbe)"


def tarjeta(pieza, ancho, estilo):
    etiqueta = '''
							<include content="CategoryLabel">
								<param name="visible">Integer.IsEqual(ListItem.CurrentItem,1)</param>
								<param name="label">$PARAM[widget_header]</param>
								<param name="list_id" value="$PARAM[list_id]"/>
							</include>'''
    out = ""
    for tipo in ("itemlayout", "focusedlayout"):
        foco = tipo == "focusedlayout"
        botones = '\n\t\t\t\t\t\t<include content="botonFocusedLayoutVARs"><param name="list_id" value="$PARAM[list_id]"/> </include>' if foco else ""
        out += f'''<{tipo} width="{ancho}" height="400" condition="$EXP[V5] + String.IsEqual({PRIMERO},{estilo})">
						<control type="group">
							<left>-30</left>{etiqueta}
						</control>{botones}
						<control type="group">
							<top>30</top>
							<include content="{pieza}"><param name="foco" value="{'Control.HasFocus($PARAM[list_id])' if foco else 'false'}" /></include>
						</control>
					</{tipo}>
					'''
    return out


# el diseño normal solo cuando no toca uno de los nuevos: Kodi no vuelve a mirar las condiciones si el que usa siempre vale
NORMAL = f'condition="![$EXP[V5] + [String.IsEqual({PRIMERO},seguir) | String.IsEqual({PRIMERO},top)]]"'
for t in ("itemlayout", "focusedlayout"):
    k = s.index(f'<{t} width="290" height="400">', j)
    s = s[:k] + f'<{t} width="290" height="400" {NORMAL}>' + s[k + len(f'<{t} width="290" height="400">'):]
s = s[:j] + tarjeta("V5_Seguir", 530, "seguir") + tarjeta("V5_Top", 470, "top") + s[j:]
# mientras Kodi no sabe aún qué tarjeta toca, que no asome la de siempre
for _ in range(2):
    k = s.index('<include content="InfoWallMovieLayout">', j)
    s = s[:k] + '<include content="InfoWallMovieLayout" >' + s[k + len('<include content="InfoWallMovieLayout">'):]
    g = s.rindex('<control type="group">', 0, k)
    s = s[:g] + '<control type="group">\n\t\t\t\t\t\t\t<visible>String.IsEmpty(ListItem.Property(nbe)) | !$EXP[V5]</visible>' + s[g + len('<control type="group">'):]
# el marco solo en la fila que tiene el foco, y con la portada delante las filas no se apagan
k = s.index('<param name="focused" value="true" />', j)
s = s[:k] + '<param name="en" value="Control.HasFocus($PARAM[list_id])" />\n\t\t\t\t\t\t\t\t' + s[k:]
a = 'condition="!Control.HasFocus(9000) + Integer.IsGreater($PARAM[list_id],220000)'
assert a in s
s = s.replace(a, 'condition="!$EXP[EnPortada] + !Control.HasFocus(9000) + Integer.IsGreater($PARAM[list_id],220000)')
# el título va fuera de la lista, para que no se vaya con la primera carátula al moverse
fin = s.index('<include name="WidgetListPosterTOP10">')
trozo = s[i:fin]
trozo, k = re.subn(r'<include content="CategoryLabel">\s*(?:<!--.*?-->\s*)?<param name="visible">[^<]*</param>\s*<param name="label">\$PARAM\[widget_header\]</param>\s*<param name="list_id" value="\$PARAM\[list_id\]"/>\s*</include>', "", trozo)
assert k == 6, k
a = '<control type="list" id="$PARAM[list_id]">'
assert trozo.count(a) == 1
trozo = trozo.replace(a, '<include content="V5_TituloFila"><param name="list_id" value="$PARAM[list_id]" /><param name="titulo" value="$PARAM[widget_header]" /></include>\n\t\t\t\t' + a)
# diez puntos más entre filas y las carátulas diez más abajo, para que el título respire
assert trozo.count("<height>503</height>") == 1
trozo = trozo.replace("<height>503</height>", "<height>513</height>")
trozo = trozo.replace(a, a + '\n\t\t\t\t\t<animation effect="slide" end="0,10" time="0" condition="$EXP[V5]">Conditional</animation>')
a = "limit=\"$PARAM[limite]\">$PARAM[content_path]</content>\n\t\t\t\t</control>"
assert trozo.count(a) == 1
# y la flecha, encima de la lista: 85 de alto con separación -85 no ocupa sitio
s = s[:i] + trozo.replace(a, a + '\n\t\t\t\t<include content="V5_FlechaFila"><param name="list_id" value="$PARAM[list_id]" /></include>') + s[fin:]
# en Complementos, la carátula enfocada crece hacia abajo: hacia arriba tapaba el título de la fila
k = s.index('<include name="WidgetListSquare">')
g = s.index("</include>\n\n", k)
assert s[k:g].count('center="240,120"') == 2
s = s[:k] + s[k:g].replace('center="240,120"', 'center="240,0"').replace('"112"', '"108"') + s[g:]
# al pulsar una película o un capítulo: por NebulaFlix · Filas, que sigue donde se dejó (reanudar.py)
a = '<onclick condition="String.IsEqual(ListItem.Property(nbs),1)">'
assert a in s
s = s.replace(a, '<onclick condition="$EXP[V5] + String.StartsWith(ListItem.FileNameAndPath,plugin://plugin.video.nebula/?action=play)">RunPlugin(plugin://plugin.video.nebulaflix/?do=poner&amp;u=$INFO[ListItem.FileNameAndPath])</onclick>\n\t\t\t\t\t' + a)
# título de cada fila (con número propio: en una lista de grupos, un control sin número corta el paso arriba y abajo)
a = s.index('<control type="label" id="$PARAM[list_id]666">')
b = s.index("</control>", a) + len("</control>")
viejo = s[a:b]
nuevo = (viejo.replace("<font>font25_narrow</font>", "<font>nb_fila</font>").replace("<top>0</top>", "<top>-4</top>")
         .replace('$PARAM[list_id]666"', '$PARAM[list_id]667"').replace("<visible>$PARAM[visible]</visible>", "<visible>$PARAM[visible]</visible>\n\t\t\t\t<visible>$EXP[V5]</visible>"))
assert nuevo != viejo and "nb_fila" in nuevo
s = s[:a] + viejo.replace("<visible>$PARAM[visible]</visible>", "<visible>$PARAM[visible]</visible>\n\t\t\t\t<visible>!$EXP[V5]</visible>") + "\n\t\t\t" + nuevo + s[b:]
(XML / "Includes_Home.xml").write_text(s, encoding="utf-8")

# foco de las carátulas: marco blanco redondeado
s = lee(XML / "View_54_InfoWall.xml")
i = s.index('<include name="InfoWallMovieLayout">')
RE = re.compile(r'<visible>\$PARAM\[focused\]</visible>(\s*<include condition="\$PARAM\[focused\]">Animation_FocusTextureFade</include>\s*</control>)')
MARCO = """
			<control type="image">
				<left>28</left>
				<top>3</top>
				<width>266</width>
				<height>374</height>
				<texture border="20">NebulaFlix/v5/foco_poster.png</texture>
				<visible>$PARAM[focused] + $PARAM[en] + $EXP[V5]</visible>
			</control>"""
partes = re.split(r'(?=<include name="InfoWallMovieLayout">)', s)  # está dos veces; limpieza deja una
assert len(partes) > 1
for n in range(1, len(partes)):
    fin = partes[n].find('<include name="', 20)
    fin = len(partes[n]) if fin < 0 else fin
    cuerpo, k = RE.subn(lambda m: "<visible>$PARAM[focused] + !$EXP[V5]</visible>" + m.group(1) + MARCO, partes[n][:fin])  # hay copias comentadas
    assert k
    k = cuerpo.rindex("</definition>")
    x = cuerpo[:k] + "<include>V5_Novedad</include>\n\t\t" + cuerpo[k:] + partes[n][fin:]
    partes[n] = x.replace('<param name="focused">false</param>', '<param name="focused">false</param>\n\t\t<param name="en">true</param>', 1)
(XML / "View_54_InfoWall.xml").write_text("".join(partes), encoding="utf-8")

# ------------------------------------------------------------------ 4. pantalla de series
cambia("MyVideoNav.xml", [
    ("<views>50,504,", "<views>50,508,504,", 1),
    ("<include>View_504_NebulaFlix</include>", "<include>View_504_NebulaFlix</include>\n\t\t\t<include>View_508_Serie</include>", 1),
])
s = lee(XML / "Includes.xml")
for v in ("50", "51", "52", "53", "54", "55", "500", "501", "502", "504", "505", "506", "507"):
    a = s.index(f'<expression name="Vista{v}">') + len(f'<expression name="Vista{v}">')
    b = s.index("</expression>", a)
    s = s[:a] + "!$EXP[Vista508] + [" + s[a:b].strip() + "]" + s[b:]
(XML / "Includes.xml").write_text(s, encoding="utf-8")
cambia("Home.xml", [("<onload>SetProperty(CurrentSkin", "<onload>ClearProperty(nbSerie.pide,home)</onload>\n\t"
    '<onload condition="$EXP[V5] + !Skin.HasSetting(nbSinPortada) + Skin.HasSetting(nbPortadas) + String.IsEmpty(Window(home).Property(nbFoco))">SetFocus(28001)</onload>\n\t'
    "<onload>SetProperty(CurrentSkin", 1)])

# ------------------------------------------------------------------ iconos y letra de la barra lateral
from PIL import Image  # noqa: E402

MENU = ROOT / "media" / "NebulaFlix" / "iconsmenu"
# el macizo del seleccionado está en la misma ruta que el normal, pero dentro de «sel»: así vale $INFO[ListItem.Icon]
SEL = ROOT / "media" / "NebulaFlix" / "sel" / "NebulaFlix" / "iconsmenu"
SEL.mkdir(parents=True, exist_ok=True)
for nuevo, viejo in (("inicio", "home"), ("estrenos", "especial"), ("peliculas", "peliculas"), ("series", "series"), ("dibujos", "dibujos"),
                     ("anime", "anime"), ("documentales", "documentales"), ("4k", "4k"), ("sorprendeme", "sorprendeme"), ("descubre", "descubre"),
                     ("milista", "favoritos2"), ("complementos", "addons"), ("buscar", "buscar"), ("filtrar", "filtrar"), ("apagar", "apagar"), ("ajustes", "ajustes")):
    for origen, destino in ((V5 / "iconos", MENU), (V5 / "iconos" / "macizos", SEL)):
        with Image.open(origen / f"{nuevo}.png") as im:  # todos iguales: si uno no lo es, no sale
            assert im.size == (96, 96) and im.mode == "RGBA" and im.getpixel((0, 0))[3] == 0, nuevo
        shutil.copy(origen / f"{nuevo}.png", destino / f"{viejo}.png")
for otro in MENU.glob("*.png"):  # los demás que ofrece el gestor de menús no tienen versión maciza: la misma
    if not (SEL / otro.name).exists():
        shutil.copy(otro, SEL / otro.name)
s = lee(XML / "Home.xml")
for viejo, nuevo in (("icons/power.png", "NebulaFlix/iconsmenu/apagar.png"), ("icons/settings.png", "NebulaFlix/iconsmenu/ajustes.png")):
    assert s.count(f'value="{viejo}"') == 4
    s = s.replace(f'value="{viejo}"', f'value="{nuevo}"')
i = s.index('<control type="fixedlist" id="9000">')
j = s.index("<content>", i)
t = re.sub(r"<font>font\w+</font>", "<font>nb_menu</font>", s[i:j])
# en el seleccionado, el macizo encima del normal (si alguien pone un icono suyo en el menú, se ve el suyo)
t, k = re.subn(r'(<control type="image">\s*)<texture colordiffuse="IconsMenuFocus">\$INFO\[ListItem\.Icon\]</texture>(.*?</control>)',
               lambda m: m.group(0).replace("</control>", "<visible>!String.StartsWith(ListItem.Icon,NebulaFlix/iconsmenu/)</visible>\n</control>")
               + "\n" + m.group(1) + '<texture colordiffuse="IconsMenuFocus">NebulaFlix/sel/$INFO[ListItem.Icon]</texture>' + m.group(2), t, flags=re.S)
assert k >= 1, k
# y el blanco de debajo, fuera mientras el seleccionado es el macizo: se vería por los huecos
BLANCO = re.compile(r'(<control type="image">\s*<texture colordiffuse="FFFFFFFF">\$INFO\[ListItem\.Icon\]</texture>.*?)</control>', re.S)
t = re.sub(r"<focusedlayout.*?</focusedlayout>", lambda m: BLANCO.sub(
    r"\1<visible>!Control.HasFocus(9000) | !String.StartsWith(ListItem.Icon,NebulaFlix/iconsmenu/)</visible>\n</control>", m.group(0)), t, flags=re.S)
print("iconos macizos en", k, "sitios")
s = s[:i] + t + s[j:]
(XML / "Home.xml").write_text(s, encoding="utf-8")

# ------------------------------------------------------------------ 5. la lupa abre la búsqueda al momento
cambia("Home.xml", [("<onclick>ActivateWindow(1107)</onclick>", '<onclick condition="$EXP[V5]">RunPlugin(plugin://plugin.video.nebulaflix/?do=buscar)</onclick>\n'
                     '\t\t\t\t\t\t\t\t<onclick condition="!$EXP[V5]">ActivateWindow(1107)</onclick>', 2)])
# a su lado, filtrar la sección en la que se está; y debajo, el nombre del icono seleccionado
s = lee(XML / "Home.xml")
for id_, nuevo in (("6801", "6802"), ("68011", "68021")):
    a = s.index(f'<control type="button" id="{id_}">')
    b = s.index("</control>", a) + len("</control>")
    uno = s[a:b].replace(f'id="{id_}"', f'id="{nuevo}"').replace("iconsmenu/buscar.png", "iconsmenu/filtrar.png")
    uno = uno.replace('?do=buscar)', '?do=filtros&amp;seccion=$INFO[Container(9000).ListItem.Label])')
    uno = re.sub(r'\s*<onclick condition="!\$EXP\[V5\]">.*?</onclick>', "", uno).replace("</control>", "<visible>$EXP[V5]</visible>\n</control>")
    assert uno.count("do=filtros") == 1 and "1107" not in uno
    s = s[:b] + "\n" + uno + s[b:]
a = s.index('<control type="grouplist" id="700">')
g = s[a:s.index("<align>center</align>", a)]
assert "<itemgap>60</itemgap>" in g
s = s[:a] + g.replace("<itemgap>60</itemgap>", "<itemgap>44</itemgap>") + s[a + len(g):]
nombres = "".join(f'''
					<control type="label">
						<include>animacionMenu</include>
						<visible>$EXP[FocusMenu] + [{" | ".join(f"Control.HasFocus({i})" for i in ids)}]</visible>
						<left>10</left>
						<top>256</top>
						<width>360</width>
						<height>36</height>
						<align>center</align>
						<aligny>center</aligny>
						<font>nb_menor</font>
						<textcolor>FFB8B8BC</textcolor>
						<label>{n}</label>
					</control>''' for n, ids in (("Apagar", (804, 8041)), ("Ajustes", (802, 8021)), ("Buscar", (6801, 68011)), ("Filtrar", (6802, 68021))))
s = s[:a] + nombres.strip() + "\n\t\t\t\t\t" + s[a:]
(XML / "Home.xml").write_text(s, encoding="utf-8")
# ------------------------------------------------------------------ 6. reproductor
# lo de antes se queda para la tele en directo, la música y el diseño clásico; los botones son los mismos
s = lee(XML / "DialogSeekBar.xml")
a = '<control type="group">\n\t\t\t<animation effect="slide" start="0,200" end="0,0" time="300" tween="cubic" easing="out">VisibleChange</animation>'
assert s.count(a) == 1
s = s.replace(a, "<include>V5_Barra</include>\n\t\t" + a + "\n\t\t\t<visible>!$EXP[OSD5]</visible>")
a = "Skin.HasSetting(OscurecerPausado) + "
assert s.count(a) == 1
(XML / "DialogSeekBar.xml").write_text(s.replace(a, a + "!$EXP[OSD5] + "), encoding="utf-8")
s = lee(XML / "Custom_1109_TopBarOverlay.xml")
a = "<include>Animation_TopSlide</include>\n"
assert s.count(a) >= 2
s = s.replace(a, a + "\t\t\t<visible>!$EXP[OSD5]</visible>\n", 2).replace("<controls>\n", "<controls>\n\t\t<include>V5_Viendo</include>\n", 1)
(XML / "Custom_1109_TopBarOverlay.xml").write_text(s, encoding="utf-8")
s = lee(XML / "VideoOSD.xml")
BOLA = """<control type="slider">
					<description>por dónde va, en el diseño nuevo</description>
					<top>-11</top>
					<left>10%</left>
					<width>80%</width>
					<height>26</height>
					<texturesliderbar colordiffuse="00FFFFFF">NebulaFlix/v5/punto.png</texturesliderbar>
					<textureslidernib{0}>NebulaFlix/v5/punto.png</textureslidernib>
					<textureslidernibfocus colordiffuse="FFE50914">NebulaFlix/v5/punto.png</textureslidernibfocus>
					<info>Player.Progress</info>
					<onup>200</onup>
					<ondown>200</ondown>
					<action>seek</action>
					<visible>{1}Control.HasFocus(87) + $EXP[OSD5]</visible>
				</control>
				"""
k = s.index('<control type="slider"><!--icon barra izq principio barra sin focus-->')
s = s[:k] + BOLA.format("", "!") + BOLA.format(' colordiffuse="FFE50914"', "") + s[k:]
for f in ("!", ""):
    a = f"<visible>{f}Control.HasFocus(87) + !VideoPlayer.Content(LiveTV)</visible>"
    assert s.count(a) == 1
    s = s.replace(a, f"<visible>{f}Control.HasFocus(87) + !VideoPlayer.Content(LiveTV) + !$EXP[OSD5]</visible>")
(XML / "VideoOSD.xml").write_text(s, encoding="utf-8")
cambia("VideoOSD.xml", [
    ('<control type="grouplist" id="201">', '<control type="grouplist" id="201">\n\t\t\t\t\t<animation effect="slide" end="82,0" time="0" condition="$EXP[OSD5]">Conditional</animation>', 1),
    ('<control type="grouplist" id="202">', '<control type="grouplist" id="202">\n\t\t\t\t\t<animation effect="slide" end="-122,0" time="0" condition="$EXP[OSD5]">Conditional</animation>', 1),
])
# «Siguiente episodio», para no esperar a los créditos
cambia("VideoOSD.xml", [
    ('<control type="radiobutton" id="804">', """<control type="group" id="70050">
						<description>solo en los capítulos de Nebula que tienen otro detrás (lo dice el servicio: siguiente.py)</description>
						<width>340</width>
						<height>76</height>
						<visible>!String.IsEmpty(Window(home).Property(nbSiguiente))</visible>
						<control type="button" id="70049">
							<top>6</top>
							<width>330</width>
							<height>60</height>
							<label />
							<texturefocus border="12">NebulaFlix/v5/boton.png</texturefocus>
							<texturenofocus border="12" colordiffuse="8C6D6D6E">NebulaFlix/v5/boton.png</texturenofocus>
							<onleft condition="Control.IsVisible(607)">607</onleft>
							<onleft condition="!Control.IsVisible(607)">604</onleft>
							<onright condition="Control.IsVisible(70042)">70042</onright>
							<onright condition="!Control.IsVisible(70042)">70043</onright>
							<onup>87</onup>
							<ondown>noop</ondown>
							<onclick>SetProperty(nbPasar,1,home)</onclick>
							<onclick>Dialog.Close(videoosd)</onclick>
							<visible>!String.IsEmpty(Window(home).Property(nbSiguiente))</visible>
						</control>
						<control type="image">
							<left>22</left>
							<top>23</top>
							<width>26</width>
							<height>26</height>
							<texture colordiffuse="FF141414">NebulaFlix/v5/i_siguiente.png</texture>
							<visible>Control.HasFocus(70049)</visible>
						</control>
						<control type="label">
							<left>60</left>
							<top>6</top>
							<width>262</width>
							<height>60</height>
							<aligny>center</aligny>
							<font>nb_boton</font>
							<textcolor>FF141414</textcolor>
							<label>Siguiente episodio</label>
							<visible>Control.HasFocus(70049)</visible>
						</control>
						<control type="image">
							<left>22</left>
							<top>23</top>
							<width>26</width>
							<height>26</height>
							<texture colordiffuse="FFFFFFFF">NebulaFlix/v5/i_siguiente.png</texture>
							<visible>!Control.HasFocus(70049)</visible>
						</control>
						<control type="label">
							<left>60</left>
							<top>6</top>
							<width>262</width>
							<height>60</height>
							<aligny>center</aligny>
							<font>nb_boton</font>
							<textcolor>FFFFFFFF</textcolor>
							<label>Siguiente episodio</label>
							<visible>!Control.HasFocus(70049)</visible>
						</control>
					</control>
					<control type="radiobutton" id="804">""", 1),
    ("\t\t\t\t\t<onright>804</onright>\n", """\t\t\t\t\t<onright condition="Control.IsVisible(70049)">70049</onright>
\t\t\t\t\t<onright condition="!Control.IsVisible(70049)">804</onright>\n""", 1),
])
# el temporizador de apagado: una luna en los mandos y una línea en el menú de apagar
cambia("VideoOSD.xml", [('<control type="radiobutton" id="70048">', """<control type="group" id="70051">
						<width>76</width>
						<height>76</height>
						<visible>!VideoPlayer.Content(LiveTV)</visible>
						<control type="button" id="70047">
							<width>76</width>
							<height>76</height>
							<label />
							<texturefocus />
							<texturenofocus />
							<onfocus>ClearProperty(botonOsd,home)</onfocus>
							<onup>11100</onup>
							<ondown>noop</ondown>
							<onleft condition="Control.IsVisible(70046)">70046</onleft>
							<onleft condition="!Control.IsVisible(70046)">70043</onleft>
							<onright>70048</onright>
							<onclick>RunPlugin(plugin://plugin.video.nebulaflix/?do=apagado)</onclick>
							<visible>!VideoPlayer.Content(LiveTV)</visible>
						</control>
						<control type="image">
							<width>76</width>
							<height>76</height>
							<texture colordiffuse="button_focus">NebulaFlix/v5/i_luna_osd.png</texture>
							<visible>Control.HasFocus(70047)</visible>
						</control>
						<control type="image">
							<width>76</width>
							<height>76</height>
							<texture>NebulaFlix/v5/i_luna_osd.png</texture>
							<visible>!Control.HasFocus(70047) + String.IsEmpty(Window(home).Property(nbApagar))</visible>
						</control>
						<control type="image">
							<width>76</width>
							<height>76</height>
							<texture colordiffuse="FFF5C518">NebulaFlix/v5/i_luna_osd.png</texture>
							<visible>!Control.HasFocus(70047) + !String.IsEmpty(Window(home).Property(nbApagar))</visible>
						</control>
					</control>
					<control type="radiobutton" id="70048">""", 1)])
s = lee(XML / "DialogButtonMenu.xml")
k = s.index("<item>", s.index("Reset()"))
s = s[:k] + """<item>
						<label>$VAR[nbTemporizador]</label>
						<onclick>Dialog.Close(shutdownmenu)</onclick>
						<onclick>RunPlugin(plugin://plugin.video.nebulaflix/?do=apagado)</onclick>
					</item>
					""" + s[k:]
assert s.count("SetFocus(9001,5)") == 1
s = s.replace("SetFocus(9001,5)", "SetFocus(9001,0)")
(XML / "DialogButtonMenu.xml").write_text(s, encoding="utf-8")
# la lista de versiones de Nebula sigue ahí, pero transparente: encima va la de NebulaFlix · Filas (versiones.py). Mientras
# llega, el fondo ya se oscurece y pone «Buscando versiones…». Si no llegara, a los 8 s se ve la de Nebula (nbListaNebula)
ES_NEBULA = "!Skin.HasSetting(nbClasico) + String.Contains(Control.GetLabel(1),Elige versión) + String.IsEmpty(Window(home).Property(nbListaNebula))"
s = lee(XML / "DialogSelect.xml")
a, b = s.index("<controls>") + len("<controls>"), s.rindex("</controls>")
s = s[:a] + f"""
		<control type="image">
			<left>-480</left>
			<top>-270</top>
			<width>2880</width>
			<height>1620</height>
			<texture colordiffuse="D9000000">NebulaFlix/v5/blanco.png</texture>
			<visible>{ES_NEBULA}</visible>
		</control>
		<control type="label">
			<animation effect="fade" start="0" end="100" delay="700" time="200">WindowOpen</animation>
			<top>510</top>
			<width>1920</width>
			<height>60</height>
			<align>center</align>
			<aligny>center</aligny>
			<font>nb_fila</font>
			<textcolor>FFD2D2D2</textcolor>
			<label>Buscando versiones…</label>
			<visible>{ES_NEBULA} + String.IsEmpty(Window(home).Property(nbEligiendo))</visible>
		</control>
		<control type="group">
			<animation effect="fade" start="100" end="0" time="0" condition="{ES_NEBULA}">Conditional</animation>""" + s[a:b] + "</control>\n\t" + s[b:]
s = s.replace("<controls>", "<onunload>ClearProperty(nbListaNebula,home)</onunload>\n\t<controls>", 1)
(XML / "DialogSelect.xml").write_text(s, encoding="utf-8")
cambia("Timers.xml", [("</timers>", f"""    <timer>
        <name>lista_nebula</name>
        <description>Si nadie pone la ventana de versiones, se enseña la de Nebula</description>
        <start reset="true">Window.IsActive(selectdialog) + {ES_NEBULA} + String.IsEmpty(Window(home).Property(nbEligiendo))</start>
        <stop>!Window.IsActive(selectdialog) | !String.IsEmpty(Window(home).Property(nbEligiendo)) | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(lista_nebula),8)</stop>
        <onstop condition="Window.IsActive(selectdialog) + String.IsEmpty(Window(home).Property(nbEligiendo))">SetProperty(nbListaNebula,1,home)</onstop>
    </timer>
</timers>""", 1)])
s = lee(XML / "Variables.xml")
a = '<variable name="OSDHelpTextVar">\n'
assert s.count(a) == 1
(XML / "Variables.xml").write_text(s.replace(a, a + '\t\t<value condition="Control.HasFocus(70049)">$INFO[Window(home).Property(nbSiguiente)]</value>\n'
                                             '\t\t<value condition="Control.HasFocus(70047) + !String.IsEmpty(Window(home).Property(nbApagarTexto))">$INFO[Window(home).Property(nbApagarTexto)]</value>\n'
                                             '\t\t<value condition="Control.HasFocus(70047)">Temporizador de apagado</value>\n'), encoding="utf-8")
# ------------------------------------------------------------------ 7. ajustes
def ajuste(num, texto, onclick, marcado, visible="true"):
    return f"""<control type="radiobutton" id="{num}">
					<label>	{texto}</label>
					<focusedcolor>button_focus</focusedcolor>
					<include content="DefaultSettingButton">
						<param name="texture" value="noop"/>
						<param name="colordiffuse" value="noop" />
						<param name="height" value="50" />
					</include>
					{onclick}
					<selected>{marcado}</selected>
					<visible>{visible}</visible>
				</control>
				"""


s = lee(XML / "SkinSettings.xml")
a = '<control type="label" id="601" description="General">'
assert s.count(a) == 1
s = s.replace(a, """<control type="label" id="6100" description="Diseño">
					<label>Diseño</label>
					<focusedcolor>button_focus</focusedcolor>
					<include content="DefaultSettingButton">
						<param name="texture" value="noop"/>
						<param name="colordiffuse" value="noop" />
						<param name="height" value="30" />
					</include>
					<textcolor>encabezadosSettings</textcolor>
				</control>
				""" + ajuste(6101, "Título destacado en la portada", "<onclick>Skin.ToggleSetting(nbSinPortada)</onclick>", "!Skin.HasSetting(nbSinPortada)", "$EXP[V5]")
              + ajuste(6102, "Cambiar solo de título destacado", "<onclick>Skin.ToggleSetting(nbPortadaQuieta)</onclick>",
                       "!Skin.HasSetting(nbPortadaQuieta)", "$EXP[V5] + !Skin.HasSetting(nbSinPortada)")
              + ajuste(6104, "Desplazar sola la sinopsis si no cabe", "<onclick>Skin.ToggleSetting(nbSinDesplazar)</onclick>", "!Skin.HasSetting(nbSinDesplazar)", "$EXP[V5]")
              + ajuste(6105, "Preguntar «¿Seguís ahí?» tras tres capítulos seguidos", "<onclick>Skin.ToggleSetting(nbSinPregunta)</onclick>", "!Skin.HasSetting(nbSinPregunta)")
              + ajuste(6106, "Salvapantallas NebulaFlix (cuida las teles OLED)", "<onclick>RunPlugin(plugin://plugin.video.nebulaflix/?do=salva)</onclick>", "Skin.HasSetting(nbSalvapantallas)")
              + ajuste(6107, "Títulos ocultos…", "<onclick>RunPlugin(plugin://plugin.video.nebulaflix/?do=ocultos)</onclick>", "false")
              + ajuste(6103, "Diseño clásico (el de la versión 4)", "<onclick>RunPlugin(plugin://plugin.video.nebulaflix/?do=diseno)</onclick>",
                       "Skin.HasSetting(nbClasico)") + a)
# estas tres solo hacen algo en el diseño clásico
for num in ("6012", "6014", "6015"):
    s, k = re.subn(rf'(<control type="\w+" id="{num}">.*?)(\n\s*</control>)', r"\1\n\t\t\t\t\t<visible>Skin.HasSetting(nbClasico)</visible>\2", s, count=1, flags=re.S)
    assert k == 1
# el tráiler automático necesita dos complementos: que lo diga
a = "<label>	Activar/temporizar el autotrailer</label>"
assert s.count(a) == 1
s = s.replace(a, "<label>	Tráiler automático[COLOR FF8A8A8A]  (con TMDB Helper y YouTube)[/COLOR]</label>")
(XML / "SkinSettings.xml").write_text(s, encoding="utf-8")
# cuántos capítulos quedan, junto al título que sale al empezar
s = lee(XML / "Includes_Nebula.xml")
a = "$INFO[VideoPlayer.Episode,x]$INFO[VideoPlayer.Title, · ]</value>"
assert s.count(a) == 2
(XML / "Includes_Nebula.xml").write_text(s.replace(a, a.replace("</value>", "$INFO[Window(home).Property(nbQuedan), · ]</value>")), encoding="utf-8")
print("v5: diseño nuevo puesto")
