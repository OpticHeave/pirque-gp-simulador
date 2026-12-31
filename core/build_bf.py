#!/usr/bin/env python3
"""Compila Betaflight 2026.6.2 + plataforma SIMFPV + modelo físico (nativo para pruebas y WASM para el juego)."""
import os, sys, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent; BF = ROOT/'fw/bf'; CORE = ROOT/'core'; PLAT = CORE/'bfplat'
mode = sys.argv[1] if len(sys.argv) > 1 else 'native'
OUT = CORE/('build_'+mode); OUT.mkdir(exist_ok=True)
EXCL = ('lib/main/dyad', 'src/platform/SIMULATOR', 'drivers/serial_tcp.c', 'barometer_virtual', 'compass_virtual', 'gps_virtual',
        'src/main/main.c', 'src/main/drivers/io.c', 'src/main/drivers/io_preinit.c', 'blackbox_virtual',
        'fc/gps_lap_timer.c', 'io/displayport_hott.c', 'io/pidaudio.c')
if mode == 'wasm': EXCL += ('src/main/common/strtol.c',)
srcs = [s for s in open(CORE/'bf_sources.txt').read().split() if not any(e in s for e in EXCL)] + ['src/main/telemetry/crsf.c']
defs = ['SIMFPV','CLOUD_BUILD','SITL_LIKE','USE_DSHOT','USE_OSD','USE_OSD_HD','USE_OSD_SD','USE_SERIALRX','USE_SERIALRX_CRSF','USE_TELEMETRY','USE_TELEMETRY_CRSF',
        'USE_RACE_PRO','USE_VTX','USE_ACRO_TRAINER','TARGET_FLASH_SIZE=2048','HSE_VALUE=8000000','_GNU_SOURCE',
        '__FORKNAME__="betaflight"','__TARGET__="SIMFPV"','__MCU_NAME__="SIMULATOR"','__REVISION__="simfpv"','__FC_VERSION__="2026.6.2"']
inc = [PLAT, CORE/'patched', BF/'src/main', BF/'lib/main/MAVLink', BF/'lib/main/google/olc']
warn = '-w'
common = f"-std=gnu17 {warn} -ffunction-sections -fdata-sections -fno-common"
if mode == 'wasm':
    CC='emcc'; CXX='em++'; opt='-O3 -ffast-math -fno-finite-math-only -msimd128'; 
else:
    CC='gcc'; CXX='g++'; opt='-O2 -g -ffast-math -fno-finite-math-only -fPIC'
def q(s): return "'"+s+"'" if '"' in s else s
dflags=' '.join('-D'+q(d) for d in defs); iflags=' '.join('-I'+str(i) for i in inc)
rules=[f"rule cc\n  command = {CC} -c $in -o $out {common} {opt} {dflags} {iflags} $dflags -MMD -MF $out.d\n  depfile = $out.d\n  deps = gcc\n",
       f"rule cxx\n  command = {CXX} -c $in -o $out -std=c++20 -Wall -Wno-unused {opt} -fno-exceptions -fno-rtti -I{PLAT} -I{CORE} -MMD -MF $out.d\n  depfile = $out.d\n  deps = gcc\n"]
objs=[]; lines=[]
for s in srcs:
    p = CORE/'patched'/s.replace('src/main/','')
    src = p if p.exists() else BF/s
    o = OUT/'obj'/(s.replace('/','_')+'.o'); objs.append(o); lines.append(f"build {o}: cc {src}")
o=OUT/'obj/simfpv.o'; objs.append(o); lines.append(f"build {o}: cc {PLAT/'simfpv.c'}\n  dflags = -Werror=implicit-function-declaration")
for c in sorted((CORE/'phys').glob('*.cpp')):
    o=OUT/'obj'/('phys_'+c.name+'.o'); objs.append(o); lines.append(f"build {o}: cxx {c}")
ol=' '.join(map(str,objs))
if mode=='wasm':
    exp = [l.strip() for l in open(CORE/'exports.txt') if l.strip()]
    exps = ','.join('_'+e for e in exp)
    rules.append(f"rule link\n  command = {CXX} -O3 $in -o $out --no-entry -sSTANDALONE_WASM=0 -sENVIRONMENT=web,worker,node -sINCOMING_MODULE_JS_API=wasmBinary,instantiateWasm,print,printErr -sMODULARIZE=1 -sEXPORT_NAME=createSim -sFILESYSTEM=0 -sALLOW_MEMORY_GROWTH=0 -sINITIAL_MEMORY=33554432 -sSTACK_SIZE=1048576 -sSINGLE_FILE=0 -sEXPORTED_FUNCTIONS={exps},_malloc,_free -sEXPORTED_RUNTIME_METHODS=HEAPU8,HEAPU16,HEAP32,HEAPF32,HEAPF64,UTF8ToString -sERROR_ON_UNDEFINED_SYMBOLS=1 -Wl,--gc-sections\n")
    lines.append(f"build {OUT/'sim.js'}: link {ol}")
    default=OUT/'sim.js'
else:
    rules.append(f"rule link\n  command = {CXX} -shared -o $out $in -lm -T {CORE/'sitl_pg.ld'} -Wl,-z,noexecstack -Wl,--no-undefined\n")
    lines.append(f"build {OUT/'libsim.so'}: link {ol}")
    default=OUT/'libsim.so'
(OUT/'build.ninja').write_text('\n'.join(rules)+'\n'+'\n'.join(lines)+f"\ndefault {default}\n")
(OUT/'obj').mkdir(exist_ok=True)
env=dict(os.environ)
r=subprocess.run(['ninja','-C',str(OUT)]+sys.argv[2:],env=env)
sys.exit(r.returncode)
