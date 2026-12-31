"""Convierte las pistas de Velocidrone de Pirque al marco del simulador (x este, y norte, z arriba; origen en el centro del césped)."""
import json,sys,numpy as np
sys.path.insert(0,'/home/claude/work/an')
import plan
B=plan.B; P=plan.P
CA,SA=np.cos(np.radians(12.2)),np.sin(np.radians(12.2))
OX,OY=-23.74,-17.63
def w2(xv,zv):
    dx,dz=xv+66.5,zv-86.0; return np.array([OX-CA*dx+SA*dz, OY-SA*dx-CA*dz])
def dirw(d): # vector Velocidrone (x,y,z) -> mundo
    return np.array([-CA*d[0]+SA*d[2], -SA*d[0]-CA*d[2], d[1]])
def pt(p): xy=w2(p[0],p[2]); return np.array([xy[0],xy[1],p[1]])
NAMES={'PIRQUE GP2':'Pirque GP','DRC Pirque GP1':'Pirque GP1','PIRQUE TRAINING TRACK 1':'Pirque Training Track'}
def load(name):
    d=json.load(open(B+f'pistas Pirque (JSON de Velocidrone)/{name}.json')); gates=[]; objs=[]
    for g in sorted(d['gates'],key=lambda g:g['gate']):
        W=plan.world(g); R=W[:3,:3]; pid=g['prefab']; pn=P[str(pid)]['name']
        s=np.linalg.norm(R,axis=0); Rn=R/s
        n=-Rn[:,2] if pid==285 else (-Rn[:,0] if pid==88 else -Rn[:,2])
        gates.append(dict(i=g['gate'],prefab=pid,name=pn,p=pt(W[:3,3]).tolist(),n=dirw(n).tolist(),ax=[dirw(Rn[:,k]).tolist() for k in range(3)],s=s.tolist(),start=bool(g['start']),finish=bool(g['finish']),lap1=bool(g.get('lap1only',False))))
    for b in d['barriers']:
        p=P.get(str(b['prefab']))
        if not p: continue
        W=plan.world(b); R=W[:3,:3]; s=np.linalg.norm(R,axis=0); Rn=R/s
        objs.append(dict(prefab=b['prefab'],name=p['name'],type=p['type'],p=pt(W[:3,3]).tolist(),x=dirw(Rn[:,0]).tolist(),up=dirw(Rn[:,1]).tolist(),z=dirw(Rn[:,2]).tolist(),s=s.tolist()))
    return dict(name=NAMES[name],gates=gates,objs=objs,keys=[k for k in d if k not in('gates','barriers')],meta={k:d[k] for k in d if k not in('gates','barriers') and not isinstance(d[k],(list,dict))})
if __name__=='__main__':
    from collections import Counter
    for nm in NAMES:
        t=load(nm); print('==',nm,len(t['gates']),len(t['objs']),str(t['meta'])[:300])
        for g in t['gates']: print(g['i'],g['prefab'],g['name'][:18],'p',np.round(g['p'],2),'n',np.round(g['n'],2),'s',np.round(g['s'],2),'S' if g['start'] else '','F' if g['finish'] else '','L1' if g['lap1'] else '')
        c=Counter((o['name'],o['type']) for o in t['objs']); print(c.most_common(60))
        for o in t['objs']:
            if o['type'] in('Gates','Cones','Tools') or 'Flag' in o['name'] or 'Curve' in o['name'] or 'Grid' in o['name']: print('   ',o['name'],np.round(o['p'],2),'x',np.round(o['x'],2),'s',np.round(o['s'],2))

def export(path='/home/claude/sim/assets/pistas.json'):
    """formato propio: puertas con centro en el suelo, rumbo de paso, semiancho y alto; objetos con posición y rumbo"""
    R=lambda x:round(float(x),3); out=[]
    ST={'PIRQUE GP2':{0:1,1:0,2:0,3:2,4:0,5:1,6:0,7:0,13:2,15:0},'DRC Pirque GP1':{0:1,2:0,4:2,9:0,11:1,14:0,15:0,16:0,17:2,21:1},'PIRQUE TRAINING TRACK 1':{0:1,2:0,6:2,8:0,9:1,11:0,13:0,14:2,20:0,21:1}}
    for k,(nm,vis) in enumerate(NAMES.items()):
        t=load(nm); G=[];O=[]
        for g in t['gates']:
            n=g['n']; yaw=math.atan2(n[1],n[0]); s=g['s']; b=dict(x=R(g['p'][0]),y=R(g['p'][1]),z=R(max(g['p'][2],0)),yaw=R(yaw))
            if g['prefab']==285: b.update(k='p',w=1.6,h=2.56,s=ST[nm].get(g['i'],0))
            elif g['prefab']==88: b.update(k='h',w=R(s[1]),h=R(2*s[2]))
            else: b.update(k='b',w=5.0,h=9.0); a=g['ax'][0]; O.append(dict(k='bandera',x=b['x'],y=b['y'],z=0,yaw=R(math.atan2(-a[1],-a[0])),h=R(4.0*s[1]),s=len(O)%2))
            if g['start']: b['salida']=1
            if g['finish']: b['meta']=1
            G.append(b)
        for o in t['objs']:
            if o['prefab'] in(319,316): a=o['x']; O.append(dict(k='bandera',x=R(o['p'][0]),y=R(o['p'][1]),z=R(max(o['p'][2],0)),yaw=R(math.atan2(-a[1],-a[0])),h=R(3.99*o['s'][1]),s={0:0,1:1,2:2,3:0,4:2,5:1}[sum(q['k']=='bandera' for q in O)%6]))
            if o['prefab']==42: O.append(dict(k='cono',x=R(o['p'][0]),y=R(o['p'][1]),z=0,h=R(.45*o['s'][1])))
            if o['prefab']==90: O.append(dict(k='parrilla',x=R(o['p'][0]),y=R(o['p'][1]),z=0,yaw=R(math.atan2(o['x'][1],o['x'][0]))))
        # el rumbo de la parrilla apunta a la primera puerta
        for o in O:
            if o['k']=='parrilla': g=G[0]; a=math.atan2(g['y']-o['y'],g['x']-o['x']); o['yaw']=R(o['yaw'] if math.cos(o['yaw']-a)>0 else o['yaw']+math.pi)
        out.append(dict(id=['gp2','gp1','entreno'][k],nombre=vis,puertas=G,objetos=O))
    json.dump(out,open(path,'w'),ensure_ascii=False,indent=0); return out
import math
if __name__=='__main__' or True:
    pass
