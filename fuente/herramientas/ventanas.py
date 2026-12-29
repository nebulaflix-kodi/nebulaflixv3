# -*- coding: utf-8 -*-
"""Escribe las ventanas de la 6.0 que repiten mucho lo mismo: filtros, calendario, versiones y aviso de apagado.
Uso: python ventanas.py <carpeta xml de la skin>. Las rellenan filtros.py, calendario.py, versiones.py y apagado.py."""
import sys
from pathlib import Path

SALIDA = Path(sys.argv[1])
ROJO, BLANCO, OSCURO = "FFE50914", "FFFFFFFF", "FF141414"


def img(x, y, w, h, textura, color="", borde="", ver="", extra=""):
    return (f'<control type="image"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height>{extra}'
            f'<texture{f" border=%s{borde}%s" % (chr(34), chr(34)) if borde else ""}{f" colordiffuse=%s{color}%s" % (chr(34), chr(34)) if color else ""}>{textura}</texture>'
            f'{f"<visible>{ver}</visible>" if ver else ""}</control>\n')


def txt(x, y, w, h, texto, fuente, color=BLANCO, ver="", al="left", tipo="label"):
    return (f'<control type="{tipo}"><left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height><align>{al}</align><aligny>center</aligny>'
            f'<font>{fuente}</font><textcolor>{color}</textcolor><label>{texto}</label>{f"<visible>{ver}</visible>" if ver else ""}</control>\n')


BOTON, FONDO = "NebulaFlix/v5/boton.png", "NebulaFlix/v5/blanco.png"


def ventana(nombre, foco, cuerpo, fondo=True, titulo="", entra="fade"):
    s = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- {titulo} -->
<window type="dialog">
	<defaultcontrol always="true">{foco}</defaultcontrol>
	<zorder>1</zorder>
	<animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
	<animation effect="fade" start="100" end="0" time="140">WindowClose</animation>
	<controls>
''' + (img(0, 0, 1920, 1080, FONDO, "FF0B0B0C") if fondo else "") + cuerpo + "</controls>\n</window>\n"
    (SALIDA / nombre).write_text(s, encoding="utf-8")


def poster(id_, foco):
    """Carátula de un panel de resultados (222 × 333)."""
    p = (img(10, 10, 222, 333, "$INFO[ListItem.Property(nbc)]").replace("<texture>", '<aspectratio>scale</aspectratio><texture diffuse="NebulaFlix/v5/mascara_poster.png" background="true" fallback="NebulaFlix/v5/fila.png">')
         + txt(24, 120, 194, 120, "$INFO[ListItem.Label]", "nb_tarjeta", ver="String.IsEmpty(ListItem.Property(nbc))", al="center", tipo="textbox"))
    return p + (img(4, 4, 234, 345, "NebulaFlix/v5/foco_poster.png", borde="20", ver=f"Control.HasFocus({id_})") if foco else "")


def panel(id_, x, y, w, h, izq, arriba="noop", ver=""):
    return f'''<control type="panel" id="{id_}">
	<left>{x}</left><top>{y}</top><width>{w}</width><height>{h}</height>
	<onleft>{izq}</onleft><onright>noop</onright><onup>{arriba}</onup><ondown>noop</ondown>
	<scrolltime tween="cubic" easing="out">260</scrolltime><preloaditems>1</preloaditems>
	{f"<visible>{ver}</visible>" if ver else ""}
	<itemlayout width="248" height="356">{poster(id_, False)}</itemlayout>
	<focusedlayout width="248" height="356">{poster(id_, True)}</focusedlayout>
</control>
'''


# ------------------------------------------------------------------ filtros
def fichas(id_, y, filas, arriba, abajo):
    ANCHO, ALTO = 188, 54
    si, foco = "!String.IsEmpty(ListItem.Property(si))", f"Control.HasFocus({id_})"

    def capa(enfocada):
        s = (img(0, 0, 180, 46, BOTON, "FF242427", "12", "String.IsEmpty(ListItem.Property(si))")
             + img(0, 0, 180, 46, BOTON, ROJO, "12", si))
        if enfocada:
            s += img(0, 0, 180, 46, BOTON, BLANCO, "12", foco)
        for color, ver in ((OSCURO, foco), (BLANCO, "!" + foco)) if enfocada else ((BLANCO, "true"),):
            s += txt(4, 0, 172, 46, "$INFO[ListItem.Label]", "nb_menor", color, f"{ver} + String.IsEmpty(ListItem.Property(si))", "center")
            s += img(12, 14, 18, 18, "NebulaFlix/v5/i_ok.png", color, ver=f"{ver} + {si}")
            s += txt(34, 0, 142, 46, "$INFO[ListItem.Label]", "nb_menor", color, f"{ver} + {si}", "center")
        return s
    return f'''<control type="panel" id="{id_}">
	<left>84</left><top>{y}</top><width>{ANCHO * 3}</width><height>{ALTO * filas}</height>
	<onleft>noop</onleft><onright>3100</onright><onup>{arriba}</onup><ondown>{abajo}</ondown>
	<scrolltime>0</scrolltime>
	<itemlayout width="{ANCHO}" height="{ALTO}">{capa(False)}</itemlayout>
	<focusedlayout width="{ANCHO}" height="{ALTO}">{capa(True)}</focusedlayout>
