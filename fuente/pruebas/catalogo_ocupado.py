# -*- coding: utf-8 -*-
"""Buscar y filtrar mientras Nebula escribe en su catálogo (aquí lo bloquea la prueba 14 segundos): sale el aviso, las personas salen
igual, no se para nada y los títulos aparecen solos al terminar."""
from comun import *  # noqa: F403


def ocupar():
    con = sqlite3.connect(C, timeout=20, isolation_level=None)
    con.execute("BEGIN EXCLUSIVE")
    return con


def caso(nombre, orden, texto, mira):
    con = ocupar()
    t = time.time()
    ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do={orden})')
    time.sleep(3)
    if texto:
        ex('SetFocus(3001)')
        time.sleep(.5)
        rpc('Input.SendText', {'text': texto, 'done': False})
    time.sleep(3)
    print(nombre, 'ocupado', list(labs('Window.Property(espera)', 'Window.Property(cuantos)', *mira).values()))
    shot(f'o_{nombre}')
    time.sleep(max(0, 14 - (time.time() - t)))
    con.execute("ROLLBACK")
    con.close()
    time.sleep(3)
    print(nombre, 'libre', list(labs('Window.Property(espera)', 'Window.Property(cuantos)', *mira).values()), labs('System.CurrentControlID'))
    shot(f'l_{nombre}')
    rpc('Input.Back')
    time.sleep(1.5)
    if bl('Window.IsActive(script-nebulaflix-buscar.xml)'):
        rpc('Input.Back')
        time.sleep(1.5)


G = ('Container(3200).ListItemAbsolute(0).Label', 'Container(3100).NumItems', 'Container(3101).NumItems')
caso('vacia', 'buscar', '', G)
caso('titulo', 'buscar', 'avatar', G)
caso('persona', 'buscar', 'penelope cruz', G)
caso('filtros', 'filtros&seccion=Series', '', ('Container(3201).NumItems', 'Container(3100).NumItems'))
caso('filtros4k', 'filtros&seccion=4K', '', ('Container(3201).NumItems', 'Container(3100).NumItems'))
print(vent())
