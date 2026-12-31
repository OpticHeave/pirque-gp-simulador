#!/bin/bash
# Compila la aplicación del Mac y la copia para compañeros (Windows y Mac):   bash app/monta.sh [carpeta de salida, /tmp/pirque]
# Deja «Pirque GP.app» (solo Contents/Resources: el lanzador, el icono y el Info.plist están en app/mac), el ZIP y lo que lleva dentro, ya descomprimido, en zip/
set -e; S="$(cd "$(dirname "$0")/.." && pwd)"; O="${1:-/tmp/pirque}"; R="$O/Pirque GP.app/Contents/Resources"; Q="$(mktemp -d)"
mkdir -p "$O"; [ -e "$O/zip" ] && mv "$O/zip" "$(mktemp -d)/"; mkdir -p "$R" "$O/zip"; cd "$S"
python3 app/build.py dev | tail -n1 | cut -c1-80; python3 app/build.py "$R" | cut -c1-120
# código para los compañeros (GPL), sin el nombre que delaCasa lleva en el OSD
tar cf - --exclude=__pycache__ --exclude='*.so' --exclude=codigo_fuente.tgz --exclude='icono*' --exclude=app/mac/LEEME.md core/b.sh core/build_bf.py core/betaflight_2026.6.2.patch core/bf_sources.txt core/bfplat core/exports.txt core/patched core/phys core/sitl_pg.ld app/src app/build.py app/monta.sh app/mac env/*.py env/*.cjs test/*.cjs AUTORIA.md | tar xf - -C "$Q"
cp app/src/icono.png "$Q/app/src/"; sed -i '/NOMBRE_OSD/d;/Nombre que sale en el OSD/d' "$Q/app/mac/ajustes_motor.js"; tar czf app/mac/companeros/codigo_fuente.tgz -C "$Q" core app env test AUTORIA.md
python3 app/mac/companeros/hacer_copia.py "$O/Pirque GP.app" "$O/Pirque GP - simulador FPV.zip"; cd "$O/zip" && unzip -q "../Pirque GP - simulador FPV.zip"
