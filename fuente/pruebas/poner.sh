#!/bin/bash
# poner.sh : para Kodi, instala lo que hay en fuente/ en el Kodi de pruebas (como lo dejaría el zip) y lo arranca
set -e; AQUI=$(cd "$(dirname "$0")" && pwd); A=${NB_RAIZ:-/srv/t}/root/.kodi/addons; V=${NB_VIEJO:-/srv/viejo}/$(date +%s)
"$AQUI/kodi.sh" stop >/dev/null 2>&1 || true; mkdir -p "$V"
for x in skin.nebulaflix plugin.video.nebulaflix repository.nebulaflix; do if [ -e "$A/$x" ]; then mv "$A/$x" "$V/"; fi; done
python3 -I "$AQUI/../publicar.py" --privado "$V" ${NB_DATOS:+--datos "$NB_DATOS"}
(cd "$A" && python3 -m zipfile -e "$V"/NebulaFlix-*.zip .); [ -e "$A/script.prueba" ] || cp -r "$AQUI/script.prueba" "$A/"
"$AQUI/kodi.sh" start; "$AQUI/kodi.sh" espera
