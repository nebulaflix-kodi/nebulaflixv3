# -*- coding: utf-8 -*-
"""Arranque y secciones al instante. Va después de pal2neb_pro.py y antes de pal2neb_genmenu.py.

Antes, al cargar el Inicio, Kodi arrancaba un proceso de Python por cada fila de todas las secciones (unas 160),
y solo puede ejecutar uno a la vez. Ahora cada fila lee primero una copia que ya está en el equipo (un .m3u8, que
Kodi abre sin Python; los escribe NebulaFlix · Filas) y solo la sección en la que estás se pide de verdad.

Uso: python pal2neb_rapida.py <carpeta de la skin>
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
XML = ROOT / "xml"
FILAS = re.search(r'<addon [^>]*version="([^"]+)"', (ROOT / "resources/filas/plugin.video.nebulaflix/addon.xml").read_text(encoding="utf-8")).group(1)
COPIAS = "special://profile/addon_data/plugin.video.nebulaflix/filas/"


def cambia(nombre, pares):
    p = XML / nombre
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b, n in pares:
        assert s.count(a) == n, (nombre, s.count(a), a[:90])
        s = s.replace(a, b)
    p.write_bytes(s.replace("\n", nl).encode("utf-8"))


# ------------------------------------------------------------------ 1. sin espera al arrancar
# La pantalla de arranque esperaba siempre más de 2 segundos con Kodi ya listo. Solo tiene que esperar si hay
# un vídeo de inicio en marcha.
cambia("Timers.xml", [
    ("Integer.IsGreater(Skin.TimerElapsedSecs(splashtimer),1) + !Player.HasMedia |", "!Player.HasMedia |", 1),
    ("</timers>", """    <timer>
        <name>seccion_viva</name>
        <description>La sección en la que te paras (o en la que entras) pasa de su copia a los datos de Nebula</description>
        <start reset="true">Window.IsActive(home) + !String.IsEmpty(Window(home).Property(nbListo)) + !String.IsEqual(Window(home).Property(nbUltima),Container(9000).ListItem.Property(id)) + [System.IdleTime(1) | !Control.HasFocus(9000)]</start>
        <stop>true</stop>
        <onstart>SetProperty(nbViva.$INFO[Container(9000).ListItem.Property(id)],1,home)</onstart>
        <onstart>AlarmClock(nbVista,SetProperty(nbVista.$INFO[Container(9000).ListItem.Property(id)],1,home),00:01,silent)</onstart>
        <onstart>SetProperty(nbUltima,$INFO[Container(9000).ListItem.Property(id)],home)</onstart>
    </timer>
    <timer>
        <name>fila_viva</name>
        <description>La fila en la que te paras, o por la que te mueves, pasa de su copia a los datos de Nebula</description>
        <start reset="true">Window.IsActive(home) + !String.IsEmpty(Window(home).Property(nbListo)) + Integer.IsGreater(System.CurrentControlID,221000) + Integer.IsLess(System.CurrentControlID,250000) + !String.IsEqual(Window(home).Property(nbFila),System.CurrentControlID) + [System.IdleTime(1) | Integer.IsGreater(Container.CurrentItem,1)]</start>
        <stop>true</stop>
        <onstart>SetProperty(nbFila,$INFO[System.CurrentControlID],home)</onstart>
    </timer>
    <timer>
        <name>viendo</name>
        <description>Mientras se ve un vídeo no hay filas vivas: al pararlo, Kodi las reharía todas a la vez</description>
        <start reset="true">Window.IsActive(fullscreenvideo) + String.IsEmpty(Window(home).Property(nbPausa))</start>
        <stop>true</stop>
        <onstart>ClearProperty(nbFila,home)</onstart>
        <onstart>ClearProperty(nbTodas,home)</onstart>
        <onstart>SetProperty(nbPausa,1,home)</onstart>
    </timer>
