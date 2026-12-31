#!/usr/bin/env python3
# Empaqueta el simulador. build.py salida.html -> un único HTML · build.py carpeta -> página y datos sueltos ·   build.py dev  -> página de desarrollo que lee los archivos sueltos
import sys,os,json,gzip,base64,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S=R+'/app/src/'; A=R+'/assets/'
GUIONES='equipo malla estructuras pista pk isp wgsl render drones drones3d cli nucleo osd emisora enlace sonido tasas piloto marcas diario guia red sala juego medida ui editor main'.split()
def lista():
    L=[]
    for d,_,F in os.walk(A):
        r=os.path.relpath(d,A); r='' if r=='.' else r+'/'
        if r.startswith('hojas'): continue
        L+=[r+f for f in F if not f.startswith('.')]
    return sorted(x for x in L if x!='sim.wasm')
L=lista()
EQUIPO='--propia' not in sys.argv; sys.argv=[a for a in sys.argv if a not in ('--equipo','--propia')]   # de serie, ajustes de fábrica y sin nombre de piloto; con --propia, las configuraciones de los drones de delaCasa
if len(sys.argv)>1 and sys.argv[1]=='dev':
    os.makedirs(R+'/app/dev',exist_ok=True)
    json.dump(L,open(R+'/app/dev/lista.json','w')); h=open(S+'index.html').read(); g=f'<script>const LISTA={json.dumps(L+["sim.wasm"])};</script><script src="/core/build_wasm/sim.js"></script>'+''.join(f'<script src="/app/src/{x}.js"></script>' for x in GUIONES)
    open(R+'/app/dev/juego.html','w').write(h.replace('<!--GUIONES-->',g)); print(len(L),'recursos'); sys.exit()
sal=sys.argv[1] if len(sys.argv)>1 else R+'/app/pirque.html'
ix={}; blob=bytearray(); T={}
for n in L+['sim.wasm']:
    b=open((R+'/core/build_wasm/sim.wasm') if n=='sim.wasm' else A+n,'rb').read(); z=0
    if not n.endswith('.webp'):
        c=gzip.compress(b,9,mtime=0)
        if len(c)<len(b)*.97: b,z=c,1
    ix[n]=[len(blob),len(b),z]; blob+=b; T[n]=len(b)
h=open(S+'index.html').read(); css=open(S+'estilo.css').read(); js='\n'.join(open(S+x+'.js').read().replace('</script','<\\/script') for x in GUIONES); sim=open(R+'/core/build_wasm/sim.js').read().replace('</script','<\\/script')
b64=lambda a,b: base64.b64encode(bytes(blob[a:b])).decode()
app=os.path.isdir(sal)      # carpeta: página más ficheros de datos sueltos (lo que va dentro de la aplicación del Mac); fichero: todo en un HTML
if app:
    P=12*(1<<20); n=(len(blob)+P-1)//P; tr='<script src="ajustes_motor.js"></script>\n'
    open(sal+'/ajustes_motor.js','w').write(open(R+'/app/mac/ajustes_motor.js').read())
    for i in range(n): open(f'{sal}/datos_{i+1}.js','w').write(f'(window.TROZOS=window.TROZOS||[]).push("{b64(i*P,(i+1)*P)}");\n'); tr+=f'<script src="datos_{i+1}.js"></script>\n'
else:
    P=3*(1<<20); tr=''.join(f'<script type="application/octet-stream" data-t="{i}">{b64(i*P,(i+1)*P)}</script>\n' for i in range((len(blob)+P-1)//P))
ico=base64.b64encode(open(S+'icono.png','rb').read()).decode()   # el que sale en la barra de tareas de Windows
h=h.replace('<!--ICONO-->','<link rel="icon" type="image/png" href="data:image/png;base64,'+ico+'">').replace('<link rel="stylesheet" href="/app/src/estilo.css">','<style>'+css+'</style>').replace('<!--GUIONES-->',('<script>window.EDICION="equipo";</script>\n' if EQUIPO else '')+tr+f'<script>const PAQUETE_IX={json.dumps(ix)}; window.PAQUETE=PAQUETE_IX;</script><script>{sim}</script><script>{js}</script>')
if app: sal+='/pirque.html'
open(sal,'w').write(h); print(sal,round(len(h)/1e6,1),'MB; datos',round(len(blob)/1e6,1),'MB;',', '.join(f'{k} {v/1e6:.2f}' for k,v in sorted(T.items(),key=lambda x:-x[1])[:6]))
