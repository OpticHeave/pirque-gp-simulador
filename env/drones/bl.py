"""Escena del vídeo del Foxiño M: piezas reales (g25/g30/g35.json), motores con las cotas de su ficha, hélices, canopy FGCan y tornillería. mm = unidades; escala 1 u = 10 mm."""
import bpy, bmesh, json, math, os, numpy as np
from mathutils import Matrix, Vector, Euler
D=os.path.dirname(os.path.abspath(__file__)); S=.1
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def link(o,par=None,col=None):
    (col or bpy.context.scene.collection).objects.link(o)
    if par: o.parent=par
    return o
def empty(n,par=None): o=bpy.data.objects.new(n,None); return link(o,par)
def mesh_obj(n,V,F,mat=None,par=None,smooth=True,ang=35):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V],[],[tuple(f) for f in F]); me.update(); o=bpy.data.objects.new(n,me); link(o,par)
    if mat: me.materials.append(mat)
    if smooth: suaviza(o,ang)
    return o
def suaviza(o,ang=35):
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); a=math.radians(ang)
    for f in bm.faces: f.smooth=True
    for e in bm.edges: e.smooth=not(len(e.link_faces)==2 and e.calc_face_angle(0)>a)
    bm.to_mesh(me); bm.free()
# ---------------------------------------------------------------- materiales
def mat(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes.get('Principled BSDF')
    if b is None:
        nt.nodes.clear(); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0],o.inputs[0])
    return m,nt,b
def pbr(n,c,rough=.4,metal=0.,coat=0.,aniso=0.,spec=.5,emis=None,trans=0.,ior=1.45,sss=0.):
    m,nt,b=mat(n); i=b.inputs; i['Base Color'].default_value=(*c,1); i['Roughness'].default_value=rough; i['Metallic'].default_value=metal; i['Coat Weight'].default_value=coat; i['Coat Roughness'].default_value=.08
    i['Anisotropic'].default_value=aniso; i['Specular IOR Level'].default_value=spec; i['Transmission Weight'].default_value=trans; i['IOR'].default_value=ior; i['Subsurface Weight'].default_value=sss
    if emis: i['Emission Color'].default_value=(*emis[:3],1); i['Emission Strength'].default_value=emis[3]
    return m
def img(nt,f,uv,inter='Linear',data=True):
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.join(D,'tex',f),check_existing=True); t.interpolation=inter
    if data: t.image.colorspace_settings.name='Non-Color'
    nt.links.new(uv,t.inputs['Vector']); return t
def carbono(n='carbono'):
    m,nt,b=mat(n); L=nt.links.new; N=nt.nodes.new; uv=N('ShaderNodeUVMap'); uv.uv_map='UV'; i=b.inputs
    nm=img(nt,'n.png',uv.outputs[0]); r=img(nt,'r.png',uv.outputs[0],'Closest'); v=img(nt,'v.png',uv.outputs[0])
    nn=N('ShaderNodeNormalMap'); nn.uv_map='UV'; nn.inputs['Strength'].default_value=.8; L(nm.outputs[0],nn.inputs['Color'])
    tg=N('ShaderNodeTangent'); tg.direction_type='UV_MAP'; tg.uv_map='UV'
    cr=N('ShaderNodeMapRange'); cr.inputs['From Min'].default_value=.3; cr.inputs['From Max'].default_value=1; cr.inputs['To Min'].default_value=.007; cr.inputs['To Max'].default_value=.085; L(v.outputs[0],cr.inputs[0])
    # cara: tejido; canto: capas
    tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'],sx.inputs[0]); ab=N('ShaderNodeMath'); ab.operation='ABSOLUTE'; L(sx.outputs[2],ab.inputs[0]); ed=N('ShaderNodeMath'); ed.operation='LESS_THAN'; ed.inputs[1].default_value=.9; L(ab.outputs[0],ed.inputs[0])
    so=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],so.inputs[0]); w=N('ShaderNodeMath'); w.operation='MULTIPLY'; w.inputs[1].default_value=2*math.pi/(.21*S); L(so.outputs[2],w.inputs[0]); sn=N('ShaderNodeMath'); sn.operation='SINE'; L(w.outputs[0],sn.inputs[0])
    e2=N('ShaderNodeMapRange'); e2.inputs['From Min'].default_value=-1; e2.inputs['To Min'].default_value=.010; e2.inputs['To Max'].default_value=.034; L(sn.outputs[0],e2.inputs[0])
    mx=N('ShaderNodeMix'); mx.data_type='FLOAT'; L(ed.outputs[0],mx.inputs[0]); L(cr.outputs[0],mx.inputs[2]); L(e2.outputs[0],mx.inputs[3])
    cc=N('ShaderNodeCombineColor'); [L(mx.outputs[0],cc.inputs[k]) for k in range(3)]; L(cc.outputs[0],i['Base Color'])
    rr=N('ShaderNodeMix'); rr.data_type='FLOAT'; rr.inputs[2].default_value=.40; rr.inputs[3].default_value=.62; L(ed.outputs[0],rr.inputs[0]); L(rr.outputs[0],i['Roughness'])
    an=N('ShaderNodeMix'); an.data_type='FLOAT'; an.inputs[2].default_value=.82; an.inputs[3].default_value=0; L(ed.outputs[0],an.inputs[0]); L(an.outputs[0],i['Anisotropic'])
    L(r.outputs[0],i['Anisotropic Rotation']); L(tg.outputs[0],i['Tangent'])
    ge=N('ShaderNodeNewGeometry'); nv=N('ShaderNodeMix'); nv.data_type='VECTOR'; L(ed.outputs[0],nv.inputs[0]); L(nn.outputs[0],nv.inputs[4]); L(ge.outputs['Normal'],nv.inputs[5]); L(nv.outputs[1],i['Normal'])
    i['Specular IOR Level'].default_value=.85; i['Coat Weight'].default_value=.12; i['Coat Roughness'].default_value=.30
    return m
