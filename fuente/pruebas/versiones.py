# -*- coding: utf-8 -*-
"""«Elegir versión»: que la ventana de Nebula no llegue a verse, y que Atrás no reproduzca nada. T: una película con varias versiones."""
from comun import *  # noqa: F403

import subprocess
W='Window.IsVisible(script-nebulaflix-versiones.xml)'; SD='Window.IsVisible(selectdialog)'
T=1621; limpia(T); ex('ActivateWindow(home)'); time.sleep(1)
ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do=poner&title_id={T}&choose=1)'); t=time.time(); n=0; h=[]
while time.time()-t<9:
    a,b=bl(SD),bl(W); h.append((round(time.time()-t,2),a,b))
    if a and n<9: shot(f'v{n}'); n+=1
    if a and b and n>=5: break
    if not a: time.sleep(.03)
print(h[-12:]); time.sleep(1); shot('vf'); print(labs('System.CurrentControlID','Container(3100).NumItems','Window(home).Property(nbEligiendo)','Window(home).Property(nbListaNebula)'))
rpc('Input.Down'); time.sleep(.5); shot('vf2'); rpc('Input.Back'); time.sleep(3); print('atrás',vent(),pid(),bl(SD))
