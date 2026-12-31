"""La misma trazada, un poco más despacio: para el dron que la roza o no llega a sus empujes. estira.py entrada.json salida.json 1.01 (un 1 % más de tiempo)
La mirada va repartida por igual en toda la vuelta, así que no hay que tocarla"""
import sys,json
L=json.load(open(sys.argv[1])); k=float(sys.argv[3])
for X in (L,L.get('salida')):
    if not X: continue
    X['T']=[round(t*k,7) for t in X['T']]; X['v']=[[round(c/k,5) for c in v] for v in X['v']]; X['a']=[[round(c/k/k,4) for c in a] for a in X['a']]
for x in ('t','vuelta','tv','ts'):
    for X in (L,L.get('salida') or {}):
        if isinstance(X.get(x),(int,float)): X[x]=round(X[x]*k,7)
L['info']['vuelta']=round(L['info']['vuelta']*k,2); L['info']['estirada']=k; json.dump(L,open(sys.argv[2],'w'))