class Mats: pass
def materiales():
    M=Mats(); M.cf=carbono()
    M.tpu=pbr('tpu azul',(.010,.20,.62),.34,sss=.0,trans=.28,ior=1.42,coat=.15)
    M.rojo=pbr('anodizado rojo',(.42,.012,.016),.24,1.); M.negro=pbr('acero negro',(.018,.018,.02),.30,1.); M.sep=pbr('separador',(.03,.03,.033),.32,1.)
    M.acero=pbr('acero',(.62,.62,.64),.22,1.); M.cobre=pbr('cobre',(.62,.20,.07),.28,1.,coat=.5); M.lam=pbr('chapa estator',(.05,.05,.055),.45,1.); M.iman=pbr('iman',(.45,.45,.47),.25,1.)
    M.oro=pbr('campana oro',(.80,.43,.09),.23,1.,aniso=.5); M.nar=pbr('campana naranja',(.80,.16,.02),.24,1.,aniso=.5); M.teal=pbr('campana teal',(.012,.34,.38),.23,1.,aniso=.5)
    M.basen=pbr('base negra',(.02,.02,.022),.33,1.); M.cable=pbr('silicona',(.012,.012,.013),.42); M.goma=pbr('goma',(.02,.02,.02),.7); M.pcb=pbr('pcb',(.012,.013,.016),.38,coat=.4); M.chip=pbr('chip',(.025,.025,.028),.35); M.oroc=pbr('contacto',(.85,.56,.2),.25,1.)
    M.vid=pbr('vidrio',(.01,.012,.02),.02,0,coat=1.,spec=.9); M.pal=pbr('helice',(.055,.062,.070),.20,trans=.55,ior=1.45,coat=.3)
    return M
# ---------------------------------------------------------------- primitivas
def torno(n,perf,m,par=None,seg=96,ang=30):
    """revolución de [(r, z)] en mm"""
    P=np.array(perf,float)*S; V=[];F=[]; k=len(P)
    for s in range(seg):
        a=2*math.pi*s/seg; V+= [(r*math.cos(a),r*math.sin(a),z) for r,z in P]
    for s in range(seg):
        t=(s+1)%seg
        for q in range(k-1): F.append((s*k+q,t*k+q,t*k+q+1,s*k+q+1))
    return mesh_obj(n,V,F,m,par,ang=ang)
