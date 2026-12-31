"""De una trazada con su mirada (trazada.py + mirada2.py) a lo que lleva la aplicación: linea_app.py entrada.json salida.json — la mirada, cada 40 ms"""
import sys,json
L=json.load(open(sys.argv[1])); S=L['salida']
def uno_de_cada_dos(M,cierra):
    # la vuelta es cerrada: se parte en un número par de tramos; la salida llega justo al final
    n=len(M); m=max(8,round(n/2)); o=[]
    for i in range(m):
        x=i*n/m if cierra else i*(n-1)/(m-1); k=int(x); f=x-k; a,b=M[k],M[(k+1)%n if cierra else min(n-1,k+1)]; v=[p*(1-f)+q*f for p,q in zip(a,b)]; l=sum(c*c for c in v)**.5; o.append([round(c/l,4) for c in v])
    return o
L['mira']=uno_de_cada_dos(L['mira'],True); S['mira']=uno_de_cada_dos(S['mira'],False); json.dump(L,open(sys.argv[2],'w'))
