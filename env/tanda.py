"""Todas las trazadas de la aplicación, de una vez: trazada.py, mirada2.py y vuelo de los cuatro drones en el núcleo de verdad.
uso: tanda.py carpeta [filtro] [procesos]     filtro: expresión sobre «pista@escala nivel»
Niveles: f rápido (g, el rápido de los drones que no llegan a los empujes de f), m medio, l tranquilo. Cada trazada parte de la del nivel de encima
ORDEN=gfml cambia el orden; DESDE=carpeta parte de la g que haya allí. punta y salto: a qué altura se rodean las banderas y se pasa por encima de las puertas (ver trazada.py)"""
import sys,os,re,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
R='/home/claude/sim/'; O=sys.argv[1]; F=sys.argv[2] if len(sys.argv)>2 else '.'; NP=int(sys.argv[3]) if len(sys.argv)>3 else 3; os.makedirs(O,exist_ok=True)
C='tve=.8 gmax=88 mar_z=.38 cruce=32 it=520 fondo=.5 '; A,B='punta=.30 salto=1.8 ','punta=.45 salto=1.3 '; Q='q4=142 q6=188 q8=242 q10=288 q13=340 '
NIV=dict(f=(C+Q+A+'fmax=36 wmax=7.8 amax=85 zona=.50 ancho=.90 mposte=.45 margen=.40 ve=15','cam=35 rmax=320 adel=.9 suelta=.18 wsig=.8 wr=.03 wa=.006 wcam=.15 tcam=.45'),
         g=(C+Q+A+'fmax=30 wmax=7.0 amax=75 zona=.52 ancho=.95 mposte=.46 margen=.41 ve=15 jerk=1e-6','cam=35 rmax=300 adel=.9 suelta=.20 wsig=.8 wr=.03 wa=.008 wcam=.15 tcam=.45'),
         m=(C+Q+B+'fmax=26 wmax=6.0 amax=55 zona=.55 ancho=1.0 mposte=.48 margen=.42 ve=15 jerk=4e-6 snap=5e-9 vmax=22','cam=30 rmax=260 adel=1.1 suelta=.25 wsig=.8 wr=.05 wa=.02 wcam=.15 tcam=.6'),
         l=(C+Q+B+'fmax=18.4 wmax=4.0 amax=30 zona=.58 ancho=1.0 mposte=.50 margen=.42 ve=15 jerk=2e-5 snap=5e-8 vmax=16','cam=25 rmax=200 adel=1.3 suelta=.35 wsig=.8 wr=.08 wa=.06 wcam=.15 tcam=.8'))
T=[(p,e) for e in ('0.78','1') for p in ('entreno','gp1','gp2')]+[('xibalba','0.78')]
def corre(*a,t=400): r=subprocess.run([str(x) for x in a],capture_output=True,text=True,timeout=t); return (r.stdout+r.stderr).strip().split('\n')
def cadena(pe):
    p,e=pe; pre='l' if e=='1' else 'r'; ant=f'{R}env/lineas/{pre}_{p}_f.json'
    if os.path.exists(f"{os.environ.get('DESDE','')}/{pre}_{p}_g_t.json"): ant=f"{os.environ['DESDE']}/{pre}_{p}_g_t.json"
    for n in os.environ.get('ORDEN','fgml'):
        t0=time.time(); b=f'{O}/{pre}_{p}_{n}'; res=[]
        if not re.search(F,f'{p}@{e} {n}'):
            if os.path.exists(b+'_t.json'): ant=b+'_t.json'
            continue
        try:
            if not os.path.exists(b+'_t.json'): r=corre('python3',R+'env/trazada.py',f'{p}@{e}',ant,b+'_t.json',*NIV[n][0].split()); open(b+'_t.log','w').write('\n'.join(r)); res.append(r[-1][:90]); assert os.path.exists(b+'_t.json'),r[-1][:200]
            ant=b+'_t.json'; r=corre('python3',R+'env/mirada2.py',f'{p}@{e}',ant,b+'_m.json',*NIV[n][1].split()); open(b+'_m.log','w').write('\n'.join(r)); corre('python3',R+'env/linea_app.py',b+'_m.json',b+'.json')
            for d in ('STB5','FOX','TT','TTHD'):
                r=subprocess.run(['node',R+'env/vuela_linea.cjs',b+'.json',f'{b}_{d}.vuelo','1,1,1'],capture_output=True,text=True,timeout=200,env=dict(os.environ,DRON=d,ESCALA=e)); q=(r.stdout+r.stderr).strip().split('\n')[-1]; res.append(d+' '+re.sub(r'^(\w+) \S+ ',r'\1 ',q)[:235])
        except Exception as x: res.append('FALLO '+str(x)[:300])
        L=json.load(open(b+'_t.json')) if os.path.exists(b+'_t.json') else {}; print(f"== {pre}_{p} {n} · vuelta {L.get('info',{}).get('vuelta')} s · {time.time()-t0:.0f} s\n   "+'\n   '.join(res),flush=True)
with ThreadPoolExecutor(NP) as ex: list(ex.map(cadena,T))
