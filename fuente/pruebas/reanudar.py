# -*- coding: utf-8 -*-
"""Seguir donde se dejó. python reanudar.py [1 2 3…] (sin números, los ocho casos). «arranca en N» tiene que ser el punto dejado + 5 s."""
from comun import *  # noqa: F403

def ficha(t): ex(f'RunPlugin(plugin://plugin.video.nebulaflix/?do=ficha&title_id={t})'); time.sleep(4)
def vista(n): shot(n)
PP=[p[0] for p in peli()]; S=serie()[0][0]
def borra():
    [limpia(x) for x in PP+[S]]
    c=sqlite3.connect(V,timeout=9); c.execute('delete from bookmark'); c.commit(); c.close()
W=set(sys.argv[1:]) or set('12345678')
borra()
if '1' in W:
    P=PP[0]; print('1 película desde el carrusel'); mm=marca(); ver(P); ini('primera vez',espera()); salta(600); para(); est(P); ver(P); ini('otra vez',espera()); para(); est(P)
if '2' in W:
    P=PP[1]; print('2 empezada con otra versión; seguida desde el carrusel'); ex(f"RunPlugin(plugin://plugin.video.nebulaflix/?do=poner&title_id={P}&choose=1)"); ini('primera vez',espera()); salta(700); para(); est(P); ver(P); ini('carrusel',espera()); time.sleep(8); para(); est(P)
if '3' in W:
    print('3 capítulo que empezó solo; seguido desde el carrusel'); ver(S); ini('1x01',espera()); salta(1485)
    for _ in range(60):
        time.sleep(1)
        if labs('VideoPlayer.Episode')['VideoPlayer.Episode']=='2': break
    time.sleep(4); salta(800); para(); est(S); ver(S); ini('carrusel',espera()); print('     capítulo',labs('VideoPlayer.Season','VideoPlayer.Episode')); time.sleep(5); para(); est(S)
if '4' in W:
    P=PP[2]; print('4 ficha: Continuar y Desde el principio'); ver(P); ini('primera vez',espera()); salta(500); para(); ficha(P); vista('fi1'); rpc('Input.Select'); time.sleep(1); ini('Continuar',espera()); para(); ficha(P); rpc('Input.Right'); time.sleep(.6); print('    foco',labs('System.CurrentControlID')); vista('fi2'); rpc('Input.Select'); time.sleep(1); ini('Desde el principio',espera()); para(); est(P)
if '5' in W:
    P=PP[3]; print('5 se va la luz a mitad'); ver(P); ini('primera vez',espera()); salta(900); time.sleep(22); subprocess.run('pkill -9 kodi.bin; sleep 2',shell=True); kodi('start'); kodi('espera'); est(P); ver(P); ini('tras reiniciar',espera()); para()
if '6' in W:
    P=PP[4]; print('6 corte de conexión en una película'); ver(P); ini('primera vez',espera()); salta(700); est(P); open('/tmp/falso.modo','w').write('caido'); t=time.time(); mm=marca()
    while pid() is not None and time.time()-t<240: time.sleep(.3)
    os.remove('/tmp/falso.modo'); print('    cerrado a los',round(time.time()-t),'s'); vista('co1'); ini('vuelve sola',espera(40)); est(P); para(); est(P)
if '7' in W:
    limpia(S); print('7 corte en una serie: no debe saltar al siguiente'); ver(S); ini('1x01',espera()); salta(700); open('/tmp/falso.modo','w').write('caido'); t=time.time(); mm=marca()
    while pid() is not None and time.time()-t<240: time.sleep(.3)
    os.remove('/tmp/falso.modo'); print('    cerrado a los',round(time.time()-t),'s'); ini('vuelve sola',espera(40)); print('     capítulo',labs('VideoPlayer.Season','VideoPlayer.Episode')); time.sleep(12); print('     y 12 s después',labs('VideoPlayer.Season','VideoPlayer.Episode'),ahora()); para(); est(S)
if '8' in W:
    P=PP[0]; print('8 pulsar tres veces seguidas'); 
    for _ in range(3): ver(P)
    ini('',espera()); para(); print('   Kodi vivo:',rpc('JSONRPC.Ping').get('result'))
print([l[11:200] for l in open(L,errors='ignore').read().split('\n') if 'reanudar:' in l]); print('errores',open(L,errors='ignore').read().count('Traceback'))
