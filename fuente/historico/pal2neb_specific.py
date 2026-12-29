"""Paso 1: cambios funcionales concretos (antes del renombrado general)."""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
X = ROOT / "xml"


def edit(rel, pairs, regex=False, count=1):
    p = ROOT / rel
    s = p.read_text(encoding="utf-8")
    for a, b in pairs:
        if regex:
            new, n = re.subn(a, b, s, flags=re.S)
            assert n >= 1, (rel, a[:80])
            s = new
        else:
            assert a in s, (rel, a[:100])
            s = s.replace(a, b) if count == 0 else s.replace(a, b, count)
    p.write_text(s, encoding="utf-8")


# --- Arranque: sin actualizador de Palantir3; intro propia o la de la skin
edit("xml/Timers.xml", [
    (" + [!System.AddonIsEnabled(plugin.video.palantir3) | String.IsEqual(Window(startup).Property(P3Updated),true)]", ""),
    ('<onstart condition="!String.IsEmpty(Addon.SettingStr(plugin.video.palantir3,video_intro)) + String.IsEqual(window(startup).Property(video_exists),true)">PlayMedia(special://profile/addon_data/skin.estuary.palantir/video_especial.mp4,1)</onstart>',
     '<onstart condition="!Skin.HasSetting(SinVideoIntro) + String.IsEqual(window(startup).Property(video_exists),true)">PlayMedia(special://profile/addon_data/skin.estuary.palantir/video_especial.mp4,1)</onstart>'),
    ('<onstart condition="String.IsEmpty(Addon.SettingStr(plugin.video.palantir3,video_intro)) | !String.IsEqual(window(startup).Property(video_exists),true)">PlayMedia(special://skin/extras/video.mp4,1)</onstart>',
     '<onstart condition="!Skin.HasSetting(SinVideoIntro) + !String.IsEqual(window(startup).Property(video_exists),true)">PlayMedia(special://skin/extras/video.mp4,1)</onstart>'),
])
s = (X / "Startup.xml").read_text(encoding="utf-8")
s = s.replace('  <onload condition="$EXP[PalantirIsEnabled]">RunScript(plugin.video.palantir3, None, &amp;update=)</onload>\n', "")
s, n = re.subn(r'\n\s*<control type="group" description="debug">.*?</control>\s*</control>(\s*</controls>)', r'\1', s, flags=re.S)
assert n == 1
(X / "Startup.xml").write_text(s, encoding="utf-8")
edit("xml/Includes.xml", [
    ("Integer.IsGreater(Skin.TimerElapsedSecs(splashtimer),120) + !String.IsEqual(Window(startup).Property(P3Updated),true)",
     "Integer.IsGreater(Skin.TimerElapsedSecs(splashtimer),120)"),
])

# --- Lista de selección que solo usaba Palantir3 (no se usa en ninguna ventana)
s = (X / "Includes.xml").read_text(encoding="utf-8")
s, n = re.subn(r'\t<include name="ListLayoutPalantir">.*?\n\t</include>\n', "", s, count=1, flags=re.S)
assert n == 1
(X / "Includes.xml").write_text(s, encoding="utf-8")
s = (X / "Includes_DialogSelect.xml").read_text(encoding="utf-8")
s, n = re.subn(r'[ \t]*<!-- <include content="ListLayoutPalantir" >.*?-->\n', "", s, count=1, flags=re.S)
(X / "Includes_DialogSelect.xml").write_text(s, encoding="utf-8")

# --- Menú contextual: se usa el de Kodi/Nebula
edit("xml/DialogContextMenu.xml", [
    ('\t<onload condition="$EXP[IsPalantir] + !Skin.HasSetting(contextEstiloPalantir)">RunScript(plugin.video.palantir3, None, &contextMenu=$INFO[Window(home).Property(Control_HasFocusFP)])</onload>\n', ""),
])

# --- Ficha: «Más como esta» de Nebula en lugar del reparto de Palantir3
edit("xml/DialogVideoInfo.xml", [
    ("\t<onunload>RunScript(plugin.video.palantir3, None, &infoExtra=clear)</onunload>\n", ""),
    ('<content target="videos">plugin://plugin.video.palantir3/?&infoExtra=$INFO[ListItem.UniqueID(tmdb)]_$INFO[ListItem.DBTYPE]</content>',
     '<content target="videos">plugin://plugin.video.nebulaflix/?nb=related&amp;limit=20&amp;ref=$INFO[ListItem.FileNameAndPath]</content>'),
    ("<onclick>ReplaceWindow(Videos,plugin://plugin.video.palantir3/?&findByActor=$INFO[ListItem.Property(actorID)],return)</onclick>",
     '<onclick condition="Container(100901).ListItem.IsFolder">ActivateWindow(Videos,$ESCINFO[Container(100901).ListItem.FileNameAndPath],return)</onclick>\n'
     '\t\t\t\t\t\t\t<onclick condition="!Container(100901).ListItem.IsFolder">PlayMedia($ESCINFO[Container(100901).ListItem.FileNameAndPath])</onclick>'),
])
s = (X / "DialogVideoInfo.xml").read_text(encoding="utf-8")
# las tarjetas pasan de foto de actor a póster del título, y del «rol» al año
blk_start = s.index('<control type="fixedlist" id="100901">')
blk_end = s.index("</control>", s.index("<content target=\"videos\">plugin://plugin.video.nebulaflix/", blk_start))
blk = s[blk_start:blk_end]
blk = blk.replace('fallback="DefaultUser.png"', 'fallback="DefaultVideo.png"')
blk = blk.replace("$INFO[ListItem.Art(thumb)]", "$INFO[ListItem.Art(poster)]")
blk = blk.replace("$INFO[ListItem.Property(rol)]", "$INFO[ListItem.Year]")
s = s[:blk_start] + blk + s[blk_end:]
# botón «Trakt Rating» de Palantir3
s, n = re.subn(r'\n[ \t]*<include content="boton_info" condition="ListItem.Property\(P3Titulo\)">.*?</include>\n', "\n", s, count=1, flags=re.S)
assert n == 1
(X / "DialogVideoInfo.xml").write_text(s, encoding="utf-8")

