# -*- coding: utf-8 -*-
"""Todas las páginas que se abren con «Más», desde los menús y desde «Más como esta»: vista en mosaico, datos en todos los títulos, tres páginas
seguidas y vuelta atrás. Al final, los enlaces «Más» de las copias de las filas: ninguno puede llevar a una lista de Nebula."""
import glob
import re
from urllib.parse import quote

from comun import *  # noqa: F403

N = 'plugin://plugin.video.nebulaflix/?'
CASOS = {'pelis': 'nb=list&media=movie&sort=popular&mas=1', 'estreno': 'nb=list&media=movie&sort=year&category=' + quote('Película') + '&offset=20&mas=1',
         'series': 'nb=list&media=series&sort=rating&mas=1&offset=20', 'dibujos': 'nb=list&media=movie&sort=popular&category=Dibujo&mas=1',
         'anime': 'nb=list&media=series&sort=popular&category=Anime&mas=1', 'docus': 'nb=list&media=movie&sort=popular&category=Documental&mas=1',
         'k4': 'nb=list&media=movie&sort=recent&quality=4k&mas=1', 'letras': 'nb=list&media=movie&sort=title&mas=1',
         'genero': 'nb=list&media=series&sort=popular&genre=Drama&mas=1', 'decada': 'nb=list&media=movie&sort=popular&decade=1980&mas=1',
         'azar': 'nb=random&media=movie&mas=1', 'azarseries': 'nb=random&media=series&mas=1', 'generos': 'nb=facet&media=movie&field=genre&folders=1&mas=1',
         'decadas': 'nb=facet&media=movie&field=decade&folders=1&mas=1', 'sagas': 'nb=facet&media=movie&field=collection&folders=1&mas=1',
         'parecidas': 'nb=similar&title_id=1621&mas=1', 'milista': 'nb=mylist&mas=1', 'seguir': 'nb=continue&mas=1',
         'ultimos': 'nb=estrenos&media=movie&skip=20&mas=1&limit=300', 'mezcla': 'nb=shuffle&media=movie&sort=popular&mas=1&limit=60',
         'busca': 'nb=search&q=alien&mas=1', 'nada': 'nb=search&q=zzqqxx&mas=1', 'menu': 'nb=menu&de=movies', 'menubusca': 'nb=menu&de=search_menu'}


def espera(antes=''):
    t = time.time()
    while time.time() - t < 45:
        if bl('Window.IsActive(videos)') and not bl('Window.IsActive(busydialog)') and not bl('Container.IsUpdating') and labs('Container.FolderPath')['Container.FolderPath'] != antes:
            if int(labs('Container.NumItems')['Container.NumItems'] or 0) > 0:
                break
        time.sleep(.05)
    return round(time.time() - t, 1)


def mirar(nombre, seg):
    time.sleep(.5)
    n = int(labs('Container.NumItems')['Container.NumItems'])
    d = labs('Container.Viewmode', 'Container.PluginCategory')
    con = sin = notas = 0
    for i in list(range(1, min(n, 14) + 1)) + list(range(max(15, n - 4), n + 1)):
        k = f'Container.ListItemAbsolute({i}).'
        x = labs(k + 'Property(nbm)', k + 'Property(nbw)', k + 'Property(nbr)', k + 'DBTYPE')
        if x[k + 'DBTYPE'] in ('movie', 'tvshow'):
            con, sin = con + bool(x[k + 'Property(nbm)']), sin + (not x[k + 'Property(nbm)'])
            notas += bool(x[k + 'Property(nbw)'] or x[k + 'Property(nbr)'])
    print(f'{nombre:11} {seg:4} s', d['Container.Viewmode'], n, 'elementos ·', con, 'con datos,', sin, 'sin,', notas, 'con nota ·', d['Container.PluginCategory'], '· foco en', labs('Container.CurrentItem')['Container.CurrentItem'], flush=True)
    return n


for nombre, q in CASOS.items():
    if sys.argv[1:] and nombre not in sys.argv[1:]:
        continue
    ex('ActivateWindow(home)')
    time.sleep(1)
    ex(f'ActivateWindow(Videos,{N}{q},return)')
    n = mirar(nombre, espera())
    time.sleep(2)
    shot('p_' + nombre)
    for pagina in (2, 3) if q.startswith('nb=list') else ():
        ruta = labs('Container.FolderPath')['Container.FolderPath']
        if labs(f'Container.ListItemAbsolute({n}).Label')[f'Container.ListItemAbsolute({n}).Label'] != 'Página siguiente':
            break
        ex(f'SetFocus(509,{n},absolute)')
        time.sleep(.6)
        rpc('Input.Select')
        n = mirar(f'  página {pagina}', espera(ruta))
malos = [m for f in glob.glob(K + '/userdata/addon_data/plugin.video.nebulaflix/filas/*.m3u8') for m in re.findall(r'plugin://plugin\.video\.nebula/\?action=(?:list|random|facet|similar)\S*', open(f, encoding='utf-8').read())]
print('enlaces a listas de Nebula en las filas:', len(malos), malos[:3])
