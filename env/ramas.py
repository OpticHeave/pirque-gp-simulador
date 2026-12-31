"""Modela ramitas con hojas de cada especie en Blender y las renderiza de frente: albedo+alfa, normal y oclusión.
Uso: python ramas.py celda...   (cada celda = una textura de 512x512, o 1536x512 en las hojas de palmera)"""
import bpy, numpy as np, sys, math, os
OUT='/home/claude/sim/assets/hojas/'; rng=None
def mat_emit(kind):
    m=bpy.data.materials.new(kind); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission'); nt.links.new(e.outputs[0],o.inputs[0])
    if kind=='alb': a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='Col'; nt.links.new(a.outputs['Color'],e.inputs[0])
    elif kind=='nor':
        g=nt.nodes.new('ShaderNodeNewGeometry'); v=nt.nodes.new('ShaderNodeVectorMath'); v.operation='MULTIPLY_ADD'; v.inputs[1].default_value=(.5,.5,.5); v.inputs[2].default_value=(.5,.5,.5); nt.links.new(g.outputs['Normal'],v.inputs[0]); nt.links.new(v.outputs[0],e.inputs[0])
    else:
        a=nt.nodes.new('ShaderNodeAmbientOcclusion'); a.samples=8; a.inputs['Distance'].default_value=kind_ao; nt.links.new(a.outputs['Color'],e.inputs[0])
    return m
kind_ao=0.12
def leaf_shape(kind,n=7):
    """contorno: t (0 pecíolo..1 punta), semiancho relativo"""
    t=np.linspace(0,1,n)
    w={'lanc':np.sin(np.pi*t**0.62)**1.0*(1-t*0.25),'ovada':np.sin(np.pi*t**0.75)**0.8,'triang':np.where(t<.25,(t/.25)**.6,((1-t)/.75)**.85),'lin':np.minimum(1,np.minimum(t/.08+.35,(1-t)/.18+.02)),'aguja':np.minimum(1,(1-t)/.12+.05),'redonda':np.sqrt(np.clip(1-(2*t-1)**2,0,1))}[kind]
    w=w.copy(); w[0]=max(w[0]*0,0.04) if kind not in('aguja','lin') else w[0]; w[-1]=0.02; return t,w
class Build:
    def __init__(s): s.v=[];s.f=[];s.c=[];s.n=0
    def leaf(s,p,d,up,L,W,kind,col,curl=0.25,fold=0.25,n=7,vein=0.12):
        d=d/np.linalg.norm(d); side=np.cross(d,up); side/=max(np.linalg.norm(side),1e-6); nn=np.cross(side,d)
        t,w=leaf_shape(kind,n); ax=p+np.outer(t*L,d)-np.outer((t**2)*L*curl,nn if False else np.array([0,0,1.0])*0+nn)
        off=W*0.5*w; a=ax-np.outer(off,side)+np.outer(off*fold,nn); b=ax+np.outer(off,side)+np.outer(off*fold,nn)
        V=np.concatenate([a,ax,b]); k=s.n; s.v.append(V); s.n+=3*n
        for i in range(n-1):
            s.f.append((k+i,k+i+1,k+n+i+1,k+n+i)); s.f.append((k+n+i,k+n+i+1,k+2*n+i+1,k+2*n+i))
        j=(1+rng.normal(0,.06,3)); c=np.clip(col*j,0,1); ce=c*(1+rng.normal(0,.05)); cm=np.clip(c*(1+vein*2)+vein*0.04,0,1)
        s.c.append(np.concatenate([np.tile(ce,(n,1)),np.tile(cm,(n,1)),np.tile(ce*.95,(n,1))]))
    def tube(s,P,r0,r1,col,k=5):
        P=np.asarray(P); m=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; ref=np.array([.3,.2,.9]); base=s.n; rr=np.linspace(r0,r1,m)
        for i in range(m):
            a=np.cross(T[i],ref); a/=max(np.linalg.norm(a),1e-6); b=np.cross(T[i],a); an=np.arange(k)*2*np.pi/k; s.v.append(P[i]+rr[i]*(np.outer(np.cos(an),a)+np.outer(np.sin(an),b))); s.c.append(np.tile(col*(1+rng.normal(0,.08)),(k,1)))
        s.n+=m*k
        for i in range(m-1):
            for j in range(k): s.f.append((base+i*k+j,base+i*k+(j+1)%k,base+(i+1)*k+(j+1)%k,base+(i+1)*k+j))
    def mesh(s):
        me=bpy.data.meshes.new('m'); V=np.concatenate(s.v); me.from_pydata(V.tolist(),[],s.f); C=np.concatenate(s.c); at=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel()); me.shade_smooth(); return bpy.data.objects.new('o',me)
