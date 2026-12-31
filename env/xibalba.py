"""Xibalba (Latam 2027, México) llevada al campo de Pirque: misma sucesión de pasos y mismos sentidos que en Velocidrone, girada media vuelta para que
la salida quede del lado de los pilotos y con las distancias entre estructuras al 70 %. Las estructuras son módulos de 2 m, los tubos que ya usan.
Medidas en metros reales. Coordenadas de montaje: X, distancia a la pared este del establo; S, metros hacia el sur desde su esquina noreste (en negativo,
hacia el norte). python3 env/xibalba.py -> añade o sustituye la pista en assets/pistas.json"""
import json,math
R='/home/claude/sim/'
A=math.radians(12.2); CA,SA=math.cos(A),math.sin(A); U0,V0=-21.04,2.07      # giro del establo y su esquina noreste en el marco del campo
H1,H2=1.20,2.00                                                            # cubos: postes de la entrada y de la salida
INC=math.asin((H2-H1)/2); FONDO=2*math.cos(INC); PICADO=INC-math.pi/2       # techo con tubos de 2 m; rumbo del plano que se cruza bajando
def mundo(X,S):
    u,v=X+U0,V0-S; return u*CA-v*SA,u*SA+v*CA
r3=lambda x:round(float(x),3)
def lugar(X,S,rumbo=0.):                                                   # rumbo en grados: 0, alejándose del establo; 90, hacia el norte del campo
    x,y=mundo(X,S); return dict(x=r3(x),y=r3(y),yaw=r3(math.radians(rumbo)+A))
E,N,W,Z=0,90,180,-90
# ---------------------------------------------------------------- estructuras
ROJO,BLANCO,NEGRO,GRIS=0,1,2,3
EST=[]
def mod(g,X,S,rumbo,z,t,e=ROJO,c=None): EST.append(dict(g=g,k='mod',X=X,S=S,rumbo=rumbo,**lugar(X,S,rumbo),z=float(z),t=t,e=e,**({} if c is None else dict(c=c))))
def cubo(g,X,S,rumbo): EST.append(dict(g=g,k='cubo',X=X,S=S,rumbo=rumbo,**lugar(X,S,rumbo),h0=H1,h1=H2,fondo=r3(FONDO),e=ROJO,c=3))
mod('Salida y meta',13.5,7,E,0,'puerta',ROJO)
cubo('Cubo 1',16.5,21,E)
GA=(37.0,20.5); RA=21.                                                     # puerta de la bandera A, girada 21° como en la original
mod('Puerta A',*GA,RA,0,'puerta',BLANCO)
for X,s in ((41.5,Z),(45.5,Z)):                                            # torre 1: dos escaleras de dos pisos y una lona entre ellas
    for z in (0,2): mod('Torre 1',X,7,s if (X<43 or z==0) else N,z,'puerta',ROJO)
