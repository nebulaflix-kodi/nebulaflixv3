# -*- coding: utf-8 -*-
"""Rendimiento del Inicio, aviso de siguiente episodio y referencias rotas.

- Iconos del menú lateral: «Mi lista» medía 2359x2351 px para verse a 40x40; pasa a 96x96 como los demás.
  Y se quita background="true" solo en esos iconos: con él Kodi los carga en segundo plano, en la misma
  cola que carátulas y filas. En las carátulas se mantiene, que es para lo que sirve.
- Carátulas de las filas: al revés que los iconos, iban SIN background="true", así que Kodi las bajaba y
  decodificaba en el hilo que dibuja la pantalla. Ahora van en segundo plano, y a su tamaño (Art(fila)).
- Menú generado: fuera las variables WidgetLabelFocus que no usa nadie (346 KB de 475).
- Aviso de siguiente episodio: ventana nueva (script-nebulaflix-siguiente.xml) que abre y rellena
  NebulaFlix · Filas. Sustituye a Custom_1111_Overlay.xml, que solo sabía rellenar el plugin Palantir 3.
- Fuentes, variables y texturas que se usaban sin existir.

Uso: python pal2neb_pro.py <carpeta de la skin>   (después de pal2neb_polish.py, antes de pal2neb_genmenu.py)
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(sys.argv[1])
XML = ROOT / "xml"


def sub(path, pat, rep, n, flags=re.S):
    """Sustituye y exige el número exacto de cambios, para enterarse si cambia el original."""
    raw = path.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    s, k = re.subn(pat, rep, raw.replace("\r\n", "\n"), flags=flags)
    assert k == n, (path.name, k, pat[:80])
    path.write_bytes(s.replace("\n", nl).encode("utf-8"))


# ------------------------------------------------------------------ 1. iconos del menú lateral
ico = ROOT / "media" / "NebulaFlix" / "iconsmenu" / "favoritos2.png"
Image.open(ico).convert("RGBA").resize((96, 96), Image.LANCZOS).save(ico, optimize=True)
sub(XML / "Home.xml", r'(<texture colordiffuse="[^"]*") background="true">\$INFO\[ListItem\.Icon\]</texture>',
    r"\1>$INFO[ListItem.Icon]</texture>", 8)

# ------------------------------------------------------------------ 2. carátulas en segundo plano
IMG = r'<texture((?:(?!background=)[^>])*?)\s*>(\$(?:INFO|VAR)\[(?:ListItem\.(?:Art\(|Thumb)|InfoWallThumbVar)[^<]*)</texture>'
n = 0
for f in [XML / "DialogVideoInfo.xml", XML / "Includes_DialogSelect.xml", *sorted(XML.glob("View_*.xml"))]:
    raw = f.read_bytes().decode("utf-8")
    new, k = re.subn(IMG, r'<texture\1 background="true">\2</texture>', raw)
    if k:
        n += k
        f.write_bytes(new.encode("utf-8"))
assert n >= 5, n
# en las filas, la carátula del tamaño al que se ve (la da NebulaFlix · Filas); en lo demás, la de siempre
sub(XML / "View_54_InfoWall.xml", r'(diffuse="NebulaFlix/masks/poster\.png" background="true">)\$INFO\[ListItem\.Art\(poster\)\]', r"\1$VAR[nbCaratula]", 2)  # filas normales y Top 10
# el icono de reserva (títulos sin póster) descargaba la carátula grande aunque estuviera oculto, y hacía cola
# por delante de las que se ven
sub(XML / "View_54_InfoWall.xml", r'\$INFO\[ListItem\.Icon\]', "$VAR[nbIconoSinPoster]", 2)
inc = XML / "Includes_Nebula.xml"
s = inc.read_text(encoding="utf-8")
s = s.replace("</includes>", """\t<!-- Carátula de las filas: la de su tamaño si la hay -->
\t<variable name="nbCaratula">
\t\t<value condition="!String.IsEmpty(ListItem.Art(fila))">$INFO[ListItem.Art(fila)]</value>
\t\t<value>$INFO[ListItem.Art(poster)]</value>
\t</variable>
\t<variable name="nbIconoSinPoster">
\t\t<value condition="String.IsEmpty(ListItem.Art(poster))">$INFO[ListItem.Icon]</value>
\t</variable>
</includes>""")
inc.write_text(s, encoding="utf-8")

# ------------------------------------------------------------------ 3. menú generado sin variables muertas
tpl = ROOT / "shortcuts" / "template.xml"
s = tpl.read_text(encoding="utf-8")
antes = s.count('<variable name="WidgetLabelFocus')
s = re.sub(r'[ \t]*<variable name="WidgetLabelFocus(?!23100|271001|272002)[^"]*">.*?</variable>[ \t]*\n', "", s, flags=re.S)
assert antes - s.count('<variable name="WidgetLabelFocus') == 20, (antes, s.count('<variable name="WidgetLabelFocus'))
tpl.write_text(s, encoding="utf-8")

# ------------------------------------------------------------------ 4. aviso de siguiente episodio
SIG = ROOT / "media" / "NebulaFlix" / "siguiente"
SIG.mkdir(exist_ok=True)


def redondo(nombre, r, borde=0, lado=64, k=8):
    """Rectángulo redondeado blanco para estirar con border=…; el color lo pone la skin."""
    im = Image.new("L", (lado * k, lado * k), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, lado * k - 1, lado * k - 1), r * k, fill=255)
    if borde:
        d.rounded_rectangle((borde * k, borde * k, (lado - borde) * k - 1, (lado - borde) * k - 1), (r - borde) * k, fill=0)
    out = Image.new("RGBA", (lado, lado), (255, 255, 255, 0))
    out.putalpha(im.resize((lado, lado), Image.LANCZOS))
    out.save(SIG / nombre, optimize=True)


redondo("panel.png", 20)
redondo("boton.png", 10)
redondo("foco.png", 10, borde=3)
# máscara de la imagen y relleno del botón a su tamaño, porque Kodi no estira por esquinas ni la una ni el otro
for nombre, w, h, r in (("imagen.png", 356, 200, 14), ("relleno.png", 270, 52, 10)):
    im = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), r * 4, fill=255)
    out = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    out.putalpha(im.resize((w, h), Image.LANCZOS))
    out.save(SIG / nombre, optimize=True)


def boton(cid, x, y, w, texto, izq, der, barra=False):
    fondo = f'''
				<control type="image">
					<left>{x}</left>
					<top>{y}</top>
					<width>{w}</width>
					<height>52</height>
					<texture border="12" colordiffuse="FF3A3A3A">NebulaFlix/siguiente/boton.png</texture>
				</control>'''
    if barra:  # el gris lo pone la propia barra: Kodi centra el relleno respecto a texturebg, y sin él queda descolocado
        fondo = f'''
				<control type="progress" id="3010">
					<description>se llena conforme se acerca el cambio de episodio</description>
					<left>{x}</left>
					<top>{y}</top>
					<width>{w}</width>
					<height>52</height>
					<reveal>true</reveal>
					<texturebg colordiffuse="FF3A3A3A">NebulaFlix/siguiente/relleno.png</texturebg>
					<lefttexture />
					<midtexture colordiffuse="button_focus_flix">NebulaFlix/siguiente/relleno.png</midtexture>
					<righttexture />
					<overlaytexture />
				</control>'''
    return fondo + f'''
				<control type="button" id="{cid}">
					<left>{x}</left>
					<top>{y}</top>
					<width>{w}</width>
					<height>52</height>
					<align>center</align>
					<aligny>center</aligny>
					<font>font25_title</font>
					<textcolor>white</textcolor>
					<focusedcolor>white</focusedcolor>
					<label>{texto}</label>
					<texturefocus border="12" colordiffuse="white">NebulaFlix/siguiente/foco.png</texturefocus>
					<texturenofocus />
					<onleft>{izq}</onleft>
					<onright>{der}</onright>
				</control>'''


def etiqueta(x, y, w, h, font, color, texto, extra=""):
    return f'''
				<control type="label">
					<left>{x}</left>
					<top>{y}</top>
					<width>{w}</width>
					<height>{h}</height>
					<aligny>center</aligny>
					<font>{font}</font>
					<textcolor>{color}</textcolor>{extra}
					<label>{texto}</label>
				</control>'''


def modo(nombre, titulo, pos, ancho, alto, desde, cuerpo):
    return f'''	<include name="{nombre}">
		<!-- {titulo} Lo abre y lo rellena NebulaFlix · Filas (siguiente.py). -->
		<control type="group">
			{pos}
			<width>{ancho}</width>
			<height>{alto}</height>
			<animation type="WindowOpen" reversible="false">
				<effect type="fade" start="0" end="100" time="300" tween="sine" easing="out" />
				<effect type="slide" start="{desde}" end="0,0" time="400" tween="cubic" easing="out" />
			</animation>
			<animation effect="fade" start="100" end="0" time="200" tween="sine">WindowClose</animation>
			<control type="image">
				<texture border="24" colordiffuse="F0181818">NebulaFlix/siguiente/panel.png</texture>
			</control>
			<control type="group">{cuerpo}
			</control>
		</control>
	</include>
'''


def imagen(x, y, w, h):
    return f'''
				<control type="image">
					<left>{x}</left>
					<top>{y}</top>
					<width>{w}</width>
					<height>{h}</height>
					<aspectratio>scale</aspectratio>
					<texture background="true" diffuse="NebulaFlix/siguiente/imagen.png">$INFO[Window.Property(imagen)]</texture>
				</control>'''


SCROLL = "\n\t\t\t\t\t<scroll>true</scroll>"
VER = "$INFO[Window.Property(si)]$INFO[Window.Property(segundos),  ·  , s]"
flix = modo("ModoFlix", "Aviso de siguiente episodio, estilo Flix: panel abajo a la derecha.",
            "<right>60</right>\n\t\t\t<bottom>70</bottom>", 960, 240, "80,0",
            imagen(20, 20, 356, 200)
            + etiqueta(400, 18, 540, 28, "font20_title", "button_focus_flix", "$INFO[Window.Property(cabecera)]", SCROLL)
            + etiqueta(400, 48, 540, 42, "font30_title", "white", "$INFO[Window.Property(numero),,  ·  ]$INFO[Window.Property(titulo)]", SCROLL)
            + '''
				<control type="textbox">
					<left>400</left>
					<top>94</top>
					<width>540</width>
					<height>54</height>
					<font>font23_narrow</font>
					<textcolor>FFB8B8B8</textcolor>
					<label>$INFO[Window.Property(sinopsis)]</label>
				</control>'''
            + boton(3001, 400, 168, 270, VER, 3002, 3002, True) + boton(3002, 686, 168, 190, "$INFO[Window.Property(no)]", 3001, 3001))
noti = modo("ModoNotificacion", "Aviso de siguiente episodio, estilo Notificación: franja arriba.",
            "<centerleft>50%</centerleft>\n\t\t\t<top>40</top>", 1320, 128, "0,-80",
            imagen(14, 14, 178, 100)
            + etiqueta(214, 20, 580, 30, "font20_title", "button_focus_flix", "$INFO[Window.Property(cabecera)]", SCROLL)
            + etiqueta(214, 58, 580, 44, "font30_title", "white", "$INFO[Window.Property(numero),,  ·  ]$INFO[Window.Property(titulo)]", SCROLL)
            + boton(3001, 816, 38, 270, VER, 3002, 3002, True) + boton(3002, 1102, 38, 190, "$INFO[Window.Property(no)]", 3001, 3001))

i = XML / "Includes.xml"
s = i.read_bytes().decode("utf-8").replace("\r\n", "\n")
a = s.index('\t<include name="ModoFlix">')
b = s.index('\t<include name="ModoNotificacion">')
fin = s.index("\n\t</include>\n", b) + len("\n\t</include>\n")
assert "<include name=" not in s[b + 40:fin]
s = s[:a] + flix + noti + s[fin:]
i.write_text(s, encoding="utf-8")
(XML / "Custom_1111_Overlay.xml").unlink()
(XML / "script-nebulaflix-siguiente.xml").write_text('''<?xml version="1.0" encoding="UTF-8"?>
<!-- Aviso de siguiente episodio. El estilo se elige en los ajustes de la skin (UpNext). -->
<window>
	<defaultcontrol always="true">3001</defaultcontrol>
	<controls>
		<include condition="!String.IsEqual(Skin.String(UpNext),Notificación)">ModoFlix</include>
		<include condition="String.IsEqual(Skin.String(UpNext),Notificación)">ModoNotificacion</include>
	</controls>
</window>
''', encoding="utf-8")
sub(XML / "SkinSettings.xml", r"<label>\tEstilo UpNext Nebula</label>", "<label>\tAviso de siguiente episodio</label>", 1)
sub(XML / "SkinSettings.xml", r"\n[ \t]*<!-- <onclick condition=\"String\.IsEqual\(Skin\.String\(UpNext\),Desactivado\)[^\n]*", "", 1)
sub(XML / "Variables.xml", r"Modo del cuadro de dialogo UpNext \[Flix, Notificación\]",
    "Aviso al acabar un capítulo para pasar al siguiente [Flix, Notificación, Desactivado]", 1)

# ------------------------------------------------------------------ 5. arranque del Inicio
sub(XML / "Home.xml", r"\n\t<onload>(?:ClearProperty\(WidgetRandom,home\)|SetProperty\(WidgetRandom,[^\n]*)</onload>", "", 2)
sub(XML / "Home.xml", r"<onload>(RunScript\(script\.skinshortcuts,)", r'<onload condition="System.HasAddon(script.skinshortcuts)">\1', 1)

# ------------------------------------------------------------------ 6. referencias que no existían
fuentes = set(re.findall(r"<name>([^<]+)</name>", (XML / "Font.xml").read_text(encoding="utf-8")))
for f in sorted(XML.glob("*.xml")):  # Kodi ya pintaba con font13 las fuentes que no encuentra: se deja escrito
    raw = f.read_bytes().decode("utf-8")
    new = re.sub(r"<font>([^<$]+)</font>", lambda m: m.group(0) if m.group(1) in fuentes or m.group(1) == "-" else "<font>font13</font>", raw)
    new = new.replace("$VAR[SkinColorVar]", "button_focus").replace("$VAR[ShadowColorVar]", "text_shadow").replace("$VAR[GradientColorVar]", "button_focus")
    new = new.replace('fallback="NebulaFlix/icon.png"', 'fallback="DefaultAddon.png"').replace("$VAR[ListLabelVar55]", "$VAR[ListLabelVar]")
    if new != raw:
        f.write_bytes(new.encode("utf-8"))
# el diálogo de partidas guardadas usaba dos diseños que no existen y salía vacío: usa el normal
sub(XML / "DialogSelect.xml", r"!\[Window\.IsActive\(gamesaves\) \| ", "![", 1)
sub(XML / "DialogSelect.xml", r" \| Window\.IsActive\(ingamesaves\)\]", "]", 1)
sub(XML / "DialogSelect.xml", r"\n[ \t]*<include condition=\"[^\"]*\">GameDialogSelectSave(?:InGame)?Layout</include>", "", 2)
print("rendimiento, siguiente episodio y referencias ok")
