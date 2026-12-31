"""Mete en assets/drones.bin un dron hecho aparte, sin rehacer los demás:
   SAL=/tmp/x /home/claude/bvenv/bin/python env/drones/modelos.py STB5 ; python3 env/drones/cambia.py /tmp/x"""
import json,os,sys
A=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../../assets')+'/'; H=json.load(open(A+'drones.json')); b=open(A+'drones.bin','rb').read(); n=json.load(open(sys.argv[1]+'/drones.json')); nb=open(sys.argv[1]+'/drones.bin','rb').read()
VT=(H[0]['i']-H[0]['v'])//H[0]['nv']; nue={h['id']:h for h in n}; S=[]; B=[]; off=0
for h in H:
    f,o=(nb,nue[h['id']]) if h['id'] in nue else (b,h); v=f[o['v']:o['v']+o['nv']*VT]; i=f[o['i']:o['i']+o['ni']*4]; S.append({**o,'v':off,'i':off+len(v)}); B+=[v,i]; off+=len(v)+len(i)
open(A+'drones.bin','wb').write(b''.join(B)); json.dump(S,open(A+'drones.json','w')); print('cambiado:',', '.join(nue),off,'bytes')