# --- Barra «Ahora en…» durante la reproducción
edit("xml/Custom_1109_TopBarOverlay.xml", [
    ("\t<onload>RunScript(plugin.video.palantir3, None, &infoExtra=$VAR[tmdb_id]_$VAR[VideoPlayer.DBTYPE])</onload>\n", ""),
    ("\t<onunload>RunScript(plugin.video.palantir3, None, &infoExtra=clear)</onunload>\n", ""),
])

# --- Búsqueda
edit("xml/Custom_1107_SearchDialog.xml", [
    ("<label>Buscar Peliculas En Palantir</label>", "<label>Buscar películas en Nebula</label>"),
    ("<label>Buscar Series En Palantir</label>", "<label>Buscar series en Nebula</label>"),
    ("<onclick>ActivateWindow(Videos,$VAR[p3BusquedaPelisGeneral],return)</onclick>",
     '<onclick>ActivateWindow(Videos,"plugin://plugin.video.nebula/?action=search_menu&amp;media=movie",return)</onclick>'),
    ("<onclick>ActivateWindow(Videos,$VAR[p3BusquedaSeriesGeneral],return)</onclick>",
     '<onclick>ActivateWindow(Videos,"plugin://plugin.video.nebula/?action=search_menu&amp;media=series",return)</onclick>'),
    ("<onclick condition=\"System.AddonIsEnabled(plugin.video.youtube)\">RunScript(plugin.video.palantir3, None, &searchYou=)</onclick>",
     '<onclick condition="System.AddonIsEnabled(plugin.video.youtube)">ActivateWindow(Videos,"plugin://plugin.video.youtube/kodion/search/input/",return)</onclick>'),
], count=0)
s = (X / "Custom_1107_SearchDialog.xml").read_text(encoding="utf-8")
s = s.replace("\t\t\t\t\t\t<onclick>ClearProperty(p3_play,Home)</onclick>\n", "")
(X / "Custom_1107_SearchDialog.xml").write_text(s, encoding="utf-8")

# --- Ajustes: acceso a los ajustes de Nebula
s = (X / "Settings.xml").read_text(encoding="utf-8")
i = s.index("<label>Ajustes de Palantir</label>")
a = s.rfind("<item", 0, i)
b = s.index("</item>", i)
item = s[a:b]
item = re.sub(r"<icon>[^<]*</icon>", "<icon>special://home/addons/plugin.video.nebula/icon.png</icon>", item)
item = item.replace("<label>Ajustes de Palantir</label>", "<label>Ajustes de Nebula</label>")
item = re.sub(r"\s*<!-- <icon>[^<]*</icon> -->", "", item)
s = s[:a] + item + s[b:]
(X / "Settings.xml").write_text(s, encoding="utf-8")

# --- Versión en la pantalla de información
edit("xml/Includes_Home.xml", [
    ("<label>Estuary Palantir v: $INFO[System.AddonVersion(skin.estuary.palantir)]</label>",
     "<label>NebulaFlix v: $INFO[System.AddonVersion(skin.estuary.palantir)]</label>"),
    ("<label>Palantir3 v: $INFO[System.AddonVersion(plugin.video.palantir3)]</label>",
     "<label>Nebula v: $INFO[System.AddonVersion(plugin.video.palantir3)] · Filas v: $INFO[System.AddonVersion(plugin.video.nebulaflix)]</label>"),
])

# --- Ajustes de la skin: «Siguiente episodio» depende del ajuste de Nebula
edit("xml/SkinSettings.xml", [
    ("Addon.SettingBool(plugin.video.palantir3, NextEpisode)", "Addon.SettingBool(plugin.video.nebula, upnext)"),
])

# --- Variables: etiquetas y calidad con datos estándar de Kodi (Nebula los rellena)
s = (X / "Variables.xml").read_text(encoding="utf-8")
s = re.sub(r"\n\s*<value condition=\"ListItem.Property\(P3NewEpisodes\)\">Nuevo</value>[ \t]*", "", s)
s, n = re.subn(r'<variable name="iconVideoInfoline">.*?</variable>',
               '''<variable name="iconVideoInfoline">
        <value condition="String.IsEqual(ListItem.HdrType,dolbyvision)">vision.png</value>
        <value condition="String.IsEqual(ListItem.VideoResolution,8K)">8kc.png</value>
        <value condition="String.IsEqual(ListItem.VideoResolution,4K)">4k.png</value>
        <value condition="String.IsEqual(ListItem.VideoResolution,1080)">1080p.png</value>
        <value condition="String.IsEqual(ListItem.VideoResolution,720)">hd.png</value>
        <value condition="!String.IsEmpty(ListItem.VideoResolution)">sd.png</value>
        <value></value>
    </variable>''', s, count=1, flags=re.S)
assert n == 1
for name in ("P3SelectVideo", "P3SelectAudio"):
    s, n = re.subn(r'\n?\t<variable name="%s">.*?</variable>' % name, "", s, count=1, flags=re.S)
    assert n == 1, name
s = s.replace(
    '<value condition="String.IsEqual(ListItem.DBType,movie) + ListItem.IsResumable + !String.IsEmpty(Window(Home).Property(p3Info_resume_time))">',
    '<value condition="false">')
(X / "Variables.xml").write_text(s, encoding="utf-8")
print("paso 1 ok")