def curva(n,polys,h,m,par,bis=.10,res=1):
    """placa: contornos [{ext, ints}] en mm, espesor h centrado en z local, canto matado"""
    cu=bpy.data.curves.new(n,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    for p in polys:
        for r in [p['ext']]+p['ints']:
            s=cu.splines.new('POLY'); s.points.add(len(r)-1); s.use_cyclic_u=True; s.points.foreach_set('co',np.c_[np.array(r)*S,np.zeros(len(r)),np.ones(len(r))].ravel())
    cu.extrude=(h/2-bis)*S; cu.bevel_depth=bis*S; cu.offset=-bis*S; cu.bevel_resolution=res; t=bpy.data.objects.new(n,cu); link(t)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(t.evaluated_get(dg)); bpy.data.objects.remove(t); o=bpy.data.objects.new(n,me); link(o,par); me.materials.clear(); me.materials.append(m)
    suaviza(o,28); uv=me.uv_layers.new(name='UV'); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi)
    U=co[vi][:,:2]/(8*S); nr=np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector',nr); uv.data.foreach_set('uv',U.ravel()); return o
def caja(n,c,d,m,par,b=.15):
    x,y,z=[v*S/2 for v in d]; V=[(sx*x,sy*y,sz*z) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)]; F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; o=mesh_obj(n,V,F,m,par,smooth=False); o.location=[v*S for v in c]
    if b: q=o.modifiers.new('b','BEVEL'); q.width=b*S; q.segments=2; q.harden_normals=False
    return o
def tubo(n,pts,r,m,par):
    cu=bpy.data.curves.new(n,'CURVE'); cu.dimensions='3D'; s=cu.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for q,p in zip(s.bezier_points,pts): q.co=Vector(p)*S; q.handle_left_type=q.handle_right_type='AUTO'
    cu.bevel_depth=r*S; cu.bevel_resolution=4; cu.resolution_u=10; o=bpy.data.objects.new(n,cu); cu.materials.append(m); return link(o,par)
def tornillo(n,x,y,z,m,par,r=1.9,h=1.25,up=1):
    """cabeza de botón con hexágono"""
    P=[(.72,.35*h),(.75,h*.98)]+[(.75+(r-.75)*math.sin(a),h*.18+h*.8*math.cos(a)) for a in np.linspace(.05,math.pi/2,9)]+[(r,0),(0.01,0)]
    o=torno(n,P,m,par,48); hx=torno(n+'h',[(.02,.32*h),(.74,.35*h)],m,o,6); o.location=(x*S,y*S,z*S)
    if up<0: o.rotation_euler=(math.pi,0,0)
    return o
# ---------------------------------------------------------------- motor (cotas desde la cara de apoyo, mm)
MOTORES={'1303':dict(R=8.25,rb=6.7,hb=1.5,z0=1.9,z1=7.6,eje=9.3,bc=9.,est=3.2,nb=12),          # [F] Ø16,5 x 10,1 (9,3 sobre la cara + 0,8 del clip): las cotas de los renders del 08-10
         '1404':dict(R=9.6,rb=7.4,hb=1.9,z0=2.4,z1=9.6,eje=12.3,bc=9.,est=4.,nb=9),            # [F] SmooX 1404 Plus, Ø19,2 x 13,1
         '1804':dict(R=11.37,rb=9.0,hb=1.9,z0=2.4,z1=9.7,eje=12.4,bc=12.,est=4.,nb=12)}          # [F] GTS V3 1804, Ø22,74 x 13,2
