"""Retoques sueltos. Uso: pal2neb_extra.py <skin> pre|post   (pre: antes del renombrado; post: después)."""
import glob
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
STAGE = sys.argv[2]
X = ROOT / "xml"


def rd(p):
    return (X / p).read_text(encoding="utf-8")


def wr(p, s):
    (X / p).write_text(s, encoding="utf-8")


if STAGE == "pre":
    # ventana de desarrollo: información útil de Nebula en lugar de la de Palantir3
    s = rd("Includes_Debug.xml")
    a = s.index('    <include name="testers">')
    b = s.rindex("</includes>")
    s = s[:a] + '''    <include name="testers">
        <left>300</left>
        <control type="textbox">
            <left>2%</left>
            <top>2%</top>
            <width>80%</width>
            <height max="100%">auto</height>
            <font>font25_narrow</font>
            <shadowcolor>sombra_texto</shadowcolor>
            <label>Ventana actual: $INFO[System.CurrentWindow] · control: $INFO[System.CurrentControlId][CR]Ruta: $INFO[Container.FolderPath][CR]Widget: $INFO[Container(9000).ListItem.Property(widget)] · $INFO[Container(9000).ListItem.Property(widgetPath.1)][CR]Elemento: $INFO[ListItem.Label] · $INFO[ListItem.DBTYPE] · $INFO[ListItem.FileNameAndPath][CR]Temporadas: $INFO[ListItem.Property(TotalSeasons)] · Episodios: $INFO[ListItem.Property(TotalEpisodes)] · Vistos: $INFO[ListItem.Property(WatchedEpisodes)][CR]Categoría: $INFO[ListItem.Property(Categoria)] · Calidad: $INFO[ListItem.VideoResolution] · Audio: $INFO[ListItem.AudioLanguage][CR]Nebula: $INFO[System.AddonVersion(plugin.video.nebula)] · Filas: $INFO[System.AddonVersion(plugin.video.nebulaflix)] · Recarga: $INFO[Window(home).Property(NebulaFlix.Reload)]</label>
            <zorder>9999</zorder>
        </control>
    </include>
''' + s[b:]
    wr("Includes_Debug.xml", s)

    s = rd("Variables.xml")
    s = s.replace('''		<value condition="Addon.SettingBool(plugin.video.palantir3, trakt_enabled) + !String.IsEmpty(Addon.SettingStr(plugin.video.palantir3, trakt_slug))">$VAR[p3PathTop10Pelis]</value>
		<value></value>''', '''		<value>$VAR[nbPathTop10Peliculas]</value>''')
    s = s.replace('''		<value condition="Addon.SettingBool(plugin.video.palantir3, trakt_enabled) + !String.IsEmpty(Addon.SettingStr(plugin.video.palantir3, trakt_slug))">$VAR[p3PathTop10Series]</value>
		<value></value>''', '''		<value>$VAR[nbPathTop10Series]</value>''')
    s = re.sub(r'(<value condition="Control.HasFocus\(653001\)">)[^<]*(</value>)', r'\1Mostrar u ocultar la sección Especiales del menú (sagas, 4K, décadas y Sorpréndeme de Nebula)\2', s)
    s = re.sub(r'(<value condition="Control.HasFocus\(653002\)">)[^<]*(</value>)', r'\1Mostrar u ocultar la sección Top 10 del menú (lo más visto de Nebula)\2', s)
    s = re.sub(r'(<value condition="Control.HasFocus\(653003\)">)[^<]*(</value>)', r'\1Mostrar u ocultar la sección Mi lista del menú (películas y series guardadas en Nebula)\2', s)
    s, n = re.subn(r'\n\t<variable name="p3NameEspecial">.*?</variable>\n', "\n", s, flags=re.S)
    assert n == 1
    wr("Variables.xml", s)

    s = rd("Includes_Home.xml")
    s, n = re.subn(r'\n[ \t]*<!-- <include condition="!String.IsEqual\(\$PARAM\[content_path\],\$VAR\[p3PathSeriesSeguimiento\]\)".*?-->', "", s)
    assert n == 1
    wr("Includes_Home.xml", s)

