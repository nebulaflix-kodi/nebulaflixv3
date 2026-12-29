# -*- coding: utf-8 -*-
"""El botón «Siguiente episodio» de los mandos: al final, a mitad, cambio de temporada, último de la serie y en películas (no sale)."""
from comun import *  # noqa: F403

S=serie()[0][0]; limpia(S)
def suena(): x=labs('VideoPlayer.Season','VideoPlayer.Episode'); return x['VideoPlayer.Season']+'x'+x['VideoPlayer.Episode']
def osd(): ex('Dialog.Close(videoosd)'); time.sleep(.6); ex('ActivateWindow(videoosd)'); time.sleep(2)
def cc(): return labs('System.CurrentControlID')['System.CurrentControlID']
def espera_cap(c,n=30):
    for _ in range(n):
        time.sleep(1)
        if suena()==c: return True
    return False
u=q(C,'select max(episode) from rb_episode_links where title_id=? and season=1',S)[0][0]
ex(f'PlayMedia(plugin://plugin.video.nebula/?action=play&title_id={S}&season=1&episode=1)'); espera(); time.sleep(2); print(suena(),labs('Window(home).Property(nbSiguiente)')); osd(); shot('os1')
r=[cc()]
for _ in range(9): rpc('Input.Right'); time.sleep(.45); r.append(cc())
print('derecha',r); r=[cc()]
for _ in range(9): rpc('Input.Left'); time.sleep(.45); r.append(cc())
print('izquierda',r)
osd(); ex('SetFocus(70049)'); time.sleep(1); print('foco',cc()); shot('os2'); salta(1200); osd(); ex('SetFocus(70049)'); time.sleep(.6); rpc('Input.Select'); print('pasa al 1x2:',espera_cap('1x2'),prog(S)); time.sleep(3)
print('al 20 %:'); salta(300); osd(); ex('SetFocus(70049)'); time.sleep(.6); rpc('Input.Select'); print('pasa al 1x3:',espera_cap('1x3'),prog(S)); para()
print('último de la temporada',u); ex(f'PlayMedia(plugin://plugin.video.nebula/?action=play&title_id={S}&season=1&episode={u})'); espera(); time.sleep(2); print(suena(),labs('Window(home).Property(nbSiguiente)')); osd(); ex('SetFocus(70049)'); time.sleep(1); shot('os3'); rpc('Input.Select'); print('pasa al 2x1:',espera_cap('2x1')); para()
z=q(C,'select season,episode from rb_episode_links where title_id=? order by season desc,episode desc limit 1',S)[0]
ex(f'PlayMedia(plugin://plugin.video.nebula/?action=play&title_id={S}&season={z[0]}&episode={z[1]})'); espera(); time.sleep(2); osd(); print('último de la serie',suena(),labs('Window(home).Property(nbSiguiente)'),bl('Control.IsVisible(70049)')); para()
ver(peli()[0][0]); espera(); time.sleep(2); osd(); print('película: botón visible',bl('Control.IsVisible(70049)'),bl('!String.IsEmpty(Window(home).Property(nbSiguiente))')); shot('os4'); para(); print('err',open(L,errors='ignore').read().count('Traceback'))