for z in (0,2): mod('Torre 1',43.5,7,Z,z,'lona',c=1)
for z in (0,2): mod('Torre 2',33,8,W,z,'lona',c=1)                         # torre 2 (la de Hobbywing): L con tres pisos y ventana
mod('Torre 2',33,8,W,4,'puerta',ROJO)
mod('Torre 2',33,10,E,0,'lona',c=1); mod('Torre 2',33,10,E,2,'puerta',ROJO)
mod('Torre 2',33,12,E,0,'lona',c=1)                                        # la lona baja de la original mide tres anchos (9,5 m)
mod('Torre 2',32,7,Z,2,'ventana',ROJO)
mod('Torre 3',22.5,6,W,0,'lona',c=0)                                       # torre 3 (la de Gemfan): tres anchos, tres pisos y ventana
mod('Torre 3',22.5,6,W,2,'puerta',ROJO); mod('Torre 3',22.5,6,W,4,'puerta',ROJO)
for z in (0,2): mod('Torre 3',22.5,4,W,z,'lona',c=0)
mod('Torre 3',22.5,2,W,0,'puerta',ROJO)
mod('Torre 3',23.5,7,N,2,'ventana',ROJO)
GD=(28.5,-3.0); RD=17.                                                     # puerta alta suelta (la de DJI), girada 17°
mod('Puerta alta',*GD,RD,0,'lona',c=0); mod('Puerta alta',*GD,RD,2,'puerta',ROJO)
cubo('Cubo 2',38.0,-7.5,W)
GB=(26.0,-7.5); mod('Puerta B',*GB,W,0,'puerta',BLANCO)
TN=(14.5,-7.0)                                                             # torre negra: se entra por arriba, se sale por el piso 2 y se vuelve por el 1
for X,S,s,t in ((TN[0]-1,TN[1],E,'lona'),(TN[0],TN[1]-1,Z,'lona'),(TN[0],TN[1]+1,Z,'lona'),(TN[0]+1,TN[1],E,'hueco')): mod('Torre negra',X,S,s,2,t,NEGRO,2 if t=='lona' else None)
for X,S,s,t in ((TN[0]-1,TN[1],E,'lona'),(TN[0]+1,TN[1],W,'lona'),(TN[0],TN[1]-1,Z,'puerta'),(TN[0],TN[1]+1,Z,'puerta')): mod('Torre negra',X,S,s,0,t,NEGRO,2 if t=='lona' else None)
VA=(13.75,1.0)                                                             # valla de 4 x 2 m, dos módulos cerrados (en la original, 4,1 x 2,0)
for X in (VA[0]-1,VA[0]+1): mod('Valla',X,VA[1],Z,0,'lona',NEGRO,3)
GC=(10.15,1.0); mod('Puerta C',*GC,Z,0,'puerta',ROJO)
# ---------------------------------------------------------------- banderas: en el plano de su puerta, a 35 cm del poste
def junto(G,rumbo,lado,d=1.35): a=math.radians(rumbo+90*lado); return G[0]+d*math.cos(a),G[1]-d*math.sin(a)
F1=(17.5,14.0); FA=junto(GA,RA,1); F2=(38.5,1.5); FB=junto(GB,W,-1); FC=(11.5,1.0)
BAND=[('Bandera 1',F1,3),('Bandera A',FA,0),('Bandera 2',F2,2),('Bandera B',FB,0),('Bandera C',FC,1)]
OBJ=[dict(k='bandera',g=n,X=r3(p[0]),S=r3(p[1]),**{**lugar(*p),'yaw':r3(a)},z=0,h=2.85,pie=1.0,s=s) for (n,p,s),a in zip(BAND,(A+math.pi/2,A+math.radians(RA-90),A,A-math.pi/2,A+math.pi/2))]
SAL=(8.0,7.0); OBJ.append(dict(k='parrilla',X=SAL[0],S=SAL[1],**lugar(*SAL),z=0))
# ---------------------------------------------------------------- pasos, en el orden y el sentido de la original (n, su número allí)
PAS=[]
def paso(n,t,X,S,rumbo,z,**k): PAS.append(dict(n=n,t=t,X=r3(X),S=r3(S),rumbo=rumbo,**lugar(X,S,rumbo),z=r3(z),**k))
hueco=lambda n,t,X,S,rumbo,z,**k: paso(n,t,X,S,rumbo,z,k='v',w=1.,h=2.,iw=.70,ih=1.70,**k)
def zona(n,t,P,hacia,rumbo,z0,alto,ancho): a=math.radians(hacia); paso(n,t,P[0]+ancho/2*math.cos(a),P[1]-ancho/2*math.sin(a),rumbo,z0,k='h',w=ancho/2,h=alto,pega=1 if ((hacia-rumbo)%360)>180 else -1)   # pega: en qué extremo de la zona, a lo ancho, está lo que se rodea
def picado(n,t,X,S,rumbo): a=math.radians(rumbo); paso(n,t,X-FONDO*math.cos(a),S+FONDO*math.sin(a),rumbo,H1,k='v',inc=r3(PICADO),w=1.,h=2.,iw=.70,i0=.30,ih=1.70)
hueco(0,'Salida y meta',13.5,7,E,0,salida=1,meta=1)
zona(1,'Bandera 1',F1,E,Z,0,6,5)
picado(2,'Cubo 1, por arriba',16.5,21,E)
paso(3,'Cubo 1, salida',16.5,21,E,0,k='v',w=1.,h=2.,iw=.95,ih=1.72)
zona(4,'Por encima de la puerta A',FA,RA-90,RA,2.0,5,4.4)
zona(5,'Vuelta a la bandera A',FA,RA+90,RA+180,0,5,4.5)
hueco(6,'Puerta A',*GA,RA,0)
zona(7,'Torre 1, por fuera',(40.5,7),W,N,0,5,4.5)
hueco(8,'Torre 1, piso 1 oeste',41.5,7,Z,0)
zona(9,'Torre 1, por fuera',(40.5,7),W,N,0,5,4.5)
hueco(10,'Torre 1, piso 2 oeste',41.5,7,Z,2)
hueco(11,'Torre 1, piso 2 este',45.5,7,N,2)
hueco(12,'Torre 1, piso 1 este',45.5,7,Z,0)
zona(13,'Bandera 2',F2,N,W,0,6,5)
hueco(14,'Torre 2, ventana',32,7,Z,2)
hueco(15,'Torre 2, piso 2',33,10,E,2)
hueco(16,'Torre 2, piso 3',33,8,W,4)
hueco(17,'Torre 3, piso 3',22.5,6,W,4)
hueco(18,'Torre 3, ventana',23.5,7,N,2)
hueco(19,'Torre 3, piso 2',22.5,6,W,2)
hueco(20,'Torre 3, piso 1',22.5,2,W,0)
hueco(21,'Puerta alta, piso 2',*GD,RD,2)
picado(22,'Cubo 2, por arriba',38.0,-7.5,W)
paso(23,'Cubo 2, salida',38.0,-7.5,W,0,k='v',w=1.,h=2.,iw=.95,ih=1.72)
hueco(24,'Puerta B',*GB,W,0)
zona(25,'Vuelta a la bandera B',FB,N,E,0,5,4.5)
zona(26,'Por encima de la puerta B',FB,Z,W,2.0,5,4.4)
paso(27,'Torre negra, por arriba',TN[0]-1,TN[1],E,4,k='v',inc=r3(-math.pi/2),w=1.,h=2.,iw=.95,i0=.05,ih=1.95)
paso(28,'Torre negra, piso 2',TN[0]+1,TN[1],E,2,k='v',w=1.,h=2.,iw=.95,ih=1.92)
hueco(29,'Torre negra, piso 1, entrada',TN[0],TN[1]-1,Z,0)
hueco(30,'Torre negra, piso 1, salida',TN[0],TN[1]+1,Z,0)
zona(33,'Por encima de la valla',FC,E,Z,2.0,5,4.25)
hueco(34,'Puerta C',*GC,Z,0)
# ---------------------------------------------------------------- ayudas para calcular la trazada: puntos de paso que no puntúan y que dicen por qué lado
# se da cada vuelta, como en el vídeo. Son ventanas que empiezan en lo que se rodea (el poste, el cubo) y se abren hacia fuera: la vuelta puede ir tan pegada como
# deje el margen. (tras el paso n; X y S de lo que se rodea; hacia dónde se abre; rumbo; ancho; altura mínima y máxima)
AYUDAS=[(1,15.6,22.0,Z,W,4.,.5,4.2),(1,14.67,21.0,W,N,4.5,1.0,5.2),   # cubo 1: 270 grados a la derecha, subiendo, y picado
 (11,45.9,6.0,N,W,4.5,.8,4.2),(12,46.5,6.6,E,N,4.,.5,3.4),              # torre 1: horquilla a la izquierda y salida por el lado este
 (17,22.5,7.0,Z,E,4.,2.2,5.4),(19,22.5,1.0,N,E,4.,.5,4.2),              # torre 3: horquilla a la izquierda hacia la ventana, y vuelta entera a la derecha
 (21,39.83,-7.0,E,N,4.5,1.0,5.2),                                       # cubo 2: vuelta a la izquierda y picado
 (26,14.6,-7.0,W,Z,4.5,4.3,7.2),(28,15.5,-8.0,45,135,4.,.5,3.6),        # torre negra: horquilla por encima y vuelta entera a la izquierda
 (33,9.15,1.0,W,N,4.,.5,3.4)]                                           # puerta C: vuelta entera a la derecha
def ayudas():
    o=[]
    for n,X,S,ha,r,an,z0,z1 in AYUDAS: a=math.radians(ha); o.append(dict(tras=n,k='h',aux=1,**lugar(X+an/2*math.cos(a),S-an/2*math.sin(a),r),z=0.,h=9.,w=an/2,i0=z0,ih=z1,pega=1 if ((ha-r)%360)>180 else -1))
    return o
def pista(): return dict(id='xibalba',nombre='Xibalba en Pirque (Latam 2027)',real=1,puertas=PAS,estructuras=EST,objetos=OBJ)
if __name__=='__main__':
    f=R+'assets/pistas.json'; L=[t for t in json.load(open(f)) if t['id']!='xibalba']; L.insert(1,pista()); json.dump(L,open(f,'w'),ensure_ascii=False,indent=0); json.dump(dict(xibalba=ayudas()),open(R+'env/ayudas.json','w')); print(len(PAS),'pasos',len(EST),'módulos',[t['id'] for t in L])
