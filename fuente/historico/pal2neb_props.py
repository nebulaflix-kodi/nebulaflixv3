"""Paso 3: propiedades que rellenaba Palantir3 -> datos estándar de Kodi que da Nebula."""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
X = ROOT / "xml"

# Variables que ya no usa nadie
s = (X / "Variables.xml").read_text(encoding="utf-8")
for name in ("P3SelectIdioma", "P3SelectHDRT", "P3SelectRemux", "P3Select3D", "P3SelectImax"):
    s, n = re.subn(r'\n?\t<variable name="%s">.*?</variable>' % name, "", s, count=1, flags=re.S)
    assert n <= 1, name
s = s.replace("String.Contains(Container.FolderPath,P3ReloadSeriesSeguimiento) | String.Contains(Container.FolderPath,P3ReloadPeliculasNoFinalizadas)",
              "String.Contains(Container.FolderPath,nb=continue)")
s = s.replace('        <value condition="false">Reanudar en $INFO[Window(Home).Property(p3Info_resume_time)]</value>\n', "")
s = s.replace("ListItem.IsResumable + String.IsEmpty(Window(Home).Property(p3Info_resume_time))", "ListItem.IsResumable")
(X / "Variables.xml").write_text(s, encoding="utf-8")

PLAYER_FILES = {"Custom_1109_TopBarOverlay.xml", "VideoOSD.xml", "DialogSeekBar.xml", "DialogFullScreenInfo.xml"}
# p3Info_* (las ponía Palantir3 consultando TMDb) -> información que trae el elemento
INFO_LI = {
    "director": "ListItem.Director", "cast": "ListItem.Cast", "tagline": "ListItem.Tagline",
    "production_countries": "ListItem.Country", "productora_name": "ListItem.Studio", "status": "ListItem.Status",
    "budget": "ListItem.Property(Budget)", "revenue": "ListItem.Property(revenue)",
    "created_by": "ListItem.Property(Creator)", "productora_logo": "ListItem.Property(StudioLogo)",
    "totalSeasons": "ListItem.Property(TotalSeasons)", "totalEpisodes": "ListItem.Property(TotalEpisodes)",
    "p3TotalSeasons": "ListItem.Property(TotalSeasons)", "p3TotalEpisodes": "ListItem.Property(TotalEpisodes)",
    "watchedEpisodes": "ListItem.Property(WatchedEpisodes)", "resume_time": "ListItem.Property(ResumeTime)", "extraET": "ListItem.Property(NebulaExtra)",
}
INFO_VP = {
    "director": "VideoPlayer.Director", "cast": "VideoPlayer.Cast", "tagline": "VideoPlayer.Tagline",
    "production_countries": "VideoPlayer.Country", "productora_name": "VideoPlayer.Studio",
    "status": "Window(home).Property(NebulaFlix.Estado)", "created_by": "VideoPlayer.Writer",
    "productora_logo": "Window(home).Property(NebulaFlix.LogoProductora)",
    "budget": "Window(home).Property(NebulaFlix.Presupuesto)", "revenue": "Window(home).Property(NebulaFlix.Recaudacion)",
    "totalSeasons": "VideoPlayer.Season", "totalEpisodes": "VideoPlayer.Episode",
    "p3TotalSeasons": "VideoPlayer.Season", "p3TotalEpisodes": "VideoPlayer.Episode",
    "watchedEpisodes": "VideoPlayer.Episode", "resume_time": "Player.Time",
    "extraET": "Window(home).Property(NebulaFlix.Extra)",
}
LI = r"((?:\$PARAM\[objeto\]|Container\(\d+\)\.ListItem|ListItem|Listitem))"
PROP = [
    (LI + r"\.Property\(P3TotalSeasons\)", r"\1.Property(TotalSeasons)"),
    (LI + r"\.Property\(P3TotalEpisodes\)", r"\1.Property(TotalEpisodes)"),
    (LI + r"\.Property\(P3NumEpisodes\)", r"\1.Property(TotalEpisodes)"),
    (LI + r"\.Property\(P3\.?Titulo\)", r"\1.Title"),
    (LI + r"\.Property\(P3Calidad\)", r"\1.VideoResolution"),
    (LI + r"\.Property\(P3IdiomaStr\)", r"\1.AudioLanguage"),
    (LI + r"\.Property\(P3IdiomaIco\)", r"\1.AudioLanguage"),
    (LI + r"\.Property\(P3Categoria\)", r"\1.Property(Categoria)"),
]
total = 0
for p in sorted(X.glob("*.xml")):
    if p.name == "script-skinshortcuts-includes.xml":
        continue
    s = p.read_text(encoding="utf-8")
    o = s
    for a, b in PROP:
        s = re.sub(a, b, s)
    table = INFO_VP if p.name in PLAYER_FILES else INFO_LI

    def info(m):
        return table[m.group(1)]
    s = re.sub(r"Window\([Hh]ome\)\.Property\(p3Info_([A-Za-z_]+)\)", info, s)
    if s != o:
        total += 1
        p.write_text(s, encoding="utf-8")
print("ficheros cambiados:", total)
left = []
for p in sorted(X.glob("*.xml")):
    if p.name == "script-skinshortcuts-includes.xml":
        continue
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if re.search(r"P3[A-Z]|p3[A-Z_]|p3Info", l):
            left.append(f"{p.name}:{i}: {l.strip()[:150]}")
print("restos P3/p3:", len(left))
print("\n".join(left[:40]))
