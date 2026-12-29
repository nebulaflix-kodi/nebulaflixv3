#!/bin/bash
# Actualización automática de verdad, desde un repositorio de mentira en 127.0.0.1:8098 con la versión siguiente a la de fuente/.
# Tiene que salir la versión nueva en las tres columnas en unos segundos, y seguir ahí clave.txt y los .sqlite.
set -e; AQUI=$(cd "$(dirname "$0")" && pwd); A=${NB_RAIZ:-/srv/t}/root/.kodi/addons; W=$(mktemp -d); export no_proxy=127.0.0.1
"$AQUI/poner.sh"; "$AQUI/kodi.sh" stop || true
mkdir "$W/r"; cp -r "$AQUI/.." "$W/r/fuente"; python3 -I "$AQUI/subir_version.py" "$W/r/fuente"; python3 -I "$W/r/fuente/publicar.py"
(cd "$W/r"; setsid nohup python3 -m http.server 8098 --bind 127.0.0.1 >/tmp/repo_falso.log 2>&1 </dev/null &)
sed -i 's#https://raw.githubusercontent.com/[^<]*/main#http://127.0.0.1:8098#g' "$A/repository.nebulaflix/addon.xml"
"$AQUI/kodi.sh" start; "$AQUI/kodi.sh" espera; python3 "$AQUI/autoactualizar.py"; pkill -f "http.server 8098" || true
