#!/bin/bash
# Mide los fps del simulador en este Mac: lo abre en una ventana propia, vuela solo unos tres minutos y se cierra.
# Uso: bash medir.sh [todo|fotos|cielos|margen|niveles|largo|video] [sinventana] [cielo=ver,dura=60,pista=xibalba,cesped=green,rivales=5,ruido]   Escribe el resultado en /tmp/pirque_medida.txt, deja cuatro fotogramas en /tmp/pirque_*.jpg y lo enseña al acabar.
#      «margen» quita el límite de 60 fps para ver cuánto da de sí la gráfica; «niveles» mide los nueve escalones de la calidad automática;
#      «largo» vuela diez minutos seguidos; «cielos» recorre los cuatro días;
#      «video» graba 22 s de vuelo del piloto automático en /tmp/pirque_video.h264 y .webm (imagen y sonido).
#      «rivales=5» pone delante cinco drones de otros pilotos y «ruido» activa el del enlace HDZero.
#      «sinventana» sirve con la pantalla bloqueada: dibuja al tamaño de la pantalla pero no la enseña.
#      Con PAGINA=/ruta/a/otro.html delante mide otra copia, por ejemplo la de los compañeros.
A="$(cd "$(dirname "$0")/.." && pwd)/Pirque GP.app"; R="$A/Contents/Resources"; S=/tmp/pirque_medida.txt
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; [ -x "$C" ] || C="$HOME/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
echo "== equipo"; sysctl -n machdep.cpu.brand_string hw.memsize; sw_vers -productVersion; pmset -g batt | head -2; pmset -g therm 2>/dev/null | grep -i speed; "$C" --version 2>/dev/null
echo "segundos sin tocar el Mac: $(( $(ioreg -c IOHIDSystem | awk '/HIDIdleTime/{print $NF; exit}') / 1000000000 ))"
echo "== lo que más CPU usa ahora"; ps -Ao pcpu,comm -r | sed -n 2,7p
P="$(mktemp -d /tmp/pirque_perfil.XXXXXX)"; H="${PAGINA:-$R/pirque.html}"; U="file://$(printf '%s' "$H" | sed 's/%/%25/g; s/ /%20/g; s/#/%23/g; s/?/%3F/g')#medir=${1:-todo}"; if [ "$1" = video ]; then U="$U,lienzo=1280x960"; elif [ "$2" = sinventana ]; then U="$U,lienzo=2560x1600"; fi; U="$U${3:+,$3}"
X=""; [ "$2" = sinventana ] && X="--headless=new --use-angle=metal --enable-gpu --window-size=1470,956"; [ "$1" = margen -o "$1" = niveles ] && X="$X --disable-gpu-vsync --disable-frame-rate-limit"
caffeinate -d -u -t 900 & K=$!
"$C" --user-data-dir="$P" --app="$U" --no-first-run --no-default-browser-check --start-fullscreen --autoplay-policy=no-user-gesture-required --mute-audio --disable-backgrounding-occluded-windows --disable-renderer-backgrounding $X --enable-logging=stderr --v=0 > "$S.log" 2>&1 & N=$!
for i in $(seq 1 840); do sleep 1; grep -q 'MEDIDA \["fin"' "$S.log" && break; kill -0 $N 2>/dev/null || break; done
sleep 1; kill $N 2>/dev/null; kill $K 2>/dev/null
for n in $(grep -o 'FOTO [a-z0-9]* 0 ' "$S.log" | awk '{print $2}' | sort -u); do grep -o "FOTO $n [0-9]* [A-Za-z0-9+/=]* " "$S.log" | sort -t" " -k3n | awk '{printf "%s",$4}' | base64 -D > "/tmp/pirque_$n.jpg"; done; ls -la /tmp/pirque_*.jpg 2>/dev/null
for E in $(grep -o "VIDEO [a-z0-9]* 0 " "$S.log" | awk '{print $2}'); do grep -o "VIDEO $E [0-9]* [A-Za-z0-9+/=]* " "$S.log" | sort -t" " -k3n | awk '{printf "%s",$4}' | base64 -D > "/tmp/pirque_video.$E"; ls -la "/tmp/pirque_video.$E"; done
echo "== resultado"; grep -o 'MEDIDA .*' "$S.log" | sed 's/", source: .*//' | tee "$S"; echo "== errores"; grep -E 'ERROR (TypeError|RangeError|Error)|CONSOLE.*(ERROR|rror)' "$S.log" | cut -c1-300 | head -8
