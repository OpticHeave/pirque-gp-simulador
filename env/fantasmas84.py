"""Los 84 fantasmas de la aplicación: vuela cada trazada de env/lineas (r_, puertas de Pirque; l_, puertas grandes) con los cuatro drones.
uso: fantasmas84.py carpeta [filtro]      después: node env/fantasmas.cjs junta carpeta
Si un dron no la vuela limpia, prueba con la de repuesto, la que acaba en 2 (r_gp1_f2.json)"""
import sys,os,re,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
R='/home/claude/sim/'; O=sys.argv[1]; F=sys.argv[2] if len(sys.argv)>2 else '.'; os.makedirs(O,exist_ok=True); J=[]
for f in sorted(os.listdir(R+'env/lineas')):
    m=re.fullmatch(r'([rl])_(entreno|gp1|gp2|xibalba)_([fml])\.json',f)
    if m: J+=[(m[2],d,m[3],f,'1' if m[1]=='l' else '0.78') for d in ('STB5','FOX','TT','TTHD')]
J=[j for j in J if re.search(F,' '.join(j))]
def uno(j):
    p,d,n,f,e=j; s=f'{O}/{p}_{e}_{n}_{d}.json'; r=subprocess.run(['node',R+'env/fantasmas.cjs','vuela',p,d,n,f,s,e],capture_output=True,text=True,timeout=300); q=(r.stdout+r.stderr).strip().split('\n')[0][:200]
    if ' BIEN ' in q: return q
    f2=f.replace('.json','2.json'); return uno((p,d,n,f2,e))+' · con '+f2 if os.path.exists(R+'env/lineas/'+f2) else q      # la línea de repuesto, un poco más tranquila
t=time.time(); mal=[]
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(uno,J): print(r,flush=True); ' BIEN ' in r or mal.append(r)
print(f'{len(J)-len(mal)} de {len(J)} limpios, {time.time()-t:.0f} s')
