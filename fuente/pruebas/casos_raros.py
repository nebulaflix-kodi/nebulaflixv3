# -*- coding: utf-8 -*-
"""Temporizador vencido tras suspender, vídeo que no es de Nebula, marcas colgadas y fichas abiertas y cerradas deprisa."""
from comun import *  # noqa: F403

H=lambda k,v: ex(f'SetProperty({k},{v},home)')
g=lambda k: labs(f'Window(home).Property({k})')[f'Window(home).Property({k})']
AV='Window.IsVisible(script-nebulaflix-apagado.xml)'
# 1 despertar tras suspender con el temporizador vencido
H('nbApagar',f'hora:{int(time.time())-900}'); time.sleep(3); print('1 vencido hace 15 min -> aviso',bl(AV),'puesto',repr(g('nbApagar')))
# 2 algo que no es de Nebula, con «al acabar la película»
# hace falta un vídeo cualquiera, de unos minutos, en <jaula>/root/prueba.mp4
rpc('Player.Open',{'item':{'file':'/root/prueba.mp4'}}); time.sleep(4); print('2 suena',pid()); H('nbApagar','caps:1'); H('nbApagarDe','/root/prueba.mp4'); time.sleep(1); salta_a=rpc('Player.GetProperties',{'playerid':pid() or 1,'properties':['totaltime']}).get('result'); tt=salta_a['totaltime']; tot=tt['hours']*3600+tt['minutes']*60+tt['seconds']; print('dura',tot,'siguiente',repr(g('nbSiguiente')))
ir(max(0,tot-6)); t=time.time()
while time.time()-t<25 and not bl(AV): time.sleep(.3)
print('  al terminar -> aviso',bl(AV)); rpc('Input.Left'); time.sleep(1.5); print('  cancelado',not bl(AV),repr(g('nbApagar')))
# 3 marcas colgadas
H('nbVentana','1'); ex('RunPlugin(plugin://plugin.video.nebulaflix/?do=buscar)'); time.sleep(3); print('3 búsqueda con marca vieja',bl('Window.IsVisible(script-nebulaflix-buscar.xml)')); ex('RunPlugin(plugin://plugin.video.nebulaflix/?do=filtros)'); time.sleep(2); print('  no se abre otra encima',not bl('Window.IsVisible(script-nebulaflix-filtros.xml)')); rpc('Input.Back'); time.sleep(1.5); print(vent(),repr(g('nbVentana')))
# 4 ficha sin logotipo conocido y reproducir en el acto
import json
F=K+'userdata/addon_data/plugin.video.nebulaflix/logos.json'
for i,(tid,) in enumerate(q(C,"select id from rb_titles where media_type='movie' and links>2 order by popularity desc limit 6 offset 40")):
    ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do=ficha&title_id={tid})'); time.sleep([.8,1.2,1.8][i%3]); rpc('Input.Select' if i%2 else 'Input.Back'); time.sleep(1)
    if i%2: r=espera(20); para()
print('4 fichas rápidas: Kodi',rpc('JSONRPC.Ping').get('result'),vent())
print('fallos nuestros',[l[11:200] for l in open(L,errors='ignore') if 'plugin.video.nebulaflix]' in l and ('error' in l or 'Traceback' in l)][:6], open(L,errors='ignore').read().count('File "/root/.kodi/addons/plugin.video.nebulaflix'))