def motor(k,M,campana,par,nom):
    q=MOTORES[k]; R=q['R']; e=empty(nom,par); fijo=empty(nom+'_f',e); rot=empty(nom+'_r',e); z0,z1,rb,hb=q['z0'],q['z1'],q['rb'],q['hb']
    # base con brazos: disco con ventanas
    torno(nom+'base',[(.95,0),(rb-.2,0),(rb,.2),(rb,hb-.25),(rb-.25,hb),(3.2,hb),(2.9,hb+.3),(2.9,z1-2.2),(.95,z1-2.2),(.95,0)],M.basen,fijo)
    rs=q['R']-1.95; zs=z0+.55; hs=q['est']
    torno(nom+'nuc',[(2.95,zs),(rs*.62,zs),(rs*.62,zs+hs),(2.95,zs+hs),(2.95,zs)],M.lam,fijo,48)
    nb=q['nb']
    for a in range(nb):
        t=2*math.pi*a/nb; g=empty(f'{nom}d{a}',fijo); g.rotation_euler=(0,0,t); w=2*math.pi*rs/nb
        caja('z',(rs-.30,0,zs+hs/2),(.6,w*.80,hs),M.lam,g,.12)
        L=rs-.6-rs*.52; c=caja('c',(rs*.52+L/2,0,zs+hs/2),(L,w*.60,hs+1.1),M.cobre,g,.45)
    # campana
    zt=z1-1.15; torno(nom+'aro',[(R-1.55,z0+.15),(R-.35,z0),(R,z0+.3),(R,zt-.05),(R-.10,zt+.10),(R-.10,zt+.35),(R-.35,zt+.62),(R-1.6,zt+.62),(R-1.6,z0+.15)],campana,rot,128)
    torno(nom+'ranura',[(R+.004,z0+1.35),(R+.02,z0+1.42),(R+.02,z0+1.62),(R+.004,z0+1.70)],M.basen,rot,128)
    for a in range(14):
        g=empty('im',rot); g.rotation_euler=(0,0,2*math.pi*(a+.5)/14); caja('iman',(R-1.72,0,zs+hs/2),(.5,2*math.pi*(R-1.8)/14*.86,hs+.6),M.iman,g,.08)
    # techo con radios
    nr=7 if k!='1404' else 6; rh=3.55; Pn=[]
    def arco(r,a,b,n): return [(r*math.cos(t),r*math.sin(t)) for t in np.linspace(a,b,n)]
    ints=[]
    for a in range(nr):
        c=2*math.pi*a/nr; w=2*math.pi/nr; go=.20; gi=.20
        ro,ri=R-1.75,rh+.35; ao=w/2-.62/ro; ai=w/2-.55/ri; tw=.32
        ints.append(arco(ro,c-ao+tw,c+ao+tw,18)+arco(ri,c+ai,c-ai,10))
    ext=arco(R-.75,0,2*math.pi*(1-1/160),160); top=curva(nom+'techo',[dict(ext=ext,ints=ints)],1.15,campana,rot,.14); top.location=(0,0,(z1-.62)*S)
    torno(nom+'cubo',[(.8,z1-1.6),(rh,z1-1.6),(rh+.25,z1-.35),(rh+.05,z1),(rh-.3,z1+.12),(.8,z1+.12)],campana,rot)
    for sx in(-1,1): t=torno('t',[(.01,z1+.125),(1.0,z1+.125)],M.basen,rot,24); t.location=(sx*2.5*S,0,0)
    torno(nom+'eje',[(.01,q['eje']),(.62,q['eje']),(.75,q['eje']-.15),(.75,-.8),(.01,-.8)],M.acero,rot,32); torno(nom+'clip',[(.75,-.15),(1.7,-.15),(1.7,-.65),(.75,-.65)],M.negro,rot,32)
    return e,rot,q
# ---------------------------------------------------------------- hélice tripala T-mount
def helice(pulg,z,M,par,nom,cw=1,paso=None,hub=4.6):
    """superficie de pala con perfil, torsión por el paso y barrido; z = cara de abajo del buje"""
    R=pulg*25.4/2; P=(paso or pulg)*25.4; e=empty(nom,par); e.location=(0,0,z*S); rh=hub
    torno(nom+'b',[(.8,0),(rh-.3,0),(rh,.3),(rh,3.4),(rh-.5,4.0),(2.2,4.2),(.8,4.2)],M.pal,e,64)
    for sx in(-1,1): t=tornillo(nom+'t',sx*2.5,0,4.2,M.negro,e,1.55,.9)
    ns,nc=60,24; r=np.linspace(rh-.5,R,ns); u=(r-r[0])/(R-r[0]); cmax=.155*R*2*.88
    ch=cmax*np.interp(u,[0,.12,.35,.6,.8,.92,.98,1],[.42,.62,.93,1,.90,.70,.45,.12]); be=np.arctan(P/(2*np.pi*np.maximum(r,4)))*.92; th=np.interp(u,[0,.15,.5,1],[1.5,1.15,.8,.42]); sw=np.interp(u,[0,.3,.6,.85,1],[0,-.03,-.01,.06,.16])*R*.55
    x=(1-np.cos(np.linspace(0,np.pi,nc)))/2; yt=2.6*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4)*2; cam=4*.06*x*(1-x)
    sec=np.r_[np.c_[x,cam*0+yt/2],np.c_[x[::-1],-yt[::-1]/2]]
    for b in range(3):
        V=[]
        for k in range(ns):
            X=(sec[:,0]-.42)*ch[k]; Z=sec[:,1]*th[k]+np.r_[cam,cam[::-1]]*ch[k]; c,s=math.cos(be[k]),math.sin(be[k])
            px=X*c+Z*s; pz=-X*s+Z*c; a=(px*1.0-sw[k])/r[k]
            for q in range(len(sec)): V.append((r[k]*math.cos(a[q]*-cw)*S,r[k]*math.sin(a[q]*-cw)*S,(pz[q]*1.0+2.0)*S))
        n=len(sec); F=[(k*n+q,k*n+(q+1)%n,(k+1)*n+(q+1)%n,(k+1)*n+q) for k in range(ns-1) for q in range(n)]+[tuple(range((ns-1)*n,ns*n))]
        o=mesh_obj(f'{nom}p{b}',V,F,M.pal,e,ang=60); o.rotation_euler=(0,0,2*math.pi*b/3)
    return e
