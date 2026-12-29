# -*- coding: utf-8 -*-
"""Pasar de capítulo muchas veces seguidas. Todo tiene que dar True."""
from comun import *  # noqa: F403

S=serie()[0][0]
def ep(): return labs('VideoPlayer.Episode')['VideoPlayer.Episode']
def osd(): ex('Dialog.Close(videoosd)'); time.sleep(.6); ex('ActivateWindow(videoosd)'); time.sleep(2)
for v in range(2):
    limpia(S); ex(f'PlayMedia(plugin://plugin.video.nebula/?action=play&title_id={S}&season=1&episode=1)'); espera(); time.sleep(2)
    for e in range(2,8):
        salta([300,1200][e%2]); osd(); ex('SetFocus(70049)'); time.sleep(.6)
        a=labs('System.CurrentControlID','System.CurrentWindow','Window(home).Property(nbSiguiente)','Window(home).Property(nbPasar)','Window(home).Property(nbLanzando)','Player.Time'); t=time.time(); rpc('Input.Select'); ok=False
        while time.time()-t<25 and not ok: time.sleep(.5); ok=ep()==str(e)
        print(v,e,ok,round(time.time()-t,1),'' if ok else (a,labs('System.CurrentWindow','System.CurrentControlID','VideoPlayer.Episode','Window(home).Property(nbPasar)')),flush=True)
        if not ok: shot('fa%d%d'%(v,e)); break
        time.sleep(3)
    para()
