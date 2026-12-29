# -*- coding: utf-8 -*-
"""Abrir series y salir en el peor momento. python atras.py 60 (desde qué serie del catálogo; cámbialo para que sean nuevas)."""
from comun import *  # noqa: F403

# series cuyos capítulos aún no se han pedido: se abren y se sale en momentos distintos
T=[t for t, in q(C,"select id from rb_titles where media_type!='movie' and links between 10 and 60 order by popularity desc limit 40 offset %d"%int(sys.argv[1]))]
mal=0; n0=open(L,errors='ignore').read().count('Error getting plugin://plugin.video.nebulaflix')
for i,t in enumerate(T[:18]):
    ex('ActivateWindow(home)'); time.sleep(.8)
    ex(f'ActivateWindow(Videos,plugin://plugin.video.nebulaflix/?nb=show&title_id={t},return)'); time.sleep(1.2+.22*i); rpc('Input.Back'); time.sleep(1.6)
    v=labs('System.CurrentWindow','Container.FolderPath')
    if 'home' not in vent(): mal+=1; print(i,t,round(1.2+.22*i,2),list(v.values()))
print('fuera de sitio',mal,'de 18; peticiones cortadas',open(L,errors='ignore').read().count('Error getting plugin://plugin.video.nebulaflix')-n0, 'refrescos',open(L,errors='ignore').read().count('Container.Refresh'))