</control>
'''


c = txt(84, 40, 560, 60, "Filtrar", "nb_titulo")
y = 118
grupos = [(3200, "", 2), (3201, "GÉNERO", 4), (3202, "ÉPOCA", 2), (3203, "NOTA (IMDb)", 1), (3204, "CALIDAD", 2), (3205, "ADEMÁS", 1)]
for n, (id_, nombre, filas) in enumerate(grupos):
    if nombre:
        c += txt(88, y, 500, 28, nombre, "nb_pastilla", "FF9A9AA2")
        y += 32
    c += fichas(id_, y, filas, grupos[n - 1][0] if n else "noop", grupos[n + 1][0] if n + 1 < len(grupos) else 3210)
    y += 54 * filas + 10
c += f'''<control type="button" id="3210">
	<left>84</left><top>{y + 4}</top><width>368</width><height>50</height><align>center</align><aligny>center</aligny><font>nb_menor</font>
	<textcolor>FFE0E0E0</textcolor><focusedcolor>{OSCURO}</focusedcolor><label>Quitar los filtros</label>
	<texturefocus border="12">{BOTON}</texturefocus><texturenofocus border="12" colordiffuse="FF17171A">{BOTON}</texturenofocus>
	<onleft>noop</onleft><onright>3100</onright><onup>3205</onup><ondown>noop</ondown>
</control>
'''
c += txt(684, 40, 1150, 50, "$INFO[Window.Property(cuantos)]", "nb_fila")
c += txt(684, 88, 1150, 36, "$INFO[Window.Property(puestos)]", "nb_menor", "FF9A9AA2")
c += txt(684, 150, 1000, 80, "Quita alguno de los filtros marcados para ver más títulos.", "nb_texto", "FFB0B0B0", "!String.IsEmpty(Window.Property(nada))", tipo="textbox")
c += txt(684, 150, 1000, 80, "$INFO[Window.Property(espera)]", "nb_texto", "FFB0B0B0", "!String.IsEmpty(Window.Property(espera))", tipo="textbox")
c += panel(3100, 672, 140, 1240, 940, 3201)
ventana("script-nebulaflix-filtros.xml", 3201, c, titulo="Filtrar el catálogo. La lleva NebulaFlix · Filas: filtros.py")


# ------------------------------------------------------------------ calendario
def linea(foco):
    F = "Control.HasFocus(3100)"
    s = (txt(0, 14, 300, 40, "$INFO[ListItem.Property(grupo)]", "nb_fila") + txt(0, 54, 300, 34, "$INFO[ListItem.Property(sub)]", "nb_menor", "FF9A9AA2")
         + img(330, 6, 1330, 118, BOTON, "FF1C1C1F", "12"))
    if foco:
        s += img(324, 0, 1342, 130, "NebulaFlix/v5/foco_16x9.png", borde="22", ver=F)
    s += (img(344, 16, 174, 98, "$INFO[ListItem.Property(imagen)]").replace("<texture>", '<aspectratio>scale</aspectratio><texture diffuse="NebulaFlix/v5/mascara_16x9.png" background="true" fallback="NebulaFlix/v5/fila.png">')
          + txt(546, 24, 760, 40, "$INFO[ListItem.Label]", "nb_capitulo") + txt(546, 66, 760, 36, "$INFO[ListItem.Property(linea)]", "nb_menor", "FFB8B8BC")
          + txt(1330, 0, 300, 130, "$INFO[ListItem.Property(cuando)]", "nb_dato_fuerte", "FFFF8F8F", "String.IsEmpty(ListItem.Property(ya))", "right")
          + txt(1330, 0, 300, 130, "$INFO[ListItem.Property(cuando)]", "nb_dato_fuerte", "FF6FD48A", "!String.IsEmpty(ListItem.Property(ya))", "right"))
    return s


c = txt(130, 50, 1200, 80, "Próximos capítulos", "nb_titulo")
c += txt(130, 124, 1500, 40, "$INFO[Window.Property(aviso)]", "nb_menor", "FF9A9AA2")
c += txt(130, 220, 1100, 120, "$INFO[Window.Property(nada)]", "nb_texto", "FFB0B0B0", "!String.IsEmpty(Window.Property(nada))", tipo="textbox")
c += f'''<control type="list" id="3100">
	<left>130</left><top>190</top><width>1680</width><height>890</height><orientation>vertical</orientation>
	<onleft>noop</onleft><onright>noop</onright><onup>noop</onup><ondown>noop</ondown><scrolltime tween="cubic" easing="out">220</scrolltime><preloaditems>1</preloaditems>
	<itemlayout width="1680" height="138">{linea(False)}</itemlayout>
	<focusedlayout width="1680" height="138">{linea(True)}</focusedlayout>
