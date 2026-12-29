# -*- coding: utf-8 -*-
"""Cuánto tarda en abrirse una serie mientras Nebula actualiza. Antes: parar Kodi y ponerle a Nebula un catalog.sqlite antiguo."""
from comun import *  # noqa: F403

LK=K+'userdata/addon_data/plugin.video.nebula/catalog.sqlite.sync.lock'; t0=time.time()
while time.time()-t0<100 and not os.path.exists(LK): time.sleep(.5)
print('Nebula empieza a actualizar a los',round(time.time()-t0)); n=[]
T=[t for t, in sqlite3.connect(f'file:{C}?mode=ro',uri=True,timeout=60).execute("select id from rb_titles where media_type!='movie' and links between 10 and 60 order by popularity desc limit 60 offset 200")]
for t in T[:14]:
    if not os.path.exists(LK): break
    ex('ActivateWindow(home)'); time.sleep(.7); a=time.time(); ex(f'ActivateWindow(Videos,plugin://plugin.video.nebulaflix/?nb=show&title_id={t},return)')
    while time.time()-a<50 and not bl('Control.IsVisible(508) + Integer.IsGreater(Container(508).NumItems,0) + !Container(508).IsUpdating + String.Contains(Container.FolderPath,title_id=%d)'%t): time.sleep(.1)
    n.append(round(time.time()-a,1)); time.sleep(.8); rpc('Input.Back'); time.sleep(1)
print('abrir una serie mientras actualiza:',n,'s; al final',vent())
