# Ejecuta una orden interna de Kodi pedida por JSON-RPC (Kodi no tiene otra manera de hacerlo desde fuera)
import sys
import xbmc
if len(sys.argv) > 2 and sys.argv[1] == "b":
    xbmc.executebuiltin(",".join(sys.argv[2:]))
