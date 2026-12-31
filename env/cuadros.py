"""en todas las pistas, tamaños y niveles: ¿cabe el dron en el cuadro de la guía?, ¿toca el cuadro lo que rodea? Con el vuelo del fantasma del STB5"""
import json,glob,os,numpy as np
S='/home/claude/sim/'
def cuadro(g,x):
    c=np.array([g['x'],g['y'],g['z']]); l=np.array(g['l']); u=(x[0]-g['x'])*l[0]+(x[1]-g['y'])*l[1]; z=x[2]-g['z']; pe=g.get('pega',0); W=min(g['w'],max(1,(abs(u-g['borde'])+.35)/2)) if pe else min(g['w'],1.2); u0=g['borde']-pe*W if pe else max(W-g['w'],min(g['w']-W,u)); z0=.04 if z<1.75 else z-1; z1=z0+1.96
    if g['z']>.5: z0,z1=.04,max(2,z+.4)
    elif g['cima']: z0=max(.04,min(z0,g['cima']-g['z']-1.96)); z1=max(z0+1.96,z+.2)
    return u,z,u0,W,z0,z1
mal=[]; n=0; alt=[]
for f in sorted(glob.glob(S+'env/lineas/[rl]_*_[fml].json')):
    b=os.path.basename(f)[:-5]; pre,p,niv=b.split('_'); e='1' if pre=='l' else '0.78'; G=json.load(open(f'{S}env/geo/{p}_{e}.json'))['puertas']; L=json.load(open(f)); P=np.array(L['p'])
    if len(L['pasos'])!=len(G): print(b,'pasos',len(L['pasos']),'puertas',len(G)); continue
    k=0
    for g,i in zip(G,L['pasos']):
        if g.get('aux'): continue
        k+=1
        if g['k']!='h': continue
        n+=1; u,z,u0,W,z0,z1=cuadro(g,P[i]); m=min(W-abs(u-u0),z-z0,z1-z)
        if m<.12: mal.append((b,k,'dron a %.2f del marco'%m,'z %.2f cuadro %.2f-%.2f'%(z,z0,z1)))
        sep=z0-.04 if g['z']>.5 else max(0,g['z']+z0-g['cima'])     # hueco entre el cuadro y lo que hay debajo o al lado
        if g.get('pega') and sep>.05: alt.append((b,k,'base %.2f z %.2f cuadro %.2f-%.2f cima %.2f'%(g['z'],z,z0,z1,g['cima'])))
print(n,'pasos por fuera; con el dron fuera o rozando el marco:',mal[:12]); print('despegados:',len(alt)); print('\n'.join(map(str,alt)))
