#!/bin/bash
# kodi.sh start|stop|espera|foto NOMBRE     Un Kodi de verdad, sin pantalla, metido en una jaula (chroot) para probar.
#   NB_RAIZ  carpeta raíz de la jaula, con Kodi instalado (por defecto /srv/t)      NB_FOTOS  dónde dejar las capturas (/tmp)
# Si la máquina sale a internet por un proxy, se le pasa a Kodi HTTPS_PROXY y, si hace falta, el certificado NB_CERT (ruta dentro de la jaula).
R=${NB_RAIZ:-/srv/t}; AQUI=$(cd "$(dirname "$0")" && pwd)
case $1 in
start) rm -f "$R/root/.kodi/temp/kodi.log"; pgrep Xvfb >/dev/null || (nohup Xvfb :7 -screen 0 1920x1080x24 +extension GLX >/dev/null 2>&1 &); sleep 1
 nohup chroot "$R" env -i HTTPS_PROXY=$HTTPS_PROXY https_proxy=$HTTPS_PROXY ${NB_CERT:+REQUESTS_CA_BUNDLE=$NB_CERT SSL_CERT_FILE=$NB_CERT} PATH=/usr/bin:/bin HOME=/root DISPLAY=:7 LIBGL_ALWAYS_SOFTWARE=1 LANG=C.UTF-8 \
  /usr/lib/x86_64-linux-gnu/kodi/kodi.bin --windowing=x11 >/tmp/kodi.out 2>&1 & ;;
espera) for i in $(seq 60); do sleep 1; python3 "$AQUI/rpc.py" JSONRPC.Ping >/dev/null 2>&1 && break; done; sleep 12
 pgrep -f video_falso.py >/dev/null || (setsid nohup python3 "$AQUI/video_falso.py" >/tmp/video_falso.out 2>&1 &); rm -f /tmp/falso.modo; sleep 1 ;;
stop) python3 "$AQUI/rpc.py" Application.Quit >/dev/null 2>&1; for i in $(seq 10); do pgrep kodi.bin >/dev/null || break; sleep 1; done; pkill -9 kodi.bin ;;
foto) chroot "$R" env DISPLAY=:7 import -window root /tmp/foto.png && cp "$R/tmp/foto.png" "${NB_FOTOS:-/tmp}/$2.png" ;;
esac