def curve(p,d,L,n,droop,wig,rs):
    P=[np.array(p,float)]; d=np.array(d,float); d/=np.linalg.norm(d)
    for i in range(n): d=d+np.array([0,-droop,0])/n+rs.normal(0,wig,3)*np.array([1,1,.6]); d/=np.linalg.norm(d); P.append(P[-1]+d*L/n)
    return np.array(P)
# plano de la textura: x horizontal, y vertical (arriba), z hacia la cámara. La ramita nace abajo-centro (0,-0.5)
G=lambda r,g,b:np.array([r,g,b])
def twig_generic(b,rs,p0,d0,L,droop,nsub,subL,leafL,leafW,kind,col,per,angle,r0=.006,bark=G(.16,.12,.08),leafdroop=.3,curl=.25,fold=.25,sub_ang=55,spread_z=.6,colvar=.18,tip=True):
    main=curve(p0,d0,L,14,droop,.05,rs); b.tube(main,r0,r0*.35,bark)
    stems=[main]
    for k in range(nsub):
        u=(k+.6)/nsub*.92+.04; i=u*13; q=main[int(i)]+(main[int(i)+1]-main[int(i)])*(i%1); t=main[int(i)+1]-main[int(i)]; t/=np.linalg.norm(t); a=math.radians(sub_ang*(1+rs.normal(0,.18)))*(1 if k%2 else -1); c,s=math.cos(a),math.sin(a)
        d=np.array([t[0]*c-t[1]*s,t[0]*s+t[1]*c,rs.normal(0,spread_z)]); Ls=subL*(1-.45*u)*(1+rs.normal(0,.15)); st=curve(q,d,Ls,8,droop*1.3,.06,rs); b.tube(st,r0*.45,r0*.18,bark,4); stems.append(st)
    for si,st in enumerate(stems):
        n=int(per*np.sum(np.linalg.norm(np.diff(st,axis=0),axis=1)))
        for j in range(n):
            u=(j+rs.random()*.8)/n; u=.1+.9*u if si else .25+.75*u; i=min(u*(len(st)-1),len(st)-1.001); q=st[int(i)]+(st[int(i)+1]-st[int(i)])*(i%1); t=st[int(i)+1]-st[int(i)]; t/=np.linalg.norm(t)
            a=math.radians(angle*(1+rs.normal(0,.25)))*(1 if j%2 else -1); c,s=math.cos(a),math.sin(a); d=np.array([t[0]*c-t[1]*s,t[0]*s+t[1]*c,rs.normal(0,.55)]); d[1]-=leafdroop
            up=np.array([rs.normal(0,.45),rs.normal(0,.45)+.25,1.0]); sc=1+rs.normal(0,.18); cc=col*(1+rs.normal(0,colvar))*np.array([1+rs.normal(0,.10),1,1+rs.normal(0,.08)]); b.leaf(q,d,up,leafL*sc,leafW*sc,kind,np.clip(cc,.002,1),curl,fold)
