"""Paso 2: menú principal, widgets y selector de widgets con Nebula."""
import re
import sys
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

ROOT = Path(sys.argv[1])
H = "plugin://plugin.video.nebulaflix/?"
NB = "plugin://plugin.video.nebula/"
LIM = "&limit=$VAR[VARnumItemsWidgets]"
RELOAD = "&reload=$INFO[Window(home).Property(NebulaFlix.Reload)]"
# el resto de filas se renuevan cada hora (el servicio del complemento cambia esta propiedad)
REFRESH = "&refresh=$INFO[Window(home).Property(NebulaFlix.Catalogo)]"


def q(s):
    return quote(s, safe="")


def L(media, sort, **kw):
    extra = "".join(f"&{k}={q(v)}" for k, v in kw.items())
    return f"nb=list&media={media}&sort={sort}{extra}"


# clave, nombre, consulta del complemento de filas, ¿se recarga al acabar un vídeo?
W = [
    # Películas (categoría «Película» de Nebula)
    ("PeliculasNovedades", "Películas · Novedades", L("movie", "recent", category="Película"), False),
    ("PeliculasPopulares", "Películas · Lo más visto", L("movie", "popular", category="Película"), False),
    ("PeliculasValoradas", "Películas · Mejor valoradas", L("movie", "rating", category="Película"), False),
    ("PeliculasNoFinalizadas", "Películas · Seguir viendo", "nb=continue&only=movie", True),
    ("Peliculas4K", "Películas · En 4K", L("movie", "popular", quality="4k"), False),
    ("PeliculasRandom", "Sorpréndeme · Películas", "nb=random&media=movie", False),
    # Series (categoría «General»)
    ("SeriesNuevas", "Series · Novedades", L("series", "recent", category="General"), False),
    ("SeriesPopulares", "Series · Lo más visto", L("series", "popular", category="General"), False),
    ("SeriesValoradas", "Series · Mejor valoradas", L("series", "rating", category="General"), False),
    ("SeriesSeguimiento", "Series · Seguir viendo", "nb=continue&only=episode", True),
    ("SeriesRandom", "Sorpréndeme · Series", "nb=random&media=series", False),
    # Dibujos
    ("DibujosNovedades", "Películas de dibujos · Novedades", L("movie", "recent", category="Dibujo"), False),
    ("DibujosPopulares", "Películas de dibujos · Lo más visto", L("movie", "popular", category="Dibujo"), False),
    ("SerieDibujosNuevas", "Series de dibujos · Novedades", L("series", "recent", category="Dibujo"), False),
    ("SerieDibujosPopulares", "Series de dibujos · Lo más visto", L("series", "popular", category="Dibujo"), False),
    # Anime
    ("AnimeNovedades", "Películas anime · Novedades", L("movie", "recent", category="Anime"), False),
    ("AnimePopulares", "Películas anime · Lo más visto", L("movie", "popular", category="Anime"), False),
    ("SerieAnimeNuevas", "Series anime · Novedades", L("series", "recent", category="Anime"), False),
    ("SerieAnimePopulares", "Series anime · Lo más visto", L("series", "popular", category="Anime"), False),
    # Documentales
    ("DocumentalesNovedades", "Documentales · Novedades", L("movie", "recent", category="Documental"), False),
    ("DocumentalesPopulares", "Documentales · Lo más visto", L("movie", "popular", category="Documental"), False),
    ("SerieDocumentalNuevas", "Series documentales · Novedades", L("series", "recent", category="Documental"), False),
    # Música
    ("MusicaNovedades", "Música · Novedades", L("movie", "recent", category="Música"), False),
    ("MusicaPopulares", "Música · Lo más visto", L("movie", "popular", category="Música"), False),
    # Mi lista
    ("MiListaPeliculas", "Mi lista · Películas", "nb=mylist&only=movie", True),
    ("MiListaSeries", "Mi lista · Series", "nb=mylist&only=tvshow", True),
    # Top 10 (lo más visto del catálogo)
    ("Top10Peliculas", "[B]Top 10[/B] · Películas más vistas hoy", L("movie", "popular") + "&top=10", False),
    ("Top10Series", "[B]Top 10[/B] · Series más vistas hoy", L("series", "popular") + "&top=10", False),
    # Destacado de Inicio (mezcla al azar según los ajustes de la skin)
    ("Random", "Descubre", "nb=spotlight", False),
    # Géneros de películas (nombres tal cual están en el catálogo de Nebula)
    ("PeliculasAccion", "Películas · Acción", L("movie", "popular", category="Película", genre="Acción"), False),
    ("PeliculasComedia", "Películas · Comedia", L("movie", "popular", category="Película", genre="Comedia"), False),
    ("PeliculasTerror", "Películas · Terror", L("movie", "popular", category="Película", genre="Terror"), False),
    ("PeliculasCienciaFiccion", "Películas · Ciencia ficción", L("movie", "popular", category="Película", genre="Ciencia ficción"), False),
    ("PeliculasSuspense", "Películas · Suspense", L("movie", "popular", category="Película", genre="Suspense"), False),
    ("PeliculasDrama", "Películas · Drama", L("movie", "popular", category="Película", genre="Drama"), False),
    ("PeliculasRomance", "Películas · Romance", L("movie", "popular", category="Película", genre="Romance"), False),
    ("PeliculasAventura", "Películas · Aventura", L("movie", "popular", category="Película", genre="Aventura"), False),
    ("PeliculasFamilia", "Películas · Para toda la familia", L("movie", "popular", genre="Familia"), False),
    ("PeliculasBelicas", "Películas · Bélicas e historia", L("movie", "popular", category="Película", genre="Bélica"), False),
    ("PeliculasWestern", "Películas · Western", L("movie", "popular", category="Película", genre="Western"), False),
    # Géneros de series
    ("SeriesSciFi", "Series · Ciencia ficción y fantasía", L("series", "popular", category="General", genre="Sci-Fi & Fantasy"), False),
    ("SeriesAccion", "Series · Acción y aventura", L("series", "popular", category="General", genre="Action & Adventure"), False),
    ("SeriesCrimen", "Series · Crimen", L("series", "popular", category="General", genre="Crimen"), False),
    ("SeriesDrama", "Series · Drama", L("series", "popular", category="General", genre="Drama"), False),
    ("SeriesComedia", "Series · Comedia", L("series", "popular", category="General", genre="Comedia"), False),
    ("SeriesMisterio", "Series · Misterio", L("series", "popular", category="General", genre="Misterio"), False),
    # Carpetas de Nebula (géneros, décadas y sagas): se muestran como carátulas que abren la lista
    ("PeliculasGeneros", "Películas · Géneros", "nb=facet&media=movie&field=genre&folders=1", False),
    ("PeliculasDecadas", "Películas · Por décadas", "nb=facet&media=movie&field=decade&folders=1", False),
    ("Sagas", "Sagas y colecciones", "nb=facet&media=movie&field=collection&folders=1", False),
    ("SeriesGeneros", "Series · Géneros", "nb=facet&media=series&field=genre&folders=1", False),
    # Más filas de secciones
    ("SerieDocumentalPopulares", "Series documentales · Lo más visto", L("series", "popular", category="Documental"), False),
    ("DibujosValoradas", "Películas de dibujos · Mejor valoradas", L("movie", "rating", category="Dibujo"), False),
    ("AnimeValoradas", "Series anime · Mejor valoradas", L("series", "rating", category="Anime"), False),
    ("MusicaValoradas", "Música · Mejor valoradas", L("movie", "rating", category="Música"), False),
    ("SeguirViendo", "Seguir viendo", "nb=continue", True),
    ("Peliculas4KNovedades", "4K · Recién llegadas", L("movie", "recent", quality="4k"), False),
    # --- Ampliación 2.5: más géneros por sección (nombres tal cual en el catálogo de Nebula)
    ("MiListaTodo", "Mi lista", "nb=mylist", True),
    ("PeliculasCrimen", "Películas · Crimen", L("movie", "popular", category="Película", genre="Crimen"), False),
    ("PeliculasFantasia", "Películas · Fantasía", L("movie", "popular", category="Película", genre="Fantasía"), False),
    ("PeliculasMisterio", "Películas · Misterio", L("movie", "popular", category="Película", genre="Misterio"), False),
    ("PeliculasHistoria", "Películas · Historia", L("movie", "popular", category="Película", genre="Historia"), False),
    ("SeriesFamilia", "Series · Para toda la familia", L("series", "popular", category="General", genre="Familia"), False),
    ("SeriesBelicas", "Series · Bélicas y política", L("series", "popular", category="General", genre="War & Politics"), False),
    ("SeriesWestern", "Series · Western", L("series", "popular", category="General", genre="Western"), False),
    ("SeriesTelenovelas", "Series · Telenovelas", L("series", "popular", category="General", genre="Soap"), False),
    ("SeriesRealities", "Realities", L("series", "popular", category="Reality"), False),
    ("SerieDibujosValoradas", "Series de dibujos · Mejor valoradas", L("series", "rating", category="Dibujo"), False),
    ("DibujosFamilia", "Dibujos · Para toda la familia", L("movie", "popular", category="Dibujo", genre="Familia"), False),
    ("DibujosComedia", "Dibujos · Comedia", L("movie", "popular", category="Dibujo", genre="Comedia"), False),
    ("DibujosAventura", "Dibujos · Aventura", L("movie", "popular", category="Dibujo", genre="Aventura"), False),
    ("DibujosFantasia", "Dibujos · Fantasía", L("movie", "popular", category="Dibujo", genre="Fantasía"), False),
    ("DibujosAccion", "Dibujos · Acción", L("movie", "popular", category="Dibujo", genre="Acción"), False),
    ("DibujosCienciaFiccion", "Dibujos · Ciencia ficción", L("movie", "popular", category="Dibujo", genre="Ciencia ficción"), False),
    ("DibujosMusicales", "Dibujos · Musicales", L("movie", "popular", category="Dibujo", genre="Música"), False),
    ("SerieDibujosInfantiles", "Series infantiles", L("series", "popular", category="Dibujo", genre="Kids"), False),
    ("SerieDibujosComedia", "Series de dibujos · Comedia", L("series", "popular", category="Dibujo", genre="Comedia"), False),
    ("AnimePeliculasValoradas", "Películas anime · Mejor valoradas", L("movie", "rating", category="Anime"), False),
    ("AnimeAccion", "Anime · Acción", L("movie", "popular", category="Anime", genre="Acción"), False),
    ("AnimeFantasia", "Anime · Fantasía", L("movie", "popular", category="Anime", genre="Fantasía"), False),
    ("AnimeCienciaFiccion", "Anime · Ciencia ficción", L("movie", "popular", category="Anime", genre="Ciencia ficción"), False),
    ("AnimeAventura", "Anime · Aventura", L("movie", "popular", category="Anime", genre="Aventura"), False),
    ("AnimeDrama", "Anime · Drama", L("movie", "popular", category="Anime", genre="Drama"), False),
    ("AnimeComedia", "Anime · Comedia", L("movie", "popular", category="Anime", genre="Comedia"), False),
    ("AnimeRomance", "Anime · Romance", L("movie", "popular", category="Anime", genre="Romance"), False),
    ("AnimeTerror", "Anime · Terror", L("movie", "popular", category="Anime", genre="Terror"), False),
    ("SerieAnimeSciFi", "Series anime · Ciencia ficción y fantasía", L("series", "popular", category="Anime", genre="Sci-Fi & Fantasy"), False),
    ("SerieAnimeAccion", "Series anime · Acción y aventura", L("series", "popular", category="Anime", genre="Action & Adventure"), False),
    ("DocumentalesValorados", "Documentales · Mejor valorados", L("movie", "rating", category="Documental"), False),
    ("SerieDocumentalValoradas", "Series documentales · Mejor valoradas", L("series", "rating", category="Documental"), False),
    ("DocumentalesMusica", "Documentales · Música", L("movie", "popular", category="Documental", genre="Música"), False),
    ("DocumentalesHistoria", "Documentales · Historia", L("movie", "popular", category="Documental", genre="Historia"), False),
    ("DocumentalesCrimen", "Documentales · Crimen", L("movie", "popular", category="Documental", genre="Crimen"), False),
    ("SerieDocumentalCrimen", "Series documentales · Crimen real", L("series", "popular", category="Documental", genre="Crimen"), False),
    ("DocumentalesBelicos", "Documentales · Bélicos", L("movie", "popular", category="Documental", genre="Bélica"), False),
    ("Peliculas4KValoradas", "4K · Mejor valoradas", L("movie", "rating", quality="4k"), False),
    ("K4Accion", "4K · Acción", L("movie", "popular", quality="4k", genre="Acción"), False),
    ("K4CienciaFiccion", "4K · Ciencia ficción", L("movie", "popular", quality="4k", genre="Ciencia ficción"), False),
    ("K4Aventura", "4K · Aventura", L("movie", "popular", quality="4k", genre="Aventura"), False),
    ("K4Terror", "4K · Terror", L("movie", "popular", quality="4k", genre="Terror"), False),
    ("K4Comedia", "4K · Comedia", L("movie", "popular", quality="4k", genre="Comedia"), False),
    ("K4Drama", "4K · Drama", L("movie", "popular", quality="4k", genre="Drama"), False),
    ("K4Fantasia", "4K · Fantasía", L("movie", "popular", quality="4k", genre="Fantasía"), False),
    ("K4Suspense", "4K · Suspense", L("movie", "popular", quality="4k", genre="Suspense"), False),
    ("K4Crimen", "4K · Crimen", L("movie", "popular", quality="4k", genre="Crimen"), False),
    ("K4Dibujos", "4K · Dibujos", L("movie", "popular", quality="4k", category="Dibujo"), False),
    ("K4Anime", "4K · Anime", L("movie", "popular", quality="4k", category="Anime"), False),
    # Sorpréndeme: títulos al azar entre los más vistos de cada tipo (se renuevan cada hora)
    ("AzarDibujos", "Sorpréndeme · Dibujos", "nb=shuffle&media=movie&sort=popular&category=Dibujo", False),
    ("AzarSerieDibujos", "Sorpréndeme · Series de dibujos", "nb=shuffle&media=series&sort=popular&category=Dibujo", False),
    ("AzarAnime", "Sorpréndeme · Anime", "nb=shuffle&media=series&sort=popular&category=Anime", False),
    ("AzarAnimePeliculas", "Sorpréndeme · Películas anime", "nb=shuffle&media=movie&sort=popular&category=Anime", False),
    ("AzarDocumentales", "Sorpréndeme · Documentales", "nb=shuffle&media=movie&sort=popular&category=Documental", False),
    ("AzarAccion", "Sorpréndeme · Acción", "nb=shuffle&media=movie&sort=popular&category=" + q("Película") + "&genre=" + q("Acción"), False),
    ("AzarComedia", "Sorpréndeme · Comedia", "nb=shuffle&media=movie&sort=popular&category=" + q("Película") + "&genre=Comedia", False),
    ("AzarTerror", "Sorpréndeme · Terror", "nb=shuffle&media=movie&sort=popular&category=" + q("Película") + "&genre=Terror", False),
    ("AzarJoyas", "Sorpréndeme · Joyas bien valoradas", "nb=shuffle&media=movie&sort=rating&category=" + q("Película"), False),
    ("Azar4K", "Sorpréndeme · En 4K", "nb=shuffle&media=movie&sort=popular&quality=4k", False),
    # Estrenos: por fecha de estreno (no de llegada a Nebula), lo leen de su catálogo
    ("Estrenos", "Estrenos de cine", "nb=estrenos&media=movie&category=" + q("Película"), False),
    ("SeriesEstrenos", "Series · Estrenos", "nb=estrenos&media=series&category=General", False),
    ("EstrenosSerieDibujos", "Estrenos · Series de dibujos", "nb=estrenos&media=series&category=" + q("Dibujo"), False),
    ("EstrenosDibujos", "Estrenos · Películas de dibujos", "nb=estrenos&media=movie&category=" + q("Dibujo"), False),
    ("EstrenosAnime", "Estrenos · Anime", "nb=estrenos&media=series&category=" + q("Anime"), False),
    ("EstrenosAnimePeliculas", "Estrenos · Películas anime", "nb=estrenos&media=movie&category=" + q("Anime"), False),
    ("EstrenosDocumentales", "Estrenos · Documentales", "nb=estrenos&media=movie&category=" + q("Documental"), False),
    ("EstrenosSerieDocumentales", "Estrenos · Series documentales", "nb=estrenos&media=series&category=" + q("Documental"), False),
    ("Estrenos4K", "Estrenos · En 4K", "nb=estrenos&media=movie&quality=" + q("4k"), False),
    ("EstrenosAccion", "Estrenos · Acción", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Acción"), False),
    ("EstrenosComedia", "Estrenos · Comedia", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Comedia"), False),
    ("EstrenosDrama", "Estrenos · Drama", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Drama"), False),
    ("EstrenosTerror", "Estrenos · Terror", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Terror"), False),
    ("EstrenosSuspense", "Estrenos · Suspense", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Suspense"), False),
    ("EstrenosCienciaFiccion", "Estrenos · Ciencia ficción", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Ciencia ficción"), False),
    ("EstrenosRomance", "Estrenos · Romance", "nb=estrenos&media=movie&category=" + q("Película") + "&genre=" + q("Romance"), False),
]
WD = {k: (n, p, r) for k, n, p, r in W}

ROOTS = {
    "Peliculas": NB + "?action=movies",
    "Series": NB + "?action=series",
    "Dibujos": NB + "?action=list&media=movie&sort=popular&category=Dibujo",
    "Anime": NB + "?action=list&media=series&sort=popular&category=Anime",
    "Documentales": NB + "?action=list&media=movie&sort=popular&category=Documental",
    "Musica": NB + "?action=list&media=movie&sort=popular&category=" + q("Música"),
    "MiLista": NB + "?action=mylist",
    "Top10": NB + "?action=list&media=movie&sort=popular",
    "Inicio": NB + "?action=",
    "Especiales": NB + "?action=facet&media=movie&field=collection",
    "Buscar": NB + "?action=search_menu",
    "Cuatrok": NB + "?action=list&media=movie&sort=recent&quality=4k",
    "Estrenos": NB + "?action=list&media=movie&sort=year&category=" + q("Película"),
    "Sorprendeme": NB + "?action=random&media=movie",
    "Descubre": NB + "?action=random&media=series",
}


def path(k):
    n, p, r = WD[k]
    if "&top=" in p:
        p = p.replace("&top=10", "&limit=10")
        return escape(H + p + (RELOAD if r else REFRESH))
    return escape(H + p + LIM + (RELOAD if r else REFRESH))


# ---------------------------------------------------------------- Includes_Nebula.xml
out = ['<?xml version="1.0" encoding="UTF-8"?>', "<includes>",
       "    <!-- Rutas y nombres de los widgets de Nebula (complemento NebulaFlix · Filas) -->"]
for k, n, p, r in W:
    out.append(f'    <variable name="nbName{k}">\n        <value>{escape(n)}</value>\n    </variable>')
    out.append(f'    <variable name="nbPath{k}">\n        <value>{path(k)}</value>\n    </variable>')
for k, u in ROOTS.items():
    out.append(f'    <variable name="nb{k}">\n        <value>{escape(u)}</value>\n    </variable>')
out += [
    "    <!-- Idioma del audio (lo rellena Nebula con la información del mejor enlace) -->",
    '    <variable name="NebulaIdiomaIco">',
    '        <value condition="String.IsEqual(ListItem.AudioLanguage,spa)">esp</value>',
    '        <value condition="String.IsEqual(ListItem.AudioLanguage,eng)">eng</value>',
    '        <value condition="!String.IsEmpty(ListItem.AudioLanguage)">multi</value>',
    "    </variable>",
    "</includes>",
]
(ROOT / "xml" / "Includes_Nebula.xml").write_text("\n".join(out) + "\n", encoding="utf-8")
(ROOT / "xml" / "Includes_Palantir3.xml").unlink()
inc = (ROOT / "xml" / "Includes.xml").read_text(encoding="utf-8")
inc = inc.replace('<include file="Includes_Palantir3.xml"/>', '<include file="Includes_Nebula.xml"/>')
(ROOT / "xml" / "Includes.xml").write_text(inc, encoding="utf-8")

# ---------------------------------------------------------------- mainmenu.DATA.xml
MENU = [
    # label, defaultID, icono, acción, visible
    ("Inicio", "menunebulahome", "home", "Inicio", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Estrenos", "menunebulaestrenos", "especial", "Estrenos", "System.AddonIsEnabled(plugin.video.nebula) + !Skin.HasSetting(OcultarWidgetEstrenos)"),
    ("Películas", "menunebulapeliculas", "peliculas", "Peliculas", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Series", "menunebulaseries", "series", "Series", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Dibujos", "menunebuladibujos", "dibujos", "Dibujos", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Anime", "menunebulaanime", "anime", "Anime", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Documentales", "menunebuladocumentales", "documentales", "Documentales", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("4K", "menunebula4k", "4k", "Cuatrok", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Sorpréndeme", "menunebulasorprendeme", "sorprendeme", "Sorprendeme", "System.AddonIsEnabled(plugin.video.nebula) + !Skin.HasSetting(OcultarWidgetSorprendeme)"),
    ("Descubre", "menunebuladescubre", "descubre", "Descubre", "System.AddonIsEnabled(plugin.video.nebula)"),
    ("Mi lista", "menunebulamilista", "favoritos2", "MiLista", "System.AddonIsEnabled(plugin.video.nebula) + !Skin.HasSetting(OcultarWidgetMiLista)"),
]
m = ["<?xml version='1.0' encoding='UTF-8'?>", "<shortcuts>"]
for lab, did, ico, root, vis in MENU:
    m += ["    <shortcut>", f"        <label>{lab}</label>", "        <label2>Common Shortcut</label2>",
          f"        <defaultID>{did}</defaultID>", f"        <icon>NebulaFlix/iconsmenu/{ico}.png</icon>",
          f'        <action>ActivateWindow(Videos,"{escape(ROOTS[root])}",return)</action>',
          f"        <visible>{vis}</visible>", "    </shortcut>"]
m += ["    <shortcut>", "        <label>Complementos</label>", "        <label2>Common Shortcut</label2>",
      "        <defaultID>addons</defaultID>", "        <icon>NebulaFlix/iconsmenu/addons.png</icon>",
      "        <action>ActivateWindow(1100)</action>", "    </shortcut>", "</shortcuts>"]
(ROOT / "shortcuts" / "mainmenu.DATA.xml").write_text("\n".join(m) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- overrides.xml
ov = (ROOT / "shortcuts" / "overrides.xml").read_text(encoding="utf-8")


def node_widgets(did, node_label, node_name, keys, extra=""):
    lines = [f'        <widgetdefaultnode labelID="{did}" label="{node_label}" path="nebula" target="videos">{node_name}</widgetdefaultnode>']
    for i, k in enumerate(keys, 1):
        lines += [
            f'        <propertydefault labelID="{did}" property="widget.{i}">Addon</propertydefault>',
            f'        <propertydefault labelID="{did}" property="widgetType.{i}">movies</propertydefault>',
            f'        <propertydefault labelID="{did}" property="widgetTarget.{i}">videos</propertydefault>',
            f'        <propertydefault labelID="{did}" property="widgetAspect.{i}">31338</propertydefault>',
            f'        <propertydefault labelID="{did}" property="widgetName.{i}">$VAR[nbName{k}]</propertydefault>',
            f'        <propertydefault labelID="{did}" property="widgetPath.{i}">$VAR[nbPath{k}]</propertydefault>',
        ]
    lines.append(f'        <propertydefault labelID="{did}" property="LOCKED">True</propertydefault>')
    return "\n".join(lines) + extra


defaults = "\n".join([
    "<!--AJUSTES PARA NEBULA-->",
    "    <!--Inicio: lo tuyo, los Top 10 y lo mejor de cada categoría; el título enfocado se ve en grande arriba-->",
    node_widgets("menunebulahome", "PersonalWidgetList", "WidgetInicio",
                 ["SeguirViendo", "MiListaTodo", "Top10Peliculas", "Top10Series", "PeliculasValoradas", "SeriesValoradas",
                  "DibujosValoradas", "SerieDibujosValoradas", "AnimeValoradas", "AnimePeliculasValoradas",
                  "DocumentalesValorados", "Peliculas4KValoradas", "DibujosPopulares", "SerieAnimePopulares",
                  "DocumentalesPopulares", "AzarJoyas"]),
    "    <!--Estrenos: por fecha de estreno, cada tipo en su fila-->",
    node_widgets("menunebulaestrenos", "PersonalWidgetList", "WidgetEstrenos",
                 ["Estrenos", "SeriesEstrenos", "EstrenosDibujos", "EstrenosSerieDibujos", "EstrenosAnime",
                  "EstrenosAnimePeliculas", "EstrenosDocumentales", "EstrenosSerieDocumentales", "Estrenos4K",
                  "EstrenosAccion", "EstrenosComedia", "EstrenosDrama", "EstrenosTerror", "EstrenosSuspense",
                  "EstrenosCienciaFiccion", "EstrenosRomance"]),
    "    <!--Películas-->",
    node_widgets("menunebulapeliculas", "PersonalWidgetList", "WidgetPelis",
                 ["Estrenos", "PeliculasNovedades", "PeliculasNoFinalizadas", "PeliculasPopulares", "PeliculasValoradas",
                  "PeliculasAccion", "PeliculasComedia", "PeliculasDrama", "PeliculasSuspense", "PeliculasTerror",
                  "PeliculasCienciaFiccion", "PeliculasCrimen", "PeliculasRomance", "PeliculasAventura", "PeliculasFantasia",
                  "PeliculasMisterio"]),
    "    <!--Series-->",
    node_widgets("menunebulaseries", "PersonalWidgetList", "WidgetSeries",
                 ["SeriesEstrenos", "SeriesNuevas", "SeriesSeguimiento", "SeriesPopulares", "SeriesValoradas", "SeriesDrama", "SeriesCrimen",
                  "SeriesComedia", "SeriesMisterio", "SeriesAccion", "SeriesSciFi", "SeriesFamilia", "SeriesBelicas",
                  "SeriesWestern", "SeriesTelenovelas", "SeriesRealities"]),
    "    <!--Dibujos-->",
    node_widgets("menunebuladibujos", "PersonalWidgetList", "WidgetDibus",
                 ["DibujosNovedades", "SerieDibujosNuevas", "DibujosPopulares", "SerieDibujosPopulares", "DibujosValoradas",
                  "SerieDibujosValoradas", "DibujosFamilia", "SerieDibujosInfantiles", "DibujosComedia", "DibujosAventura",
                  "DibujosFantasia", "DibujosAccion", "DibujosCienciaFiccion", "DibujosMusicales", "SerieDibujosComedia"]),
    "    <!--Anime-->",
    node_widgets("menunebulaanime", "PersonalWidgetList", "WidgetAnime",
                 ["SerieAnimeNuevas", "AnimeNovedades", "SerieAnimePopulares", "AnimePopulares", "AnimeValoradas",
                  "AnimePeliculasValoradas", "SerieAnimeSciFi", "SerieAnimeAccion", "AnimeAccion", "AnimeFantasia",
                  "AnimeCienciaFiccion", "AnimeAventura", "AnimeDrama", "AnimeComedia", "AnimeRomance", "AnimeTerror"]),
    "    <!--Documentales-->",
    node_widgets("menunebuladocumentales", "PersonalWidgetList", "WidgetDocumentales",
                 ["DocumentalesNovedades", "SerieDocumentalNuevas", "DocumentalesPopulares", "SerieDocumentalPopulares",
                  "DocumentalesValorados", "SerieDocumentalValoradas", "SerieDocumentalCrimen", "DocumentalesCrimen",
                  "DocumentalesHistoria", "DocumentalesMusica", "DocumentalesBelicos"]),
    "    <!--4K-->",
    node_widgets("menunebula4k", "PersonalWidgetList", "Widget4K",
                 ["Peliculas4KNovedades", "Peliculas4K", "Peliculas4KValoradas", "K4Accion", "K4CienciaFiccion", "K4Aventura",
                  "K4Terror", "K4Comedia", "K4Drama", "K4Fantasia", "K4Suspense", "K4Crimen", "K4Dibujos", "K4Anime"]),
    "    <!--Sorpréndeme-->",
    node_widgets("menunebulasorprendeme", "PersonalWidgetList", "WidgetSorprendeme",
                 ["PeliculasRandom", "SeriesRandom", "AzarJoyas", "AzarDibujos", "AzarSerieDibujos", "AzarAnime",
                  "AzarAnimePeliculas", "AzarDocumentales", "AzarAccion", "AzarComedia", "AzarTerror", "Azar4K"]),
    "    <!--Top 10-->",
    node_widgets("menunebulatop10", "NebulaTop10", "WidgetTop10", ["Top10Peliculas", "Top10Series"],
                 '\n        <propertydefault labelID="menunebulatop10" property="browse">never</propertydefault>'),
    "    <!--Descubre: carrusel a pantalla completa con títulos al azar que pasa solo-->",
    '        <widgetdefaultnode labelID="menunebuladescubre" label="NebulaSpotlight" path="$VAR[nbPathRandom]" target="video">WidgetRandom</widgetdefaultnode>',
    '        <propertydefault labelID="menunebuladescubre" property="LOCKED">True</propertydefault>',
    "    <!--Mi lista: lo que tienes a medias y lo que has guardado en Mi lista de Nebula-->",
    node_widgets("menunebulamilista", "PersonalWidgetList", "WidgetMiLista",
                 ["SeguirViendo", "SeriesSeguimiento", "PeliculasNoFinalizadas", "MiListaPeliculas", "MiListaSeries"]),
    "",
])
a = ov.index("<!--AJUSTES PARA PALANTIR-->")
b = ov.index("    <!-- Additionnal Widgets -->")
ov = ov[:a] + defaults + "\n" + ov[b:]
ov = ov.replace('    <widgetdefault labelID="documentalespalantir" group="mainmenu">widgetDocumentales</widgetdefault>\n', "")

# Selector: secciones para el menú principal
sec = [("Inicio de Nebula", "Inicio", "home"), ("Estrenos", "Estrenos", "especial"), ("Películas", "Peliculas", "peliculas"), ("Series", "Series", "series"),
       ("Dibujos", "Dibujos", "dibujos"), ("Anime", "Anime", "anime"), ("4K", "Cuatrok", "4k"), ("Sorpréndeme", "Sorprendeme", "sorprendeme"),
       ("Música", "Musica", "musica"), ("Sagas y colecciones", "Especiales", "especial"),
       ("Documentales", "Documentales", "documentales"), ("Mi lista", "MiLista", "favoritos2"),
       ("Buscar en Nebula", "Buscar", "buscar")]
g = ['        <node label="Secciones de Nebula">']
for lab, k, ico in sec:
    g.append(f'            <shortcut label="{lab}" type="32014" icon="NebulaFlix/iconsmenu/{ico}.png">ActivateWindow(videos,$VAR[nb{k}],return)</shortcut>')
g.append("        </node>")
a = ov.index('        <node label="Secciones de Palantir">')
b = ov.index("</node>", a) + len("</node>")
ov = ov[:a] + "\n".join(g) + ov[b:]

GROUPS = [
    ("Inicio", "home", ["Random", "SeguirViendo", "MiListaTodo"]),
    ("Estrenos", "especial", ["Estrenos", "SeriesEstrenos", "EstrenosDibujos", "EstrenosSerieDibujos", "EstrenosAnime", "EstrenosAnimePeliculas", "EstrenosDocumentales", "EstrenosSerieDocumentales", "Estrenos4K", "EstrenosAccion", "EstrenosComedia", "EstrenosDrama", "EstrenosTerror", "EstrenosSuspense", "EstrenosCienciaFiccion", "EstrenosRomance"]),
    ("Películas", "peliculas", ["PeliculasNovedades", "PeliculasPopulares", "PeliculasValoradas", "PeliculasNoFinalizadas", "PeliculasRandom"]),
    ("Géneros de películas", "peliculas", ["PeliculasGeneros", "PeliculasAccion", "PeliculasComedia", "PeliculasDrama", "PeliculasSuspense", "PeliculasTerror", "PeliculasCienciaFiccion", "PeliculasCrimen", "PeliculasRomance", "PeliculasAventura", "PeliculasFantasia", "PeliculasMisterio", "PeliculasFamilia", "PeliculasBelicas", "PeliculasHistoria", "PeliculasWestern"]),
    ("Series", "series", ["SeriesNuevas", "SeriesPopulares", "SeriesValoradas", "SeriesSeguimiento", "SeriesRandom", "SeriesRealities"]),
    ("Géneros de series", "series", ["SeriesGeneros", "SeriesDrama", "SeriesCrimen", "SeriesComedia", "SeriesMisterio", "SeriesAccion", "SeriesSciFi", "SeriesFamilia", "SeriesBelicas", "SeriesWestern", "SeriesTelenovelas"]),
    ("Dibujos", "dibujos", ["DibujosNovedades", "DibujosPopulares", "DibujosValoradas", "SerieDibujosNuevas", "SerieDibujosPopulares", "SerieDibujosValoradas", "DibujosFamilia", "SerieDibujosInfantiles", "DibujosComedia", "DibujosAventura", "DibujosFantasia", "DibujosAccion", "DibujosCienciaFiccion", "DibujosMusicales", "SerieDibujosComedia"]),
    ("Anime", "anime", ["AnimeNovedades", "AnimePopulares", "AnimePeliculasValoradas", "SerieAnimeNuevas", "SerieAnimePopulares", "AnimeValoradas", "SerieAnimeSciFi", "SerieAnimeAccion", "AnimeAccion", "AnimeFantasia", "AnimeCienciaFiccion", "AnimeAventura", "AnimeDrama", "AnimeComedia", "AnimeRomance", "AnimeTerror"]),
    ("Documentales", "documentales", ["DocumentalesNovedades", "DocumentalesPopulares", "DocumentalesValorados", "SerieDocumentalNuevas", "SerieDocumentalPopulares", "SerieDocumentalValoradas", "SerieDocumentalCrimen", "DocumentalesCrimen", "DocumentalesHistoria", "DocumentalesMusica", "DocumentalesBelicos"]),
    ("4K", "4k", ["Peliculas4KNovedades", "Peliculas4K", "Peliculas4KValoradas", "K4Accion", "K4CienciaFiccion", "K4Aventura", "K4Terror", "K4Comedia", "K4Drama", "K4Fantasia", "K4Suspense", "K4Crimen", "K4Dibujos", "K4Anime"]),
    ("Sorpréndeme", "sorprendeme", ["PeliculasRandom", "SeriesRandom", "AzarJoyas", "AzarDibujos", "AzarSerieDibujos", "AzarAnime", "AzarAnimePeliculas", "AzarDocumentales", "AzarAccion", "AzarComedia", "AzarTerror", "Azar4K"]),
    ("Música", "musica", ["MusicaNovedades", "MusicaPopulares", "MusicaValoradas"]),
    ("Mi lista", "favoritos2", ["MiListaTodo", "MiListaPeliculas", "MiListaSeries"]),
    ("Top 10", "top10", ["Top10Peliculas", "Top10Series"]),
    ("Sagas y décadas", "especial", ["Sagas", "PeliculasDecadas"]),
]
cond_full = 'condition="!String.IsEmpty(Window(home).Property(WidgetVisibility))"'
cond_multi = 'condition="String.IsEmpty(Window(home).Property(WidgetVisibility))"'
spot = [f'        <node label="Widget pantalla completa (Spotlight)" icon="NebulaFlix/icons/spotlight.png" {cond_full}>',
        f'              <shortcut label="Destacados de Nebula" type="video" icon="NebulaFlix/OSD/randomoff.png" widget="NebulaSpotlight" widgetName="Spotlight Destacados" widgetType="videos" widgetTarget="video">$VAR[nbPathRandom]</shortcut>',
        f'              <shortcut label="Estrenos de cine" type="video" icon="NebulaFlix/iconsmenu/especial.png" widget="NebulaSpotlight" widgetName="Spotlight Estrenos" widgetType="videos" widgetTarget="video">$VAR[nbPathEstrenos]</shortcut>']
multi = [f'            <node label="Widgets de Nebula (Multi)" {cond_multi}>']
for lab, ico, keys in GROUPS:
    spot.append(f'                <node label="{lab}" icon="NebulaFlix/iconsmenu/{ico}.png" {cond_full}>')
    multi.append(f'                <node label="{lab}" {cond_multi}>')
    for k in keys:
        spot.append(f'                    <shortcut label="$VAR[nbName{k}]" type="video" icon="NebulaFlix/iconsmenu/{ico}.png" widget="NebulaSpotlight" widgetName="$VAR[nbName{k},Spotlight ]" widgetType="videos" widgetTarget="video">$VAR[nbPath{k}]</shortcut>')
        multi.append(f'                    <shortcut label="$VAR[nbName{k}]" type="video" icon="NebulaFlix/iconsmenu/{ico}.png" widget="PersonalWidgetList" widgetName="$VAR[nbName{k}]" widgetType="videos" widgetTarget="video">$VAR[nbPath{k}]</shortcut>')
    spot.append("                </node>")
    multi.append("                </node>")
spot.append("            </node>")
multi.append("            </node>")
a = ov.index('        <node label="Widget pantalla completa (Spotlight)"')
b = ov.index('        <node label="Widgets básicos de Kodi"')
ov = ov[:a] + "\n".join(spot) + "\n" + ov[b:]
a = ov.index('            <node label="Widgets de Palantir (Multi)"')
b = ov.index('            <node label="Widgets de Kodi (Multi)"')
ov = ov[:a] + "\n".join(multi) + "\n\n\n" + ov[b:]
ov = ov.replace('<widget label="31427" icon="Palantir/spot.png">PalantirSpotlight</widget>',
                '<widget label="31427" icon="NebulaFlix/icons/spotlight.png">NebulaSpotlight</widget>')
ov = ov.replace('<icon image="DefaultShortcut.png">special://skin/media/Palantir/icons/info.png</icon>',
                '<icon image="DefaultShortcut.png">special://skin/media/NebulaFlix/icons/info.png</icon>')
if "<doNotShareMenu" not in ov:
    ov = ov.replace("    <!-- Settings -->", "    <!-- Menú propio de NebulaFlix: no se mezcla con los menús guardados de otras skins -->\n    <doNotShareMenu />\n\n    <!-- Settings -->", 1)
    assert "<doNotShareMenu" in ov
(ROOT / "shortcuts" / "overrides.xml").write_text(ov, encoding="utf-8")
left = [l for l in ov.splitlines() if re.search(r"p3[A-Z]|palantir3|Palantir", l)]
print("overrides restos:", len(left))
for l in left[:12]:
    print("  ", l.strip()[:150])