# ---------------------------------------------------------------- frame
_can=None
def frame(k,M,mot=True,prop=True,canopy=True,campana=None,stack=True,cable=True,nom=None,torn=True):
    global _can
    G=json.load(open(f'{D}/g{k}.json')); nom=nom or 'F'+k; root=empty(nom); out=dict(root=root,G=G,P={},mot=[],prop=[],hw=[],tq=[]); HC,TP=G['HC'],G['TP']
    for p in G['parts']:
        if p['kind']=='cyl': continue
        e=empty(nom+p['name'],root)
        if p['kind']=='plate':
            o=curva(nom+p['name']+'_m',p['poly'],p['h'],M.cf,e); o.location=(0,0,(p['z0']+p['h']/2)*S)
        else:
            o=curva(nom+p['name']+'_m',p['poly'],p['h'],M.cf,e); a=math.radians(p['ang']); ca,sa=math.cos(a),math.sin(a); ox,oy=p['org']
            o.matrix_local=Matrix(((ca,0,sa,ox*S),(sa,0,-ca,oy*S),(0,1,0,0),(0,0,0,1)))
        out['P'][p['name']]=e
    for i,(x,y,r) in enumerate(G['so']):
        e=empty(f'{nom}so{i}',root); torno('sep',[(1.1,0),(1.85,0),(2,.15),(2,HC-.15),(1.85,HC),(1.1,HC)],M.sep,e,48).location=(x*S,y*S,0); out['hw'].append(('sep',e))
        e=empty(f'{nom}tb{i}',root); tornillo('tb',x,y,-TP,M.negro,e,up=-1); out['hw'].append(('abajo',e))
        e=empty(f'{nom}ta{i}',root); z=HC+TP
        if canopy:
            torno('lim',[(1.2,0),(2.4,0),(2.5,.1),(2.5,2.0),(1.2,2.0)],M.rojo,e,48).location=(x*S,y*S,z*S); torno('ara',[(1.2,2.0),(4.2,2.0),(4.5,2.25),(4.5,2.55),(4.2,2.8),(2.3,2.8),(2.1,2.6),(1.2,2.6)],M.rojo,e,64).location=(x*S,y*S,z*S); tornillo('ta',x,y,z+2.6,M.negro,e)
        else: tornillo('ta',x,y,z,M.negro,e)
        out['hw'].append(('arriba',e))
    if canopy:
        import struct
        V,F=stl(f'{D}/stl/canopy.stl'); e=empty(nom+'can',root); o=mesh_obj('canopy',V*S,F,M.tpu,e,ang=32); o.location=(0,0,(HC+TP)*S); out['can']=e; camara(M,e,HC+TP)
    if stack: out['stack']=pila(M,root,nom)
    q=MOTORES[G['mot']['nombre'].split('1')[1].join(['1','']) [:4]] if False else None
    key={'25':'1303','30':'1404','35':'1804'}[k]; campana=campana or {'25':M.oro,'30':M.nar,'35':M.teal}[k]; zt=G['Z_PT']+G['TPAD']; Mx=G['M']
    if mot:
        for n,(sx,sy,cw) in dict(DI=(1,1,-1),DD=(1,-1,1),TI=(-1,1,1),TD=(-1,-1,-1)).items():
            h=empty(f'{nom}m{n}',root); h.location=(sx*Mx*S,sy*Mx*S,zt*S); e,rot,q=motor(key,M,campana,h,f'{nom}mot{n}'); e.rotation_euler=(0,0,math.atan2(sy,sx)); out['mot'].append((h,rot,cw))
            if prop: hp=helice({'25':2.5,'30':3.,'35':3.5}[k],q['z1']+.15,M,rot,f'{nom}h{n}',cw); hp.rotation_euler=(0,0,{'DI':.4,'DD':1.1,'TI':.9,'TD':.2}[n]); out['prop'].append(hp)
            if torn:                                                                        # los cuatro M2 del motor: cabeza bajo la base de abajo y caña hasta el motor
                zi=min(p['z0'] for p in G['parts'] if p['name'].startswith('pad_inf')); rc=q['bc']/2
                tq=empty(f'{nom}tq{n}',h); out['tq'].append(tq)
                for x,y in((rc,0),(-rc,0),(0,rc),(0,-rc)): tornillo('m2',x,y,zi-zt,M.negro,tq,up=-1); torno('cana',[(.01,zi-zt),(.98,zi-zt),(.98,1.2),(.01,1.2)],M.negro,tq,24).location=(x*S,y*S,0)
            if cable:
                u=np.array([-sx,-sy])/2**.5; t=np.array([-u[1],u[0]]); d=G['TA']/2+.55
                for j in range(3):
                    s=q['rb']; L=Mx*2**.5; f=lambda r,o,z:(u[0]*r+t[0]*o,u[1]*r+t[1]*o,z-zt)
                    zz=[zt+1.0,zt+.3,G['Z_PT']+.2,8.6-1.05*j,7.6-1.05*j,7.0-.9*j]; rr=[s-.4,s+2.2,s+4.2,s+8.,L*.52,L-19.]
                    tubo('cab',[f(rr[0],(j-1)*1.0,zz[0]),f(rr[1],(j-1)*1.0+.2,zz[1]),f(rr[2],d+.35+.12*j,zz[2]),f(rr[3],d,zz[3]),f(rr[4],d,zz[4]),f(rr[5],d+.6,zz[5])],.47,M.cable,h)
    return out
