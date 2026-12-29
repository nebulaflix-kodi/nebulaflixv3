# -*- coding: utf-8 -*-
"""Un capítulo a medias desde la pantalla de la serie."""
from comun import *  # noqa: F403

S=serie()[0][0]; limpia(S)
ex(f'PlayMedia(plugin://plugin.video.nebula/?action=play&title_id={S}&season=1&episode=3)'); espera(); salta(700); para(); time.sleep(3); print(prog(S))
ex(f'ActivateWindow(Videos,plugin://plugin.video.nebulaflix/?nb=show&title_id={S},return)'); time.sleep(6); print(vent(),labs('System.CurrentControlID','ListItem.Label','ListItem.PercentPlayed','ListItem.FileNameAndPath')); shot('s1')
rpc('Input.Select'); t=time.time(); time.sleep(1.5); print(vent()); r=espera(); print('capítulo a medias:',r,labs('VideoPlayer.Episode')); para(); time.sleep(3); print(vent(),labs('System.CurrentControlID','ListItem.Label')); rpc('Input.Back'); time.sleep(1.5); print(vent())
# lista de Nebula («Más…»)
print('Seguir viendo:'); ex('SetFocus(9000)')
