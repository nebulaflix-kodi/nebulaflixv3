# -*- coding: utf-8 -*-
"""Lo común a las pruebas: hablar con el Kodi de pruebas (JSON-RPC por el puerto 9090) y mirar las bases de datos.

ex(orden) ejecuta una orden de Kodi · labs(...) lee etiquetas · bl(...) una condición · ver(id) es «Reproducir» · espera() a que haya
vídeo · salta(seg) · para() · prog(id) progreso según Nebula · marcas(id) puntos según Kodi · shot(nombre) captura
"""
import glob
import os
import sqlite3
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from rpc import rpc  # noqa: E402

K = os.environ.get("NB_RAIZ", "/srv/t") + "/root/.kodi/"
L = K + "temp/kodi.log"
U = K + "userdata/addon_data/plugin.video.nebula/user.sqlite"
C = K + "userdata/addon_data/plugin.video.nebula/catalog.sqlite"
V = max(glob.glob(K + "userdata/Database/MyVideos*.db"), key=os.path.getmtime, default="")


def labs(*l): return rpc('XBMC.GetInfoLabels',{'labels':list(l)})['result']
def bl(c): return rpc('XBMC.GetInfoBooleans',{'booleans':[c]})['result'][c]
def ex(c): return rpc('Addons.ExecuteAddon',{'addonid':'script.prueba','params':['b',c]})
def pid():
    r=rpc('Player.GetActivePlayers')['result']; return r[0]['playerid'] if r else None
def ir(seg):
    rpc('Player.Seek',{'playerid':pid(),'value':{'time':{'hours':0,'minutes':seg//60,'seconds':seg%60,'milliseconds':0}}}); time.sleep(1.2)
def queda():
    p=pid()
    if p is None: return None
    r=rpc('Player.GetProperties',{'playerid':p,'properties':['time','totaltime']})['result']; f=lambda t:t['hours']*3600+t['minutes']*60+t['seconds']
    return f(r['totaltime'])-f(r['time'])
def shot(n): subprocess.run([AQUI + '/kodi.sh', 'foto', n])
def kodi(que): subprocess.run([AQUI + '/kodi.sh', que])
def marca(): return len(open(L,errors='ignore').read())
def q(b,s,*a):
    c=sqlite3.connect(f'file:{b}?mode=ro',uri=True,timeout=5); r=c.execute(s,a).fetchall(); c.close(); return r
def prog(t): return [(r[0],r[1],round(r[2]),round(r[3]),r[4]) for r in q(U,'select season,episode,position,total,watched from progress where title_id=? order by updated_at',t)]
def limpia(*ts):
    c=sqlite3.connect(U,timeout=5); [c.execute('delete from progress where title_id=?',(t,)) for t in ts]; c.commit(); c.close()
def marcas(t): return [(round(a),b[-70:]) for a,b in q(V,"select b.timeInSeconds,f.strFilename from bookmark b join files f using(idFile) where b.type=1 and f.strFilename like ?",f'%{t}%')]
def ahora():
    p=pid()
    if p is None: return None
    t=rpc('Player.GetProperties',{'playerid':p,'properties':['time']})['result']['time']; return t['hours']*3600+t['minutes']*60+t['seconds']
def dlg(): return labs('System.CurrentWindow','Window(select).Property(x)','System.CurrentControl')
VENT=['contextmenu','selectdialog','okdialog','yesnodialog','progressdialog','busydialog','busydialognocancel','fullscreenvideo','home']
def vent(): r=rpc('XBMC.GetInfoBooleans',{'booleans':[f'Window.IsActive({v})' for v in VENT]})['result']; return [k[16:-1] for k,v in r.items() if v]
def espera(seg=25,acepta=True):
    'espera a que haya vídeo; devuelve (tiempo de vídeo 2 s después, diálogos que han salido)'
    vistos=[]; fin=time.time()+seg
    while time.time()<fin:
        v=vent()
        for d in ('contextmenu','selectdialog','okdialog','yesnodialog'):
            if d in v:
                l=labs('System.CurrentControl')['System.CurrentControl']; vistos.append((d,l)); 
                if not acepta: return None,vistos
                rpc('Input.Select'); time.sleep(1)
        if pid() is not None and queda(): time.sleep(2.5); return ahora(),vistos
        time.sleep(.3)
    return None,vistos
def para():
    p=pid()
    if p is not None: rpc('Player.Stop',{'playerid':p})
    time.sleep(6)
def ver(t): ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do=ver&title_id={t})')
def peli(): return q(C,"select id,title from rb_titles where media_type='movie' and links>3 order by popularity desc limit 5")
def serie(): return q(C,"select id,title from rb_titles where media_type!='movie' and links>20 order by popularity desc limit 5")
def salta(s):
    ir(s); 
    for _ in range(40):
        a=ahora()
        if a and abs(a-s)<8: break
        time.sleep(.5)
    time.sleep(3)
def ini(q,t): print('  %-46s'%q,'arranca en',t[0],'| diálogos',[d[1][:34] for d in t[1]],flush=True)
def est(t): print('      guardado: Nebula',prog(t),'Kodi',marcas(t),flush=True)