</timers>""", 1),
])
p = XML / "Startup.xml"
s = p.read_text(encoding="utf-8")
assert s.count("<controls>") == 1 and "<onload>Setproperty(startup,si,home)</onload>" in s
PRIMERA = "<onload>RunScript(special://skin/scripts/first_run.py)</onload>"  # solo hace algo la primera vez
assert s.count(PRIMERA) == 1
s = s.replace(PRIMERA, PRIMERA.replace("<onload>", '<onload condition="!Skin.HasSetting(noPrimeraVez)">'))
p.write_text(s.replace("<onload>Setproperty(startup,si,home)</onload>",
                       "<onload>Setproperty(startup,si,home)</onload>\n"
                       "  <!-- sin vídeo de inicio no hay nada que esperar; si lo hay, sale el temporizador al terminar -->\n"
                       "  <onload condition=\"!Player.HasMedia\">ReplaceWindow($INFO[System.StartupWindow])</onload>"), encoding="utf-8")
cambia("Home.xml", [
    ("<onload>SetProperty(CurrentSkin,skin.nebulaflix,home)</onload>",
     "<onload>SetProperty(CurrentSkin,skin.nebulaflix,home)</onload>\n"
     "\t<!-- primero se pintan las copias; un segundo después, la sección abierta se pide a Nebula -->\n"
     "\t<onload>AlarmClock(nbListo,SetProperty(nbListo,1,home),00:01,silent)</onload>\n"
     '\t<onload condition="!Skin.HasSetting(NebulaFlixFilasRapidas)">SetProperty(nbListo,1,home)</onload>', 1),
    # el script que instala, actualiza o activa Filas solo se ejecuta si hace falta
    ("<onload>RunScript(special://skin/scripts/filas.py)</onload>",
     f'<onload condition="!System.AddonIsEnabled(plugin.video.nebulaflix) | !System.AddonIsEnabled(repository.nebulaflix) | !String.IsEqual(System.AddonVersion(plugin.video.nebulaflix),{FILAS})">'
     'RunScript(special://skin/scripts/filas.py)</onload>', 1),
])

# ------------------------------------------------------------------ 2. cada fila, de su copia o de Nebula
tpl = ROOT / "shortcuts" / "template.xml"
s = tpl.read_text(encoding="utf-8")
ini = s.index('<other include="PersonalWidgetList">')
fin = s.index("</other>", ini)
bloque = s[ini:fin]
filas = re.findall(r'<param name="content_path" value="\$SKINSHORTCUTS\[content(\d+)\]"/>(?:(?!</include>).)*?<param name="list_id" value="(2[24]\d00)\$SKINSHORTCUTS\[id\]"/>', bloque, flags=re.S)
assert len(filas) == 16, len(filas)
# Cada fila sale de su copia, que Kodi lee solo; vivas (pedidas a NebulaFlix · Filas) están nada más la que tiene el foco,
# «Seguir viendo» y «Mi lista» (nbPersonal, lo dice el servicio). Es importante: al parar un vídeo de Nebula, Kodi rehace
# de golpe todas las filas vivas, un proceso de Python cada una, y con Python 3.13 quince a la vez pueden cerrarlo.
# Mientras se ve algo (nbPausa) no hay ninguna viva; el servicio las devuelve cuando Nebula ya ha guardado por dónde vas.
# Si el catálogo cambia (nbTodas), se piden todas una vez, en cadena: cada una espera a que la de encima haya terminado.
# La primera vez aún no hay copias: las prepara el servicio de NebulaFlix · Filas, de una en una y empezando por la
# sección abierta, y cada fila sale en cuanto está la suya. Si las pidiera la skin, abriría treinta procesos de Python
# casi a la vez, y ahí Kodi puede cerrarse.
variables = "\t\t<variables>\n"
anterior = None
for n, lista in filas:
    ID = f"{lista}$SKINSHORTCUTS[id]"
    bloque = bloque.replace(f'<param name="content_path" value="$SKINSHORTCUTS[content{n}]"/>',
                            f'<param name="content_path" value="$VAR[nbF{ID}]"/>', 1)
    bloque = bloque.replace(f'<param name="list_id" value="{ID}"/>',
                            f'<param name="list_id" value="{ID}"/>\n\t\t\t\t\t\t<param name="visible" value="!String.IsEmpty(Window(home).Property(NebulaFlix.Fila.{ID}))"/>', 1)
    espera, cadena = "", ""
    if anterior:
        c, p = f"Container({ID})", f"Container({anterior})"
        espera = f" + !{p}.IsUpdating"
        cadena = (f" + [!String.IsEmpty({c}.ListItemAbsolute(0).DBTYPE) | !{p}.IsUpdating + [!String.IsEmpty({p}.ListItemAbsolute(0).DBTYPE)"
                  f" | !String.IsEmpty({p}.ListItemAbsolute(0).Property(nbx)) | Integer.IsEqual({p}.NumItems,0)]]")
    P = "Window(home).Property"
    turno = (f" + Skin.HasSetting(NebulaFlixFilasRapidas) + String.IsEmpty({P}(nbPausa)) + [String.IsEqual({P}(nbFila),{ID}) |"
             f" !String.IsEmpty({P}(nbPersonal.{ID})) + [!String.IsEmpty(Container({ID}).ListItemAbsolute(0).DBTYPE) | String.IsEmpty({P}(nbTodas)){espera}] | !String.IsEmpty({P}(nbTodas)){cadena}]")
    anterior = ID
    variables += f"""\t\t\t<variable name="nbF{ID}">