def cell(name):
    global rng; rs=rng=np.random.default_rng(abs(hash(name))%2**31 if False else sum(ord(c)*(i+7)**2 for i,c in enumerate(name))); b=Build(); asp=1; R=np.array
    n=int(name[-1]); base=name[:-1]
    if base=='euca': # eucalipto: hojas lanceoladas colgantes, verde grisáceo
        for k in range(3): twig_generic(b,rs,R([-.02+.1*(k-1),.02-.5+.0*k,-.03*k]),R([.45*(k-1)+rs.normal(0,.1),1,0]),.98,.9,9,.36,.15,.022,'lanc',G(.085,.115,.055),26,38,.005,G(.25,.16,.10),1.0,.3,.15)
    elif base=='schi': # pimiento: hojas pinnadas colgantes
        for k in range(9):
            st=curve(R([-.42+.105*k+rs.normal(0,.02),.5-.08*rs.random(),rs.normal(0,.06)]),R([rs.normal(0,.18),-1,rs.normal(0,.12)]),.95*(1-.25*rs.random()),12,.4,.05,rs); b.tube(st,.003,.0012,G(.16,.17,.08),4)
            for j in range(13):
                i=(j+.5)/13*11.9; q=st[int(i)]; sg=1 if j%2 else -1; rch=curve(q,R([sg*.75+rs.normal(0,.2),-.75,rs.normal(0,.5)]),.17*(1-.2*rs.random()),7,.6,.04,rs); b.tube(rch,.0012,.0008,G(.12,.15,.06),3); cc=G(.085,.135,.045)*(1+rs.normal(0,.18))
                for m in range(14):
                    p=rch[min(int(m/2)+0,6)]+(rch[min(int(m/2)+1,7)]-rch[min(int(m/2),6)])*.5; t=rch[-1]-rch[0]; t/=np.linalg.norm(t); s2=1 if m%2 else -1; d=R([-t[1]*s2*.9+t[0]*.5,t[0]*s2*.9+t[1]*.5,rs.normal(0,.25)]); b.leaf(p,d,R([rs.normal(0,.3),.2,1]),.042,.0065,'lanc',np.clip(cc*(1+rs.normal(0,.08)),0,1),.1,.1,4)
    elif base=='ever': # perenne de hoja ovada oscura y brillante (quillay, magnolio)
        for k in range(3): twig_generic(b,rs,R([.10*(k-1),-.5,-.05*k]),R([.55*(k-1)+rs.normal(0,.1),1,0]),.92,.1,9,.34,.075,.036,'ovada',G(.045,.085,.028),44,52,.006,G(.12,.09,.06),.1,.2,.3)
    elif base=='broa': # frondoso caduco (plátano, acacio, nogal)
        for k in range(3): twig_generic(b,rs,R([.11*(k-1),-.5,-.05*k]),R([.6*(k-1)+rs.normal(0,.1),1,0]),.92,.15,8,.36,.10,.062,'ovada',G(.075,.135,.032),30,55,.006,G(.14,.10,.07),.25,.25,.2)
    elif base=='popl': # álamo: hoja triangular con pecíolo, ramitas hacia arriba
        for k in range(4): twig_generic(b,rs,R([.13*(k-1.5),-.5,-.05*k]),R([.22*(k-1.5)+rs.normal(0,.05),1,0]),.96,-.2,8,.28,.062,.055,'triang',G(.085,.150,.035),34,60,.005,G(.20,.18,.13),.35,.15,.1,sub_ang=32)
    elif base=='oliv': # olivo
        for k in range(4): twig_generic(b,rs,R([.10*(k-1.5),-.5,-.04*k]),R([.4*(k-1.5)+rs.normal(0,.1),1,0]),.92,.25,9,.30,.055,.011,'lanc',G(.115,.135,.085) if k%2 else G(.075,.10,.05),52,42,.005,G(.20,.18,.15),.1,.15,.2)
    elif base=='pino': # pino: penachos de acículas largas
        for k in range(3):
            st=curve(R([.16*(k-1),-.5,-.04*k]),R([.5*(k-1),1,0]),.88,12,-.2,.05,rs); b.tube(st,.009,.004,G(.17,.11,.07)); tips=[st]
            for j in range(5): q=st[3+j*2]; s2=1 if j%2 else -1; sb=curve(q,R([s2*.9,.7,rs.normal(0,.5)]),.28*(1-.09*j),7,-.35,.05,rs); b.tube(sb,.005,.003,G(.17,.11,.07),4); tips.append(sb)
            for st2 in tips:
                L=len(st2)
                for j in range(150):
                    u=.25+.75*rs.random(); i=min(u*(L-1),L-1.001); q=st2[int(i)]+(st2[int(i)+1]-st2[int(i)])*(i%1); t=st2[int(i)+1]-st2[int(i)]; t/=np.linalg.norm(t); r=rs.normal(0,1,3); r-=t*(r@t); r/=np.linalg.norm(r); d=t*(.55+.35*rs.random())+r*.8; b.leaf(q,d,R([0,0,1.]),.115*(1+rs.normal(0,.15)),.0024,'aguja',G(.045,.080,.030)*(1+rs.normal(0,.2)),.12,.0,3)
    elif base=='abet': # abeto/cedro: ramas planas con acículas cortas
        for k in range(1):
            st=curve(R([0,-.5,0]),R([rs.normal(0,.05),1,0]),.97,14,0,.03,rs); b.tube(st,.010,.003,G(.15,.10,.07)); subs=[]
            for j in range(20): q=st[min(1+int(j*.62),13)]; s2=1 if j%2 else -1; sb=curve(q,R([s2*1.0,.62,rs.normal(0,.25)]),.50*(1-.043*j)+.05,9,.05,.04,rs); b.tube(sb,.0045,.0015,G(.15,.10,.07),4); subs.append(sb)
            sub2=[]
            for sb in subs:
                for j in range(8): 
                    q=sb[min(1+j,8)]; t=sb[-1]-sb[0]; t/=np.linalg.norm(t); s2=1 if j%2 else -1; d=R([t[0]*.75-t[1]*s2*.66,t[1]*.75+t[0]*s2*.66,rs.normal(0,.2)]); x=curve(q,d,.12*(1-.07*j)+.02,4,.05,.03,rs); sub2.append(x)
            for st2 in [st]+subs+sub2:
                L=np.sum(np.linalg.norm(np.diff(st2,axis=0),axis=1)); m=len(st2)
                for j in range(int(L*330)):
                    i=min(rs.random()*(m-1),m-1.001); q=st2[int(i)]+(st2[int(i)+1]-st2[int(i)])*(i%1); t=st2[int(i)+1]-st2[int(i)]; t/=np.linalg.norm(t); s2=1 if j%2 else -1; d=R([t[0]*.6-t[1]*s2*.8,t[1]*.6+t[0]*s2*.8,rs.normal(0,.45)]); b.leaf(q,d,R([0,0,1.]),.026*(1+rs.normal(0,.2)),.0026,'aguja',G(.040,.075,.036)*(1+rs.normal(0,.2)),.0,.0,3)
    elif base=='cipr' and n==1: # ciprés de Monterrey / Leyland: pluma abierta, puntas claras
        for k in range(3):
            st=curve(R([.05*(k-1),-.5+.03*abs(k-1),-.05*k]),R([.42*(k-1)+rs.normal(0,.05),1,rs.normal(0,.1)]),.97*(1-.16*abs(k-1)),14,-.10,.04,rs); b.tube(st,.0075,.0022,G(.13,.095,.065),4)
            for j in range(22):
                u=(j+.6)/22; i=min((.08+.90*u)*13.9,13.9); q=st[int(i)]+(st[min(int(i)+1,14)]-st[int(i)])*(i%1); t=st[min(int(i)+1,14)]-st[int(i)]; t/=np.linalg.norm(t); s2=1 if j%2 else -1; a=math.radians(40*(1+rs.normal(0,.14)))*s2; c,s_=math.cos(a),math.sin(a); d=R([t[0]*c-t[1]*s_,t[0]*s_+t[1]*c,rs.normal(0,.35)]); L1=(.34*(1-.62*u)+.05)*(1+rs.normal(0,.14)); sb=curve(q,d,L1,8,-.22,.05,rs); b.tube(sb,.0040,.0014,G(.09,.085,.045),4)
                for m in range(int(5+L1*34)):
                    v=(m+.7)/int(5+L1*34); i2=min((.06+.93*v)*7.9,7.9); q2=sb[int(i2)]+(sb[min(int(i2)+1,8)]-sb[int(i2)])*(i2%1); t2=sb[min(int(i2)+1,8)]-sb[int(i2)]; t2/=np.linalg.norm(t2); s3=1 if m%2 else -1; a2=math.radians(38*(1+rs.normal(0,.2)))*s3; c2,s2_=math.cos(a2),math.sin(a2); d2=R([t2[0]*c2-t2[1]*s2_,t2[0]*s2_+t2[1]*c2,rs.normal(0,.45)]); L2=(.085*(1-.45*v)+.018)*(1+rs.normal(0,.2)); x=curve(q2,d2,L2,4,-.10,.06,rs); g=.35+.65*v*(.5+.5*u); cc=(G(.050,.072,.026)*(1-g)+G(.120,.150,.048)*g)*(1+rs.normal(0,.12)); b.tube(x,.0034,.0013,cc,4)
                    for w in range(4): p=x[min(w+0,3)]; t3=x[-1]-x[0]; t3/=np.linalg.norm(t3); s4=1 if w%2 else -1; d3=R([t3[0]*.8-t3[1]*s4*.55,t3[1]*.8+t3[0]*s4*.55,rs.normal(0,.4)]); b.leaf(p,d3,R([0,0,1.]),.026*(1+rs.normal(0,.2)),.0042,'lin',np.clip(cc*(1+rs.normal(0,.10)),0,1),.0,.15,3)
    elif base=='cipr': # ciprés: ramillas de escamas
        for k in range(11):
            st=curve(R([-.10+.02*k+rs.normal(0,.02),-.5+.05*k,rs.normal(0,.05)]),R([(-1 if k%2 else 1)*(.55+.02*k)*rs.random()*1.4,1,rs.normal(0,.2)]),.80*(1-.045*k),10,-.35,.05,rs); b.tube(st,.006,.002,G(.14,.10,.07),4)
            for j in range(34):
                i=min((.12+.88*j/34)*9.9,9.9); q=st[int(i)]; t=st[int(i)+1]-st[int(i)]; t/=np.linalg.norm(t); s2=1 if j%2 else -1; d=R([t[0]*.72-t[1]*s2*.6,t[1]*.72+t[0]*s2*.6,rs.normal(0,.4)]); x=curve(q,d,.14*(1-.5*j/34)+.03,5,-.15,.06,rs); cc=G(.040,.075,.030)*(1+rs.normal(0,.2)); b.tube(x,.0035,.0016,cc,4)
                for m in range(7): p=x[min(m*5//7,4)]; t2=x[-1]-x[0]; t2/=np.linalg.norm(t2); s3=1 if m%2 else -1; d2=R([t2[0]*.75-t2[1]*s3*.62,t2[1]*.75+t2[0]*s3*.62,rs.normal(0,.4)]); b.leaf(p,d2,R([0,0,1.]),.045*(1+rs.normal(0,.2)),.0058,'lin',np.clip(cc*(1+rs.normal(0,.12)),0,1),.0,.15,3)
    elif base=='cipm': # ciprés de Monterrey joven: dos plumas estrechas en espiga (una en cada mitad), ramillas en espina de pescado que se acortan hacia la punta
        for k in range(2):
            x0=-.25+.5*k; st=curve(R([x0,-.5,0]),R([rs.normal(0,.03),1,0]),.985,16,0,.022,rs); st[:,0]=x0+(st[:,0]-x0)*.5; b.tube(st,.0068,.0016,G(.12,.09,.06),4); nr=52
            for j in range(nr):
                u=(j+.5)/nr; i=min((.03+.955*u)*15.9,15.9); q=st[int(i)]+(st[min(int(i)+1,16)]-st[int(i)])*(i%1); t=st[min(int(i)+1,16)]-st[int(i)]; t/=np.linalg.norm(t); s2=1 if j%2 else -1; a=math.radians((40-8*u)*(1+rs.normal(0,.10)))*s2; c,s_=math.cos(a),math.sin(a); d=R([t[0]*c-t[1]*s_,t[0]*s_+t[1]*c,rs.normal(0,.42)]); L1=(.245*(1-u)**1.05*min(1,.62+u*2.6)+.016)*(1+rs.normal(0,.17)); sb=curve(q,d,L1,7,-.18,.045,rs); b.tube(sb,.0036,.0012,G(.085,.08,.045),4); m1=int(5+L1*64)
                for m in range(m1):
                    v=(m+.6)/m1; i2=min((.10+.89*v)*6.9,6.9); q2=sb[int(i2)]+(sb[min(int(i2)+1,7)]-sb[int(i2)])*(i2%1); t2=sb[min(int(i2)+1,7)]-sb[int(i2)]; t2/=np.linalg.norm(t2); s3=1 if m%2 else -1; a2=math.radians(36*(1+rs.normal(0,.2)))*s3; c2,s2_=math.cos(a2),math.sin(a2); d2=R([t2[0]*c2-t2[1]*s2_,t2[0]*s2_+t2[1]*c2,rs.normal(0,.5)]); L2=(.050*(1-.5*v)+.014)*(1-.45*u)*(1+rs.normal(0,.2)); x=curve(q2,d2,L2,3,-.10,.06,rs); g=.25+.75*v*(.45+.55*u); cc=(G(.052,.066,.026)*(1-g)+G(.112,.132,.046)*g)*(1+rs.normal(0,.13)); b.tube(x,.0033,.0013,cc,4)
                    for w in range(3): p=x[min(w,2)]; t3=x[-1]-x[0]; t3/=np.linalg.norm(t3); s4=1 if w%2 else -1; d3=R([t3[0]*.82-t3[1]*s4*.5,t3[1]*.82+t3[0]*s4*.5,rs.normal(0,.4)]); b.leaf(p,d3,R([0,0,1.]),.022*(1+rs.normal(0,.2)),.0042,'lin',np.clip(cc*(1+rs.normal(0,.10)),0,1),.0,.15,3)
    elif base=='pinc': # pino joven: velas erguidas forradas de acículas cortas (dos ramitas por celda)
        for k in range(2):
            x0=-.25+.5*k; st=curve(R([x0,-.5,0]),R([rs.normal(0,.05),1,0]),.93,12,0,.03,rs); st[:,0]=x0+(st[:,0]-x0)*.6; b.tube(st,.012,.004,G(.16,.105,.065)); velas=[(st,.16,1.)]
            for j in range(7):
                u=.10+.70*(j+.3*rs.random())/7; i=u*11.9; q=st[int(i)]+(st[int(i)+1]-st[int(i)])*(i%1); s2=1 if j%2 else -1; sb=curve(q,R([s2*(1.0-.25*u),.80,rs.normal(0,.6)]),(.30-.16*u)*(1+rs.normal(0,.12)),7,-.95,.05,rs); sb[:,0]=np.clip(sb[:,0],x0-.215,x0+.215); b.tube(sb,.0065,.0028,G(.17,.11,.07),4); velas.append((sb,.05,.92))
            for sv,u0,es in velas:
                m=len(sv); L=np.sum(np.linalg.norm(np.diff(sv,axis=0),axis=1))
                for j in range(int(120+L*560)):
                    u=u0+(1-u0)*rs.random()**.85; i=min(u*(m-1),m-1.001); q=sv[int(i)]+(sv[int(i)+1]-sv[int(i)])*(i%1); t=sv[int(i)+1]-sv[int(i)]; t/=np.linalg.norm(t); r=rs.normal(0,1,3); r-=t*(r@t); r/=np.linalg.norm(r); ab=.95-.55*u; d=t*(.62+.45*u)+r*ab; b.leaf(q,d,R([0,0,1.]),(.070-.016*u)*es*(1+rs.normal(0,.16)),.0030,'aguja',(G(.046,.066,.026)*(1-u)+G(.082,.106,.040)*u)*(1+rs.normal(0,.2)),.10,.0,3)
    elif base=='pinp': # pino de Monterrey: cuatro borlas de acículas largas al final de cada ramita (una por cuarto de celda)
        for k in range(4):
            x0=-.25+.5*(k%2); y0=-.5+.5*(k//2); st=curve(R([x0,y0,0]),R([rs.normal(0,.12),1,0]),.36,8,0,.05,rs); b.tube(st,.0085,.0040,G(.17,.11,.07)); m=9; pts=[(st,1.)]
            for j in range(2): q=st[3+j]; s2=1 if j%2 else -1; sb=curve(q,R([s2*.95,.7,rs.normal(0,.5)]),.17,6,-.7,.05,rs); b.tube(sb,.005,.003,G(.17,.11,.07),4); pts.append((sb,.72))
            for sv,es in pts:
                n1=len(sv)
                for j in range(int(330*es)):
                    u=.62+.38*rs.random()**.7; i=min(u*(n1-1),n1-1.001); q=sv[int(i)]+(sv[int(i)+1]-sv[int(i)])*(i%1); t=sv[int(i)+1]-sv[int(i)]; t/=np.linalg.norm(t); r=rs.normal(0,1,3); r-=t*(r@t); r/=np.linalg.norm(r); w=rs.random(); d=t*(1.0-1.15*w)+r*(.35+.75*w); L=.135*es**.5*(1+rs.normal(0,.13)); e=q+d/np.linalg.norm(d)*L; 
                    if abs(e[0]-x0)>.235 or not(y0+.01<e[1]<y0+.49): L*=.72
                    b.leaf(q,d,R([0,0,1.]),L,.0030,'aguja',(G(.040,.060,.024)+G(.040,.044,.018)*rs.random())*(1+rs.normal(0,.15)),.14,.0,4)
    elif base=='zarz': # zarza y ramaje muerto del soto: maraña parda oscura, tupida abajo
        for k in range(70):
            x0=rs.normal(0,.30); cc=(G(.070,.052,.040) if k%3 else G(.12,.095,.075))*(1+rs.normal(0,.2)); st=curve(R([np.clip(x0,-.5,.5),-.52,rs.normal(0,.15)]),R([rs.normal(0,.55),1,rs.normal(0,.3)]),(.50+.45*rs.random()),14,.45+.9*rs.random(),.10,rs); b.tube(st,.0042,.0014,cc,4)
            for j in range(12):
                i=1+j; q=st[min(i,13)]; t=st[min(i+1,14)]-st[min(i,13)]; t/=max(np.linalg.norm(t),1e-6); s2=1 if j%2 else -1; a=math.radians(50*(1+rs.normal(0,.3)))*s2; c,s_=math.cos(a),math.sin(a); d=R([t[0]*c-t[1]*s_,t[0]*s_+t[1]*c,rs.normal(0,.5)]); sb=curve(q,d,.13*(1+rs.normal(0,.3)),5,.3,.12,rs); b.tube(sb,.0022,.0009,cc*.9,3)
                if rs.random()<.75: b.leaf(sb[-1],R([rs.normal(0,.6),-.4,rs.normal(0,.5)]),R([rs.normal(0,.5),.3,1.]),.030*(1+rs.normal(0,.25)),.015,'ovada',(G(.058,.060,.026) if rs.random()<.55 else G(.12,.070,.036))*(1+rs.normal(0,.2)),.2,.3,4)
    elif base=='vara': # álamo de invierno, textura 3:1 a lo largo de x: varas finas, onduladas y casi paralelas que suben pegadas al eje
        asp=3
        def vara(q,d,L,r,lv):
            n1=max(6,int(L*24)); P=[np.array(q,float)]; a=math.atan2(d[1],1.0); z=d[2] if len(d)>2 else 0.; fa=rs.random()*6.28; lo=rs.uniform(.26,.48); am=(.10 if lv==0 else .24 if lv==1 else .30)*rs.uniform(.6,1.25); a2=a*rs.uniform(-.05,.18); rec=.30 if lv==1 else .16
            for i in range(n1):
                s_=(i+.5)/n1*L; g=a2+(a-a2)*math.exp(-s_/rec)+am*math.sin(fa+6.283*s_/lo)*min(1,s_/.12)+.45*am*math.sin(fa*2.3+6.283*s_/(lo*.43)); P.append(P[-1]+R([math.cos(g),math.sin(g),z*math.exp(-s_/rec)])*L/n1)
            P=np.array(P); P[:,1]=np.clip(P[:,1],-.485,.485); cc=(G(.36,.335,.295) if lv==0 else G(.31,.28,.24) if lv==1 else G(.25,.215,.18))*(1+rs.normal(0,.10)); b.tube(P,r,r*(.30 if lv==0 else .42),cc,5 if lv<2 else 3); return P
        eje=vara(R([-1.49,0,0]),R([1,rs.normal(0,.01),0]),2.90,.0095,0); hijos=[]
        for j in range(12 if n==0 else 8):
            u=.01+.70*(j+rs.random()*.7)/(12 if n==0 else 8); i=u*(len(eje)-1.1); q=eje[int(i)]+(eje[int(i)+1]-eje[int(i)])*(i%1); s2=1 if j%2 else -1; L=min((1.42-q[0])*(.50+.46*rs.random()),2.1); hijos.append(vara(q,R([1,s2*(.38+.22*rs.random()),rs.normal(0,.25)]),L,.0052*(1-.35*u),1))
        for h_ in [eje]+hijos:
            m=len(h_); 
            for j in range(5 if h_ is eje else 3):
                u=.20+.70*(j+rs.random()*.8)/7; i=min(u*(m-1),m-1.01); q=h_[int(i)]; L=min((1.47-q[0])*.8,.62*(1-.5*u))*(1+rs.normal(0,.2)); 
                if L>.06: vara(q,R([1,(1 if rs.random()<.5 else -1)*(.35+.3*rs.random()),rs.normal(0,.3)]),L,.0026,2)
    elif base=='shru': # arbusto fino
        cols=[G(.075,.12,.035),G(.10,.125,.05),G(.06,.10,.035)]
        for k in range(6): twig_generic(b,rs,R([.05*(k-2.5),-.5,-.04*k]),R([.33*(k-2.5)+rs.normal(0,.1),1,0]),.88,.0,8,.26,.038,.017,'ovada',cols[n%3],60,48,.004,G(.16,.11,.08),.0,.15,.2)
    elif base=='rama': # álamo sin hojas: varas blancas casi verticales con ramillas finas
        def sub(q,d,L,r,lv,dro):
            st=curve(q,d,L,9 if lv<2 else 6,dro,.05,rs); cc=(G(.50,.47,.41) if lv==0 else G(.42,.38,.32) if lv==1 else G(.27,.215,.17))*(1+rs.normal(0,.10)); b.tube(st,r,r*.42,cc,5 if lv<2 else 3)
            if lv>=3: return
            m=[11,8,6][lv]
            for j in range(m):
                u=.10+.86*(j+rs.random()*.6)/m; i=u*(len(st)-1.01); q2=st[int(i)]+(st[int(i)+1]-st[int(i)])*(i%1); t=st[int(i)+1]-st[int(i)]; t/=np.linalg.norm(t); s2=1 if (j+lv)%2 else -1; a=math.radians((30 if lv==0 else 38 if lv==1 else 45)*(1+rs.normal(0,.2)))*s2; c,s_=math.cos(a),math.sin(a); d2=R([t[0]*c-t[1]*s_,t[0]*s_+t[1]*c,rs.normal(0,.3)]); sub(q2,d2,L*(.46 if lv==0 else .42)*(1.1-.55*u),r*.36*(1.15-.5*u),lv+1,-.45)
        for k in range(3 if n==0 else 2): sub(R([.15*(k-1)+.05*n,-.5,-.04*k]),R([.20*(k-1)+rs.normal(0,.05),1,0]),.97*(1-.10*abs(k-1)),.0085,0,-.12)
    elif base=='quin': # quintral: bola densa y oscura, hoja pequeña verde rojiza
        for k in range(26):
            a=math.radians(-20+220*(k+.5)/26); twig_generic(b,rs,R([rs.normal(0,.03),-.03+rs.normal(0,.03),rs.normal(0,.05)]),R([math.cos(a),math.sin(a),rs.normal(0,.5)]),.40*(1+rs.normal(0,.12)),.0,6,.15,.034,.018,'ovada',G(.060,.062,.026) if k%3 else G(.115,.050,.026),70,50,.004,G(.11,.075,.055),.1,.2,.2)
    elif base=='mato': # matorral seco del soto: varillas pardas con pocas hojas
        for k in range(8): twig_generic(b,rs,R([.06*(k-3.5),-.5,-.04*k]),R([.30*(k-3.5)*.6+rs.normal(0,.12),1,0]),.93,-.05,8,.30,.036,.015,'lanc',G(.105,.095,.045) if k%2 else G(.15,.10,.055),26,45,.0045,G(.20,.155,.12),.1,.2,.2)
    elif base=='boug': # buganvilla
        for k in range(5): twig_generic(b,rs,R([.07*(k-2),-.5,-.04*k]),R([.4*(k-2)+rs.normal(0,.1),1,0]),.90,.4,8,.28,.045,.032,'ovada',G(.42,.03,.20) if k!=1 else G(.07,.12,.03),64,52,.004,G(.15,.10,.08),.1,.15,.25)
    elif base=='hier': # mata de hierba alta / pampas
        for k in range(150):
            x=rs.normal(0,.10); L=.75+.35*rs.random(); st=R([x,-.5,rs.normal(0,.08)]); d=R([x*4+rs.normal(0,.28),1,rs.normal(0,.2)]); cc=(G(.15,.17,.06) if rs.random()<.6 else G(.30,.25,.12))*(1+rs.normal(0,.18)); b.leaf(st,d,R([0,0,1.]),L,.0065,'lin',cc,.35*(1 if x>0 else 1)*rs.random(),.2,9)
        if n>=1:
            for k in range(6): st=curve(R([rs.normal(0,.06),-.5,0]),R([rs.normal(0,.25),1,0]),.98,8,.1,.02,rs); b.tube(st,.003,.002,G(.3,.26,.15),4); [b.leaf(st[-1]-(st[-1]-st[-3])*rs.random(),R([rs.normal(0,.4),.9,rs.normal(0,.3)]),R([0,0,1.]),.09,.004,'lin',G(.55,.48,.36)*(1+rs.normal(0,.1)),.3,.1,4) for _ in range(260)]
    elif base=='palm': # fronda de palmera canaria, textura 3:1, raquis a lo largo de x
        asp=3; L=2.94
        st=np.c_[np.linspace(-1.47,1.47,40),np.zeros(40),np.zeros(40)]; b.tube(st,.018,.003,G(.24,.24,.09),5)
        for j in range(330):
            u=(j+rs.random()*.7)/330; x=-1.47+L*(.10+.90*u); s2=1 if j%2 else -1; ll=.43*(np.sin(np.pi*np.clip(.10+.90*u,0,1)**.85)**.55*.98+.03)*(1+rs.normal(0,.08)); an=math.radians(56-32*u+rs.normal(0,7)); d=R([math.cos(an),s2*math.sin(an),rs.normal(0,.30)]); cc=(G(.074,.092,.026) if n==0 else G(.090,.100,.036))*(1+rs.normal(0,.20))
            if rs.random()<.05: cc=G(.26,.20,.09)
            b.leaf(R([x,0,rs.normal(0,.02)]),d,R([rs.normal(0,.35),0,1.]),ll,.0125*(1+rs.normal(0,.12)),'lin',cc,.10*rs.random(),.35,6)
    elif base=='seca': # hojas secas de palmera (falda)
        asp=3
        st=np.c_[np.linspace(-1.47,1.47,40),np.zeros(40),np.zeros(40)]; b.tube(st,.018,.004,G(.26,.18,.10),5)
        for j in range(170):
            u=(j+rs.random()*.5)/170; x=-1.47+2.9*(.1+.9*u); s2=1 if j%2 else -1; ll=.34*(np.sin(np.pi*np.clip(.1+.9*u,0,1)**.85)**.55)*(1+rs.normal(0,.12)); an=math.radians(40-20*u+rs.normal(0,9)); b.leaf(R([x,0,0]),R([math.cos(an),s2*math.sin(an),rs.normal(0,.3)]),R([rs.normal(0,.4),0,1.]),ll,.018,'lin',G(.30,.21,.115)*(1+rs.normal(0,.16)),.2,.5,5)
    return b,asp
def render(name,res=512):
    global kind_ao
    b,asp=cell(name); sc=bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    ob=b.mesh(); sc.collection.objects.link(ob); cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=asp*(1.0 if asp==3 else 1.14); co=bpy.data.objects.new('c',cam); co.location=(0,0,5); sc.collection.objects.link(co); sc.camera=co
    if not sc.world: sc.world=bpy.data.worlds.new('w')
    sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.render.film_transparent=True; sc.render.resolution_x=res*asp; sc.render.resolution_y=res; sc.render.resolution_percentage=100
    sc.view_settings.view_transform='Raw'; sc.display_settings.display_device='sRGB'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'; sc.render.filter_size=1.1; sc.render.threads_mode='FIXED'; sc.render.threads=1
    for k in ('alb','nor','ao'):
        ob.data.materials.clear(); ob.data.materials.append(mat_emit(k)); sc.render.filepath=OUT+f'{name}_{k}.png'; bpy.ops.render.render(write_still=True)
    print(name,'tri',len(b.f)*2,flush=True)
if __name__=='__main__':
    for nm in sys.argv[1:]: render(nm)