def stl(f):
    b=open(f,'rb').read(); n=int.from_bytes(b[80:84],'little'); a=np.frombuffer(b[84:],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),count=n); v=a['v'].reshape(-1,3); u,i=np.unique(np.round(v,4),axis=0,return_inverse=True); f=i.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; return u,f
CAM=dict(c=(9.2,0,17.5),t=52.5)
def camara(M,par,z):
    e=empty('camfpv',par); e.location=(CAM['c'][0]*S,0,(z+CAM['c'][2])*S); e.rotation_euler=(0,math.radians(90-CAM['t']),0)
    caja('cuerpo',(0,0,-6.5),(13.4,13.4,9),M.chip,e,.5); torno('lente',[(4.9,-3),(5.6,-2.4),(5.6,3.2),(5.3,3.6),(4.7,3.6),(4.5,2.9)],M.chip,e,64); torno('vid',[(.01,3.6)]+[(4.55*math.sin(a),3.6-1.6*(1-math.cos(a))) for a in np.linspace(.1,1.35,14)],M.vid,e,64); return e
def pila(M,par,nom):
    e=empty(nom+'stack',par)
    for z,c in((1.6,M.pcb),(7.6,M.pcb)):
        caja('pcb',(0,0,z+.6),(30.5,30.5,1.2),c,e,.2)
        for x in(-1,1):
            for y in(-1,1): torno('g',[(1.1,0),(2.3,.2),(2.3,1.4),(1.1,1.6)],M.goma,e,24).location=(x*12.75*S,y*12.75*S,(z-1.6)*S); torno('p',[(.01,2.2),(1.2,2.2),(1.2,0)],M.negro,e,24).location=(x*12.75*S,y*12.75*S,(z+1.2)*S)
        rg=np.random.default_rng(int(z*10))
        for x,y,a,b,h in [(0,0,7,7,.9),(-8,5,4,4,.8),(8,5,4,4,.8),(-8,-6,4,4,.8),(8,-6,4,4,.8),(0,9.5,3,2,1.2),(3.8,9.6,2,1.2,.8),(-4,-9.6,5,2.2,1.6)]: caja('c',(x,y,z+1.2+h/2),(a,b,h),M.chip,e,.1)
        for q in range(26): x,y=rg.uniform(-13,13,2); caja('r',(x,y,z+1.45),(1.0,.55,.45),M.oroc if q%3 else M.acero,e,0)
        for q in range(8): caja('pad',(-15.0,-9+q*2.4,z+1.22),(1.3,1.5,.12),M.oroc,e,0)
    return e
