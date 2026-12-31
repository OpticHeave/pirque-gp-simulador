#!/bin/bash
# b.sh native|wasm : compila y enseña solo los errores
S="$(cd "$(dirname "$0")/.." && pwd)"; [ -f "$S/tools/emsdk/emsdk_env.sh" ] && source "$S/tools/emsdk/emsdk_env.sh" >/dev/null 2>&1
cd "$S/core"; python3 build_bf.py $1 > /tmp/b_$1.log 2>&1; r=$?
grep -E " error|error:|undefined reference|undefined symbol" /tmp/b_$1.log | cut -c1-260 | sort -u | head -20
echo "$1 salida $r"; ls -la build_$1/*.{so,wasm} 2>/dev/null
