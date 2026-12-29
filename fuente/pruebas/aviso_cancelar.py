# -*- coding: utf-8 -*-
"""El aviso del final de capítulo: con «Cancelar» no se pasa al siguiente."""
from comun import *  # noqa: F403

S=serie()[0][0]; limpia(S); A='Window.IsActive(script-nebulaflix-siguiente.xml)'
ver(S); espera(); salta(1455); t=time.time()
while time.time()-t<40 and not bl(A): time.sleep(.3)
print('aviso sale',bl(A)); time.sleep(1); shot('e1'); rpc('Input.Back'); time.sleep(1); print('cancelado',not bl(A)); time.sleep(32); print('no ha pasado de capítulo:',pid(),prog(S))