# ---------------------------------------------------------------- cámara, luces y render
def cam(loc,tgt,lente=85,fs=None,foco=None,shift=(0,0),up=None):
    c=bpy.data.objects.get('Cam')
    if c is None: c=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); link(c); bpy.context.scene.camera=c; c.data.clip_start=.05; c.data.clip_end=500; c.data.sensor_fit='VERTICAL'; c.data.sensor_height=36
    c.location=Vector(loc)*S; d=(Vector(tgt)-Vector(loc)); c.rotation_euler=(d.to_track_quat('-Z','Y').to_euler() if up is None else mira(d,up)); c.data.lens=lente; c.data.shift_x,c.data.shift_y=shift
    c.data.dof.use_dof=fs is not None
    if fs: c.data.dof.aperture_fstop=fs; c.data.dof.focus_distance=(Vector(foco if foco is not None else tgt)-Vector(loc)).length*S
    return c
def mira(d,up):
    f=d.normalized(); r=f.cross(Vector(up)).normalized(); u=r.cross(f); return Matrix((r,u,-f)).transposed().to_euler()
def area(n,loc,tgt,sz,w,c=(1,1,1),spread=180):
    o=bpy.data.objects.get(n)
    if o is None: l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; o=bpy.data.objects.new(n,l); link(o); o.visible_camera=False
    l=o.data; l.size,l.size_y=sz[0]*S,sz[1]*S; l.energy=w; l.color=c; l.spread=math.radians(spread); o.location=Vector(loc)*S; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def mundo(c=(0,0,0),f=1.):
    w=bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True; b=[n for n in w.node_tree.nodes if n.type=='BACKGROUND'][0]; b.inputs[0].default_value=(*c,1); b.inputs[1].default_value=f; return b
def mundo_claro(luz=(.93,.96,1),f=.5,alto=(.94,.92,.885),bajo=(.70,.675,.64),k=1.):
    '''luz ambiente aparte del fondo que ve la cámara (degradado de papel, sin horizonte)'''
    w=bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    a=N('ShaderNodeBackground'); a.inputs[0].default_value=(*luz,1); a.inputs[1].default_value=f; b=N('ShaderNodeBackground'); b.inputs[1].default_value=k
    tc=N('ShaderNodeTexCoord'); se=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Window'],se.inputs[0]); r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(*bajo,1); r.color_ramp.elements[1].color=(*alto,1); r.color_ramp.elements[1].position=.75; r.color_ramp.interpolation='EASE'; L(se.outputs[1],r.inputs[0]); L(r.outputs[0],b.inputs[0])
    lp=N('ShaderNodeLightPath'); m=N('ShaderNodeMixShader'); o=N('ShaderNodeOutputWorld'); L(lp.outputs['Is Camera Ray'],m.inputs[0]); L(a.outputs[0],m.inputs[1]); L(b.outputs[0],m.inputs[2]); L(m.outputs[0],o.inputs[0])
def suelo(z,c=(.012,.012,.013),r=.32,tam=4000):
    m=pbr('suelo',c,r,0.,spec=.5); s=tam*S/2; o=mesh_obj('suelo',[(-s,-s,z*S),(s,-s,z*S),(s,s,z*S),(-s,s,z*S)],[(0,1,2,3)],m,smooth=False); return o
def ajustes(sc,w=1080,h=1920,spp=16,mb=False,noise=.03,trans=False,bounces=5):
    r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=w,h; r.resolution_percentage=100; r.use_persistent_data=True; r.film_transparent=trans; r.threads_mode='AUTO'; r.use_motion_blur=mb
    c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=noise; c.adaptive_min_samples=4; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.max_bounces=bounces; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=5; c.transparent_max_bounces=6; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4; c.sample_clamp_direct=0; c.blur_glossy=.5; c.use_light_tree=True
    try: c.denoising_prefilter='FAST'; c.denoising_quality='BALANCED'
    except Exception as e: print(e)
    v=sc.view_settings; v.view_transform='AgX'; v.look='AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [x.identifier for x in v.bl_rna.properties['look'].enum_items] or True else v.look
    im=r.image_settings; im.file_format='JPEG'; im.quality=95; im.color_mode='RGB'