\t\t\t\t<value condition="!String.IsEmpty(Window(home).Property(nbViva.$SKINSHORTCUTS[id])){turno}">$SKINSHORTCUTS[content{n}]</value>
\t\t\t\t<value condition="Skin.HasSetting(NebulaFlixFilasRapidas) | !String.IsEmpty(Window(home).Property(NebulaFlix.Fila.{ID}))">{COPIAS}{ID}.m3u8</value>
\t\t\t</variable>
"""
s = s[:ini] + bloque + variables + "\t\t</variables>\n\t" + s[fin:]
tpl.write_text(s, encoding="utf-8")

# ------------------------------------------------------------------ 3. lo que se dibuja mientras es una copia
# (las copias solo llevan propiedades: nbc carátula, nbf fondo, nbp sinopsis, nbs es una serie, nbv visto, nbx hueco)
cambia("Includes_Nebula.xml", [
    ("\t\t<value condition=\"!String.IsEmpty(ListItem.Art(fila))\">$INFO[ListItem.Art(fila)]</value>\n",
     "\t\t<value condition=\"!String.IsEmpty(ListItem.Art(fila))\">$INFO[ListItem.Art(fila)]</value>\n"
     "\t\t<value condition=\"!String.IsEmpty(ListItem.Property(nbc))\">$INFO[ListItem.Property(nbc)]</value>\n", 1),
    ('<value condition="String.IsEmpty(ListItem.Art(poster))">$INFO[ListItem.Icon]</value>',
     '<value condition="String.IsEmpty(ListItem.Art(poster)) + String.IsEmpty(ListItem.Property(nbc))">$INFO[ListItem.Icon]</value>', 1),
    ("</includes>", """\t<!-- Cuántos elementos caben en una fila: los títulos y el «Más…» del final. Si no caben, Kodi quita el «Más…» y pone