</control>
'''
ventana("script-nebulaflix-calendario.xml", 3100, c, titulo="Próximos capítulos. La lleva NebulaFlix · Filas: calendario.py")


# ------------------------------------------------------------------ versiones
def version(foco):
    gris = "FF9A9AA2"
    s = img(6, 4, 1188, 96, BOTON, "FF26262A", "12")
    if foco:
        s += img(0, -2, 1200, 108, "NebulaFlix/v5/foco_16x9.png", borde="22")
    s += txt(34, 4, 190, 96, "$INFO[ListItem.Label]", "nb_capitulo", ver="String.IsEmpty(ListItem.Property(hdr))")
    s += txt(34, 14, 190, 42, "$INFO[ListItem.Label]", "nb_capitulo", ver="!String.IsEmpty(ListItem.Property(hdr))")
    s += txt(34, 54, 200, 32, "$INFO[ListItem.Property(hdr)]", "nb_menor", "FFD2D2D2")
    for x, nombre, dato in ((240, "ESPAÑOL", "es"), (410, "INGLÉS", "en"), (580, "TAMAÑO", "tamano")):
        ver = f"!String.IsEmpty(ListItem.Property({dato}))"
        s += txt(x, 16, 160, 28, nombre, "nb_pastilla", gris, ver) + txt(x, 46, 170, 40, f"$INFO[ListItem.Property({dato})]", "nb_dato_fuerte", ver=ver)
    U, IG = "!String.IsEmpty(ListItem.Property(ultima))", "String.IsEmpty(ListItem.Property(iguales))"
    for y, ver in ((4, IG), (14, "!" + IG)):
        s += txt(770, y, 400, 96 if y == 4 else 42, "La última que viste", "nb_dato_fuerte", "FF6FD48A", f"{U} + {ver}")
        s += txt(770, y, 400, 96 if y == 4 else 42, "$INFO[ListItem.Property(nota)]", "nb_dato_fuerte", "FFFF8F8F", f"String.IsEmpty(ListItem.Property(ultima)) + {ver}")
    SOLA = "String.IsEmpty(ListItem.Property(ultima)) + String.IsEmpty(ListItem.Property(nota))"
    s += txt(770, 54, 400, 32, "$INFO[ListItem.Property(iguales)]", "nb_menor", gris, f"![{SOLA}]")
    s += txt(770, 4, 400, 96, "$INFO[ListItem.Property(iguales)]", "nb_menor", gris, SOLA)
    return s


# el alto y la posición los pone versiones.py según cuántas haya. El fondo oscuro es de DialogSelect.xml
c = '<control type="group" id="3000">\n<left>330</left><top>200</top>\n<animation effect="fade" start="0" end="100" time="160">Visible</animation>\n<visible>!String.IsEmpty(Window.Property(lista))</visible>\n'
c += '<control type="image" id="3001"><left>0</left><top>0</top><width>1260</width><height>400</height><texture border="12" colordiffuse="FF17171A">' + BOTON + '</texture></control>\n'
c += txt(40, 26, 1180, 56, "$INFO[Window.Property(titulo)]$INFO[Window.Property(cap),   ]", "nb_buscar")
c += txt(40, 84, 1180, 36, "Elige versión", "nb_menor", "FF9A9AA2")
c += f'''<control type="list" id="3100">
	<left>30</left><top>138</top><width>1200</width><height>636</height><orientation>vertical</orientation>
	<onleft>noop</onleft><onright>noop</onright><onup>noop</onup><ondown>noop</ondown><scrolltime tween="cubic" easing="out">200</scrolltime>
	<itemlayout width="1200" height="106">{version(False)}</itemlayout>
	<focusedlayout width="1200" height="106">{version(True)}</focusedlayout>
</control>
</control>
'''
ventana("script-nebulaflix-versiones.xml", 3100, c, fondo=False, titulo="Elegir versión, agrupada. La lleva NebulaFlix · Filas: versiones.py")

# ------------------------------------------------------------------ aviso de apagado
c = (img(60, 50, 620, 120, BOTON, "F0202024", "12") + img(60, 50, 6, 120, FONDO, ROJO)
     + '<control type="group"><left>60</left><top>50</top>\n'
     + img(28, 34, 52, 52, "NebulaFlix/v5/i_luna.png") + txt(104, 20, 500, 44, "Se apaga en $INFO[Window.Property(segundos)] segundos", "nb_capitulo")
     + txt(104, 62, 500, 36, "Pulsa cualquier tecla para seguir", "nb_menor", "FFB8B8BC") + "</control>\n"
     + '<control type="button" id="3001"><left>-10</left><top>-10</top><width>1</width><height>1</height><label /><texturefocus /><texturenofocus /></control>\n')
ventana("script-nebulaflix-apagado.xml", 3001, c, fondo=False, titulo="Aviso del temporizador. Lo lleva NebulaFlix · Filas: apagado.py")