elif STAGE == "mid":
    # tras mapear propiedades: restos de «episodios nuevos» y comentarios de Palantir3
    for p in glob.glob(str(X / "*.xml")):
        s = Path(p).read_text(encoding="utf-8")
        o = s
        s = s.replace(" | ListItem.Property(P3NewEpisodes)", "")
        s = re.sub(r"\n[^\n]*<!--label>p3Info_watchedEpisodes:[^\n]*", "", s)
        s = re.sub(r"\n[^\n]*<!-- <visible>String.IsEqual\(Window\(10000\).Property\(WidgetRandom\),\$VAR\[p3PathRandom\]\)</visible> -->", "", s)
        if s != o:
            Path(p).write_text(s, encoding="utf-8")

    # Ajustes de la skin
    s = rd("SkinSettings.xml")

    def drop(s, needle):
        i = s.index(needle)
        a = s.rfind('<control type="radiobutton"', 0, i)
        a = s.rfind("\n", 0, a)
        b = s.index("</control>", i) + len("</control>")
        return s[:a] + s[b:]
    for needle in ("Skin.ToggleSetting(HideSpotLightSeries_Retro)",
                   "Skin.ToggleSetting(HideSpotLightSeries_Novela)", "Skin.ToggleSetting(contextEstiloPalantir)"):
        s = drop(s, needle)
    s, n = re.subn(r'\n[ \t]*<!-- desactivado selector select dialog palantir/normal -->\n[ \t]*<!-- <control type="radiobutton" id="7014">.*?</control> -->', "", s, flags=re.S)
    assert n == 1
    rep = {
        "<label>	Mostrar widget Top10 Palantir</label>": "<label>	Mostrar sección Top 10</label>",
        "<label>	Mostrar widget Especiales Palantir</label>": "<label>	Mostrar sección Especiales</label>",
        "<label>	Mostrar widget Favoritos Palantir</label>": "<label>	Mostrar sección Mi lista</label>",
        "Skin.HasSetting(OcultarWidgetFavoritosPalantir)": "Skin.HasSetting(OcultarWidgetMiLista)",
        "Skin.ToggleSetting(OcultarWidgetFavoritosPalantir)": "Skin.ToggleSetting(OcultarWidgetMiLista)",
        "<label>	Spotlight Palantir</label>": "<label>	Destacados de Inicio</label>",
        "<label>Personalización de widgets Palantir</label>": "<label>Personalización de widgets de Nebula</label>",
        "<label>Web de información y tutoriales</label>": "<label>Nebula</label>",
        "<label>	https://tutorialespalantir.blogspot.com</label>": "<label>	Versión $INFO[System.AddonVersion(plugin.video.nebula)]</label>",
        "<label>URL Repositorio Oficial</label>": "<label>NebulaFlix · Filas</label>",
        "<label>	https://palantir.5g.in</label>": "<label>	Versión $INFO[System.AddonVersion(plugin.video.nebulaflix)]</label>",
        "<label>Grupos de amigos de Palantir</label>": "<label>Skin NebulaFlix</label>",
        "<label>	https://matrix.to/#/#palantir-3:matrix.org</label>": "<label>	Versión $INFO[System.AddonVersion(skin.estuary.palantir)] · basada en Estuary (phil65 y Piers) y en la adaptación de The Lords of Flix</label>",
    }
    for a, b in rep.items():
        assert a in s, a
        s = s.replace(a, b)
    wr("SkinSettings.xml", s)

    # Menú contextual: siempre el de Kodi
    s = rd("DialogContextMenu.xml")
    a = '\t\t<control type="group">\n\t\t\t<visible>!$EXP[IsPalantir] | Skin.HasSetting(contextEstiloPalantir)</visible>\n'
    assert a in s
    s = s.replace(a, '\t\t<control type="group">\n', 1)
    s, n = re.subn(r'\t\t<include content="BusySpinner">\n\t\t\t<param name="visible" value="\$EXP\[IsPalantir\] \+ !Skin.HasSetting\(contextEstiloPalantir\)"/>.*?</include>\n', "", s, flags=re.S)
    assert n == 1
    wr("DialogContextMenu.xml", s)

elif STAGE == "post":
    # include de iconos de enlaces que no usa ninguna ventana
    s = rd("Includes.xml")
    s, n = re.subn(r'\t<include name="DSelectIcons">.*?\n\t</include>\n', "", s, count=1, flags=re.S)
    assert n == 1
    wr("Includes.xml", s)
    # includes que genera Skin Shortcuts: se deja un esqueleto y se regenera al abrir el Inicio
    wr("script-skinshortcuts-includes.xml", '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Lo regenera Skin Shortcuts al abrir el Inicio por primera vez con esta skin. -->
<includes>
	<include name="skinshortcuts-mainmenu" />
	<include name="skinshortcuts-submenu" />
	<include name="skinshortcuts-template-NebulaSpotlight" />
	<include name="skinshortcuts-template-NebulaTop10" />
	<include name="skinshortcuts-template-PersonalWidgetList" />
	<include name="skinshortcuts-template-PersonalWidgetListFavoritos" />
	<include name="skinshortcuts-template-PersonalWidgetPanel" />
	<include name="skinshortcuts-template-PersonalWidgetVariable" />
</includes>
''')
    # clic en widgets: el normal de Kodi (Nebula ya gestiona la reanudación)
    for p in [ROOT / "shortcuts" / "template.xml", ROOT / "shortcuts" / "overrides.xml"] + [Path(x) for x in glob.glob(str(X / "*.xml"))]:
        s = p.read_text(encoding="utf-8")
        o = s
        s = re.sub(r'\n[ \t]*<param name="onclick_condition" value="ListItem.IsResumable" />\n[ \t]*<param name="onclick_action" value="PlayMedia\(\$INFO\[ListItem.FileNameAndPath\]&amp;resumable=true\)" />', "", s)
        s = re.sub(r'\n[ \t]*<propertydefault labelID="[^"]+" property="onclick_(condition|action)">[^<]*</propertydefault>', "", s)
        s = re.sub(r'\n[^\n]*PlayMedia\(\$INFO\[ListItem.FileNameAndPath\]&amp;resumable=true\)[^\n]*', "", s)
        if s != o:
            p.write_text(s, encoding="utf-8")
    # textos del idioma
    for lang in ("en_gb", "es_es"):
        p = ROOT / "language" / f"resource.language.{lang}" / "strings.po"
        s = p.read_text(encoding="utf-8")
        s = re.sub(r'(msgctxt "Addon Summary"\nmsgid ")[^"]*("\nmsgstr ")[^"]*"',
                   r'\1NebulaFlix, Netflix-style home for the Nebula add-on, based on Estuary.\2' +
                   ('NebulaFlix, portada estilo Netflix para el complemento Nebula, basada en Estuary."' if lang == "es_es" else '"'), s)
        s = re.sub(r'(msgctxt "Addon Description"\nmsgid ")[^"]*("\nmsgstr ")[^"]*"',
                   r'\1NebulaFlix shows Nebula sections, rows and highlights on the home screen, ready to use.\2' +
                   ('NebulaFlix muestra en el Inicio las secciones, filas y destacados de Nebula, ya configurados."' if lang == "es_es" else '"'), s)
        p.write_text(s, encoding="utf-8")
print(STAGE, "ok")