\t     el suyo, que vuelve a abrir los mismos títulos -->
\t<variable name="nbTope">
\t\t<value condition="!String.IsEmpty(Skin.String(NumWidgetsItems))">$INFO[Skin.String(NumWidgetsItems)]</value>
\t\t<value>36</value>
\t</variable>
\t<variable name="nbFondo">
\t\t<value condition="!String.IsEmpty(ListItem.Art(fanart))">$INFO[ListItem.Art(fanart)]</value>
\t\t<value>$INFO[ListItem.Property(nbf)]</value>
\t</variable>
</includes>""", 1),
])
cambia("Home.xml", [('<texture background="true">$INFO[ListItem.Art(fanart)]</texture>', '<texture background="true">$VAR[nbFondo]</texture>', 1)])
p = XML / "View_54_InfoWall.xml"
s = p.read_bytes().decode("utf-8")
SIN, CON = "<visible>String.IsEmpty(ListItem.Art(poster))</visible>", "<visible>!String.IsEmpty(ListItem.Art(poster))</visible>"
for a, b in ((SIN, "<visible>String.IsEmpty(ListItem.Art(poster)) + String.IsEmpty(ListItem.Property(nbc)) + String.IsEmpty(ListItem.Property(nbx))</visible>"),
             (CON, "<visible>!String.IsEmpty(ListItem.Art(poster)) | !String.IsEmpty(ListItem.Property(nbc))</visible>")):
    assert s.count(a) >= 2, (a, s.count(a))
    s = s.replace(a, b)
a = "<visible>ListItem.IsResumable | Integer.IsGreater(ListItem.Playcount,0)</visible>"
assert s.count(a) == 2, s.count(a)
s = s.replace(a, "<visible>ListItem.IsResumable | Integer.IsGreater(ListItem.Playcount,0) | !String.IsEmpty(ListItem.Property(nbv))</visible>")
p.write_bytes(s.encode("utf-8"))
VISTO, SEGUIR = '<value condition="Integer.IsGreater(ListItem.Playcount,0)">Visto</value>', '<value condition="ListItem.IsResumable">Seguir</value>'
cambia("Variables.xml", [
    (VISTO, '<value condition="Integer.IsGreater(ListItem.Playcount,0) | String.IsEqual(ListItem.Property(nbv),1)">Visto</value>', 2),
    (SEGUIR, '<value condition="ListItem.IsResumable | String.IsEqual(ListItem.Property(nbv),2)">Seguir</value>', 2),
])
for f in XML.glob("*.xml"):  # el título de la cabecera
    s = f.read_bytes().decode("utf-8")
    m = re.search(r'(<variable name="NebulaFlixTituloListItem">\s*)(<value>)', s)
    if m:
        s = s[:m.start(2)] + '<value condition="!String.IsEmpty(ListItem.Property(nbc))">$INFO[ListItem.Label]</value>\n\t\t' + s[m.start(2):]
        f.write_bytes(s.encode("utf-8"))
        break
else:
    raise SystemExit("no está NebulaFlixTituloListItem")
cambia("View_504_NebulaFlix.xml", [("<label>$INFO[$PARAM[objeto].Plot]</label>", "<label>$INFO[$PARAM[objeto].Plot]$INFO[$PARAM[objeto].Property(nbp)]</label>", 1)])
# una serie de la copia no lleva la marca de carpeta: se abre desde aquí
CLIC = '<onclick condition="$PARAM[onclick_condition]">$PARAM[onclick_action]</onclick>'
p = XML / "Includes_Home.xml"
s = p.read_bytes().decode("utf-8")
i = s.index('<include name="WidgetListPoster">')
j = s.index(CLIC, i) + len(CLIC)
assert j < s.index("</include>\n\n", i) if "</include>\n\n" in s[i:] else True
s = s[:j] + '\n\t\t\t\t\t<onclick condition="String.IsEqual(ListItem.Property(nbs),1)">ActivateWindow(Videos,$INFO[ListItem.FileNameAndPath],return)</onclick>' + s[j:]
LIM = '<param name="limite">$VAR[VARnumItemsWidgets]</param>'
assert s.count(LIM) == 1 and i < s.index(LIM)
s = s.replace(LIM, '<param name="limite">$VAR[nbTope]</param>')
# fila vacía (Mi lista sin nada): su copia solo lleva huecos y la fila no se enseña
VIS = "<visible>Integer.IsGreater(Container($PARAM[list_id]).NumItems,0) | Container($PARAM[list_id]).IsUpdating | $PARAM[visible]</visible>"
k = s.index(VIS, i)
s = s[:k] + VIS.replace("Integer.IsGreater(Container($PARAM[list_id]).NumItems,0)", "[Integer.IsGreater(Container($PARAM[list_id]).NumItems,0) + String.IsEmpty(Container($PARAM[list_id]).ListItemAbsolute(0).Property(nbx))]") + s[k + len(VIS):]
p.write_bytes(s.encode("utf-8"))

# ------------------------------------------------------------------ 4. el carrusel, solo al entrar en él
s = tpl.read_text(encoding="utf-8")
ini = s.index('<other include="NebulaSpotlight" >')
fin = s.index("</other>", ini)
bloque = s[ini:fin]
VIEJO = '<param name="content" value="$SKINSHORTCUTS[content]"/>'
assert bloque.count(VIEJO) == 1
bloque = bloque.replace(VIEJO, '<param name="content" value="$VAR[nbCarrusel$SKINSHORTCUTS[id]]"/>')
bloque = bloque.rstrip() + """
\t\t<variables>
\t\t\t<variable name="nbCarrusel$SKINSHORTCUTS[id]">
\t\t\t\t<value condition="String.IsEqual(Container(9000).ListItem.Property(widget),NebulaSpotlight)">$SKINSHORTCUTS[content]</value>
\t\t\t</variable>
\t\t</variables>
   """
tpl.write_text(s[:ini] + bloque + s[fin:], encoding="utf-8")

# ------------------------------------------------------------------ 5. los fondos de los títulos vecinos, ya cargados
# Dos imágenes de un píxel, fuera de la vista, piden el fondo del título siguiente y del anterior: al moverse por la
# fila el fondo cambia al instante, en vez de empezar a cargarse entonces.
FONDO = '<texture background="true">$VAR[nbFondo]</texture>'
p = XML / "Home.xml"
s = p.read_bytes().decode("utf-8")
i = s.rindex("<control type=\"image\" description=\"HomeArt\">", 0, s.index(FONDO))
vecinos = "".join(f"""<control type="image" description="FondoVecino">
\t\t\t\t\t<left>-10</left>
\t\t\t\t\t<top>-10</top>
\t\t\t\t\t<width>1</width>
\t\t\t\t\t<height>1</height>
\t\t\t\t\t<texture background="true">$INFO[Container.ListItem({n}).Art(fanart)]</texture>
\t\t\t\t\t<visible>!Player.HasMedia + Integer.IsGreater(System.CurrentControlID,220000)</visible>
\t\t\t\t</control>
\t\t\t\t""" for n in (1, -1))
p.write_bytes((s[:i] + vecinos + s[i:]).encode("utf-8"))

# ------------------------------------------------------------------ 6. transiciones sin esperas muertas
# Kodi no abre la ventana siguiente hasta que terminan las animaciones de cierre de la anterior, y muchas de las de
# apertura empezaban con 300 ms de retraso. Son las mismas animaciones, sin retraso y más cortas.
TOPES = {"WindowClose": 100, "Hidden": 150, "WindowOpen": 200, "Visible": 200}
n = 0


def acorta(m):
    global n
    txt = m.group(0)
    tipo = re.search(r'type="(\w+)"', txt.split(">", 1)[0]) or re.search(r">\s*(\w+)\s*</animation>", txt)
    tipo = tipo.group(1) if tipo else ""
    if tipo == "Conditional" and 'delay="300"' in txt and "ListItem.Property(id)" in txt:  # cambio de sección
        tipo = "Visible"
    if tipo not in TOPES:
        return txt
    nuevo = re.sub(r'\btime="(\d+)"', lambda t: f'time="{min(int(t.group(1)), TOPES[tipo])}"', txt)
    nuevo = re.sub(r' delay="(?:160|200|300|500)"', "", nuevo)
    n += nuevo != txt
    return nuevo


for f in sorted(XML.glob("*.xml")):
    raw = f.read_bytes().decode("utf-8")
    s = re.sub(r"<animation\b[^>]*(?<!/)>.*?</animation>", acorta, raw, flags=re.S)
    s = re.sub(r"(<scrolltime\b[^>]*>)500(</scrolltime>)", r"\g<1>300\2", s)
    s = re.sub(r"(<fadetime>)(?:600|800)(</fadetime>)", r"\g<1>250\2", s)
    if s != raw:
        f.write_bytes(s.encode("utf-8"))
assert n > 100, n
print(f"rápida: 16 filas por sección con copia local; {n} transiciones más cortas")
