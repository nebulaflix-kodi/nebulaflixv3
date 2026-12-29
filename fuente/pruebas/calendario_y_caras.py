# -*- coding: utf-8 -*-
"""Calendario de una serie que no se sigue, de una terminada, caras de la búsqueda y ficha (necesita internet y TMDB Helper)."""
from comun import *  # noqa: F403

def cal(tm,im):
    n=q(C,"select id,title from rb_titles where media_type!='movie' and tmdb_id=?",str(tm)); print(n)
    ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do=calendario&title_id={n[0][0]})'); time.sleep(9); print(labs('Window.Property(aviso)','Container(3100).ListItem.Label','Container(3100).ListItem.Property(linea)','Container(3100).ListItem.Property(cuando)')); shot(im); rpc('Input.Back'); time.sleep(1.5)
cal(75219,'y4'); cal(1396,'y3')
ex('RunPlugin(plugin://plugin.video.nebulaflix/?do=buscar)'); time.sleep(4); ex('SetFocus(3001)'); time.sleep(.5); rpc('Input.SendText',{'text':'tom ha','done':False}); time.sleep(18); shot('y5'); rpc('Input.Back'); time.sleep(1); rpc('Input.Back'); time.sleep(2)
n=q(C,"select id,title from rb_titles where media_type='movie' and tmdb_id='278'"); print(n)
ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do=ficha&title_id={n[0][0]})'); time.sleep(8); shot('y6'); rpc('Input.Back')
