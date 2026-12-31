// Sombreadores. Todo se proyecta en el vértice con la lente de la Nano 90 V2 (sin reproyección) y con obturación rodante por fila.
// Ley de la lente: r = tan(LK·θ), la única curva sencilla que da a la vez los 162° en diagonal, 132° en horizontal y 101° en vertical de la ficha con píxel cuadrado.
'use strict';
var WG_COMUN=/*wgsl*/`
const LK=.297;
struct Pose{p:vec4f,q:vec4f};
struct Gl{ poses:array<Pose,17>, lens:vec4f, res:vec4f, sun:vec4f, sunc:vec4f, aR:vec4f, aG:vec4f, aB:vec4f, wind:vec4f, misc:vec4f, shN:mat4x4f, shF:mat4x4f, shp:vec4f, vol0:vec4f, vol1:vec4f, dron:vec4f, dronq:vec4f, dron2:vec4f, fog:vec4f, cam:vec4f, fwd:vec4f, gnd:vec4f, shD:mat4x4f, dron3:vec4f, gol0:vec4f, gol1:vec4f, tel0:vec4f, tel1:vec4f, tel2:vec4f, bol0:vec4f, bol1:vec4f, bol2:vec4f, esp:vec4f };
@group(0) @binding(0) var<uniform> U:Gl;
@group(0) @binding(1) var sR:sampler;
@group(0) @binding(2) var sC:sampler;
@group(0) @binding(3) var sS:sampler_comparison;
@group(0) @binding(4) var tSN:texture_depth_2d;
@group(0) @binding(5) var tSF:texture_depth_2d;
@group(0) @binding(6) var tMA:texture_2d_array<f32>;
@group(0) @binding(7) var tMN:texture_2d_array<f32>;
@group(0) @binding(8) var tPr:texture_2d_array<f32>;
@group(0) @binding(9) var tHA:texture_2d_array<f32>;
@group(0) @binding(10) var tHN:texture_2d_array<f32>;
@group(0) @binding(11) var tPA:texture_2d_array<f32>;
@group(0) @binding(12) var tPN:texture_2d_array<f32>;
@group(0) @binding(13) var tSky:texture_2d<f32>;
@group(0) @binding(14) var tGr:texture_2d<f32>;
@group(0) @binding(15) var tVR:texture_3d<f32>;
@group(0) @binding(16) var tVG:texture_3d<f32>;
@group(0) @binding(17) var tVB:texture_3d<f32>;
@group(0) @binding(18) var<storage,read> EX:array<f32,8>;
@group(0) @binding(19) var tSD:texture_depth_2d;
const PI=3.14159265;
fn rot(q:vec4f,v:vec3f)->vec3f{ let t=2.*cross(q.xyz,v); return v+q.w*t+cross(q.xyz,t); }
fn irot(q:vec4f,v:vec3f)->vec3f{ return rot(vec4f(-q.xyz,q.w),v); }
fn pose(r:f32)->Pose{ let x=clamp(r,0.,1.)*16.; let i=u32(min(x,15.)); let f=x-f32(i); let a=U.poses[i]; let b=U.poses[i+1u]; return Pose(mix(a.p,b.p,f),normalize(mix(a.q,b.q,f))); }
fn lente(v:vec3f)->vec4f{ let rho=length(v.xy); let r=length(v); let th=atan2(rho,v.z); let k=tan(LK*th)/max(rho,1e-7); return vec4f(v.xy*vec2f(k,-k)/U.lens.xy*r,select(U.lens.z,-r,th>U.lens.w),r); }
fn proj(w:vec3f)->vec4f{ let A=pose(.5); var c=lente(irot(A.q,w-A.p.xyz)); let B=pose(.5-.5*c.y/c.w); c=lente(irot(B.q,w-B.p.xyz)); return c; }
struct Ray{o:vec3f,d:vec3f};
fn rayo(px:vec2f)->Ray{ let uv=px*U.res.zw; let a=(uv*2.-1.)*U.lens.xy; let t=length(a); let th=atan(t)/LK; let s=select(1./LK,sin(th)/t,t>1e-5); let P=pose(uv.y); return Ray(P.p.xyz,rot(P.q,vec3f(a*s,cos(th)))); }
fn pcg(v:vec2u)->vec2u{ var x=v*1664525u+1013904223u; x.x+=x.y*1664525u; x.y+=x.x*1664525u; x=x^(x>>vec2u(16u)); x.x+=x.y*1664525u; x.y+=x.x*1664525u; x=x^(x>>vec2u(16u)); return x; }
fn h2(c:vec2i)->vec2f{ return vec2f(pcg(vec2u(c+vec2i(40000)))&vec2u(0xffffffu))/16777216.; }
fn vn(p:vec2f)->f32{ let i=floor(p);let f=p-i;let u=f*f*(3.-2.*f); let c=vec2i(i); return mix(mix(h2(c).x,h2(c+vec2i(1,0)).x,u.x),mix(h2(c+vec2i(0,1)).x,h2(c+vec2i(1,1)).x,u.x),u.y); }
fn dentro(ao:f32)->vec3f{ return mix(vec3f(1.20,1.05,.76),vec3f(1.03,1.,.92),smoothstep(.10,.95,ao)); }
fn ign(p:vec2f)->f32{ return fract(52.9829189*fract(.06711056*floor(p.x)+.00583715*floor(p.y))); }
fn ignt(p:vec2f)->f32{ return ign(p+5.588238*f32(u32(U.misc.y)%64u)); }
fn skyuv(d:vec3f)->vec2f{ let e=asin(clamp(d.z,-1.,1.))*57.29578; return vec2f(fract(atan2(d.x,d.y)/(2.*PI)+1.),1.-pow(clamp((e+4.)/94.,0.,1.),1./1.4)); }
// ---- luz ambiente: radiancia media (R0) y vector (R1) por canal, horneados en una rejilla
fn geo(c:vec4f,n:vec3f)->f32{ let r0=max(c.x,1e-6); let l=length(c.yzw); if(l<1e-6){return r0;} let q=.5+.5*dot(n,c.yzw)/l; let k=min(l/r0,.99); let p=1.+2.*k; let a=(1.-k)/(1.+k); return r0*(a+(1.-a)*(p+1.)*pow(max(q,0.),p)); }
fn ambiente0(w:vec3f,n:vec3f)->vec3f{ let u=(w-U.vol0.xyz)*U.vol1.xyz; let e=vec3f(geo(U.aR,n),geo(U.aG,n),geo(U.aB,n)); let m=min(min(u.x,u.y),min(1.-u.x,1.-u.y)); if(m<=0.||u.z>1.){ return e*.55; } let a=textureSampleLevel(tVR,sC,u,0.); let b=textureSampleLevel(tVG,sC,u,0.); let c=textureSampleLevel(tVB,sC,u,0.); return mix(e*.55,vec3f(geo(a,n),geo(b,n),geo(c,n)),clamp(m*24.,0.,1.)); }
fn ambiente(w:vec3f,n:vec3f)->vec3f{ return ambiente0(w,n)*vec3f(1.03,1.,.84); }   // la sombra real tira menos a azul que la del cielo calculado
// ---- sombra del sol con penumbra según la distancia al objeto que tapa; shp = (texeles, 1/ancho, 1/alto, fondo) en metros
fn sombra(w:vec3f,n:vec3f,px:vec2f,sg:f32)->f32{
  if(U.sunc.w<.5){ return 0.; }
  let q=w+n*sg+U.sun.xyz*sg; let c=(U.shN*vec4f(q,1.)).xyz; 
  if(all(c.xy>vec2f(.004))&&all(c.xy<vec2f(.996))){
    let N=U.shp.x; let es=U.shp.yz; let a0=ign(px)*6.2832; var bs=0.; var bn=0.; let bz=.012/U.shp.w;
    for(var i=0;i<6;i++){ let a=a0+f32(i)*2.39996; let r=sqrt((f32(i)+.5)/6.)*.075; let z=textureLoad(tSN,vec2i((c.xy+vec2f(cos(a),sin(a))*r*es)*N),0); if(z<c.z-bz){ bs+=c.z-z; bn+=1.; } }
    if(bn<.5){ return 1.; }
    let d=bs/bn*U.shp.w; let rad=max(d*.0052,1.15/(N*max(es.x,.0001))); var s=0.;
    for(var i=0;i<10;i++){ let a=a0+f32(i)*2.39996+1.; let r=sqrt((f32(i)+.5)/10.)*rad; s+=textureSampleCompareLevel(tSN,sS,c.xy+vec2f(cos(a),sin(a))*r*es,c.z-bz*.5); }
    return s*.1;
  }
  let f=(U.shF*vec4f(q+U.sun.xyz*.25,1.)).xyz; if(any(f.xy<vec2f(.004))||any(f.xy>vec2f(.996))){ return 1.; }
  let e=.7/4096.; return .25*(textureSampleCompareLevel(tSF,sS,f.xy+vec2f(e,e),f.z)+textureSampleCompareLevel(tSF,sS,f.xy+vec2f(-e,e),f.z)+textureSampleCompareLevel(tSF,sS,f.xy+vec2f(e,-e),f.z)+textureSampleCompareLevel(tSF,sS,f.xy-vec2f(e,e),f.z));
}
// sombra del dron: en vuelo, cuatro discos de hélice casi transparentes, los brazos y el cuerpo; en el taller, un mapa de sombras del modelo entero
fn sombraDron(w:vec3f)->f32{ if(U.sunc.w<.5){ return 1.; }
  if(U.dron3.w>0.){ let c=(U.shD*vec4f(w+U.sun.xyz*.0007,1.)).xyz; if(any(c<vec3f(.003))||any(c>vec3f(.997))){ return 1.; } var s=0.; for(var i=0;i<9;i++){ s+=textureSampleCompareLevel(tSD,sS,c.xy+vec2f(f32(i%3)-1.,f32(i/3)-1.)*.00055,c.z); } return s/9.; }
  let r=w-U.dron.xyz; let z=rot(U.dronq,vec3f(0.,0.,1.)); let d=dot(U.sun.xyz,z); let t=-dot(r,z)/(select(-1.,1.,d>0.)*max(abs(d),.15)); if(t<0.||t>30.){ return 1.; } let q=irot(U.dronq,r+U.sun.xyz*t); let pen=.0047*t+.004; let b=vec2f(U.dron.w,U.dron2.w); let l=abs(q.xy); let L=max(length(b),.0001);
  let body=(1.-smoothstep(-pen,pen,max(l.x-L*.52,l.y-L*.22)))*step(.001,b.x); let arm=1.-smoothstep(-pen,pen,abs(l.x*b.y-l.y*b.x)/L-L*.065); let ins=1.-smoothstep(-pen,pen,length(q.xy)-L*1.04); let rp=distance(l,b); let pr=(1.-smoothstep(-pen,pen,rp-U.dron2.x))*.30; return 1.-clamp(max(body,max(arm*ins,pr)),0.,1.)*U.dron2.y; }
// hueco entre el dron posado y la moqueta: tapa parte de la luz del cielo
fn apoyo(w:vec3f)->f32{ if(U.dron3.w<=0.){ return 1.; } let q=irot(U.dronq,w-U.dron.xyz); let d=length(max(abs(q.xy-vec2f(U.dron3.z,0.))-U.dron3.xy,vec2f(0.))); let L=length(vec2f(U.dron.w,U.dron2.w)); return (1.-.80*exp(-d/.016))*(1.-.22*(1.-smoothstep(.3*L,1.5*L,length(q.xy)))); }
fn ggx(n:vec3f,v:vec3f,l:vec3f,r:f32,f0:f32)->f32{ let h=normalize(v+l); let nh=max(dot(n,h),0.); let nv=max(dot(n,v),.02); let nl=max(dot(n,l),0.); let a=r*r; let d=nh*nh*(a*a-1.)+1.; let k=(r+1.)*(r+1.)/8.; let g=1./((nv*(1.-k)+k)*(nl*(1.-k)+k)*4.); return a*a/(PI*d*d)*g*(f0+(1.-f0)*pow(1.-max(dot(v,h),0.),5.))*nl; }
// moqueta de la salida: inclinación del pelo (xyz) y variación de color (w); g = tamaño del píxel sobre el suelo
fn pelo(q:vec2f,g:f32)->vec4f{ let e=vec3f(1.)-smoothstep(vec3f(.35),vec3f(1.3),g*vec3f(90.,420.,1300.)); let r=vn(q*90.)-.5; let h=vn(q*vec2f(420.,300.)+r*3.)-.5; let k=vn(q*1300.)-.5; return vec4f(vec3f(h,vn(q.yx*380.)-.5,0.)*.55*e.y+vec3f(k,vn(q.yx*1250.)-.5,0.)*.6*e.z,(1.+(r*.45*e.x+h*1.0*e.y+k*1.1*e.z))*(.85+.3*vn(q*3.))); }
// luz directa que devuelve un cilindro fino visto desde v (ramas): de frente al sol brilla, a contraluz queda oscuro
fn cilindro(v:vec3f,l:vec3f)->f32{ let c=clamp(dot(v,l),-1.,1.); return .22*((PI-acos(c))*c+sqrt(max(1.-c*c,0.))); }
fn cort(k:u32)->f32{ return select(1.,.58,k==5u); }   // la corteza clara de la textura es de abedul; la de los álamos y eucaliptos, más apagada
// cobertura parcial de una hoja en las 4 muestras del píxel: ruido propio de cada capa y fotograma, para que no se vea la trama fija de la gráfica
struct SM{@location(0) c:vec4f,@builtin(sample_mask) m:u32};
fn muestras(a:f32,px:vec2f,h:f32)->u32{ let r=ignt(px+vec2f(h*37.7,h*91.3)); let n=u32(clamp(a*4.+r,0.,4.)); let g=u32(fract(r*7.31+h*13.7)*4.); let o=array<u32,4>(0u,3u,1u,2u); var m=0u; for(var i=0u;i<n;i++){ m|=1u<<(o[i]^g); } return m; }
fn niebla(c:vec3f,w:vec3f)->vec3f{ let r=distance(w,U.cam.xyz); return mix(U.fog.rgb,c,exp(-r*U.fog.w)); }
fn sale(c:vec3f)->vec3f{ let k=max(c*EX[0],vec3f(0.)); return k/(1.+max(k.r,max(k.g,k.b))); }
fn cota(n:vec3f,p:vec3f,uv:vec2f)->mat3x3f{ let a=dpdx(p);let b=dpdy(p);let c=dpdx(uv);let d=dpdy(uv); let x=cross(b,n);let y=cross(n,a); let t=x*c.x+y*d.x; let s=x*c.y+y*d.y; let m=inverseSqrt(max(max(dot(t,t),dot(s,s)),1e-20)); return mat3x3f(t*m,s*m,n); }
`;
var WG_OBJ=/*wgsl*/`
// centroid: en el canto de una pieza, el centro del píxel cae fuera del triángulo y la normal se extrapolaría (salían puntos blancos en fila en los bordes)
struct VO{@invariant @builtin(position) pos:vec4f,@location(0) @interpolate(perspective,centroid) wp:vec3f,@location(1) @interpolate(perspective,centroid) n:vec3f,@location(2) @interpolate(perspective,centroid) t:vec4f,@location(3) uv:vec2f,@location(4) @interpolate(flat) mat:u32,@location(5) @interpolate(perspective,centroid) tint:vec3f,@location(6) @interpolate(perspective,centroid) q:vec3f};   // q: el mismo punto en reposo, que es como están las cosas en el mapa de sombras
struct VI{@location(0) p:vec3f,@location(1) n:vec4f,@location(2) t:vec4f,@location(3) uv:vec2f,@location(4) c:vec4f};
fn viento(p:vec3f,k:f32,n:vec3f)->vec3f{ let t=U.wind.w; let s=U.wind.z; let f=p.x*1.7+p.y*2.3; let g=sin(t*1.9+f*.35)*.6+sin(t*3.7+f)*.35+sin(t*7.1+p.z*3.+f*2.)*.18; return vec3f(U.wind.xy,0.)*k*k*s*(.10+.07*g)+n*k*s*.030*(sin(t*9.+p.z*5.+f*3.)+.6*sin(t*14.3+p.z*9.+f)); }
// puerta o bandera que acaba de llevarse un golpe: se cimbrea desde el suelo (gol0 = centro, suelo y radio; gol1 = desplazamiento a 2 m de altura)
fn golpe(p:vec3f)->vec3f{ let h=min((p.z-U.gol0.z)*.5,1.6); if(U.gol0.w<=0.||h<=0.||distance(p.xy,U.gol0.xy)>U.gol0.w){ return vec3f(0.); } return vec3f(U.gol1.xy*h*sqrt(h),0.); }
// tela que el dron lleva por delante: gira alrededor del canto por el que va cosida (tel0 = punto de ese canto a la altura del dron y media altura que
// arrastra; tel1 = normal y ángulo; tel2 = hacia el borde suelto y ancho)
struct Co{d:vec3f,n:vec3f};
fn cortina(p:vec3f,n:vec3f)->Co{ let q=p-U.tel0.xyz; let f=U.tel2.xyz; let g=U.tel1.xyz; let s=dot(q,f); let e=dot(q,g); if(U.tel0.w<=0.||s<.03||s>U.tel2.w+.08||abs(e)>.16){ return Co(vec3f(0.),n); } let x=length(q-f*s-g*e)/U.tel0.w; if(x>=1.){ return Co(vec3f(0.),n); }
  let a=U.tel1.w*(1.-x*x)*(1.-x*x); let c=cos(a); let z=sin(a); let nf=dot(n,f); let ng=dot(n,g); return Co(f*(s*(c-1.)-e*z)+g*(s*z+e*(c-1.)),n+f*(nf*(c-1.)-ng*z)+g*(nf*z+ng*(c-1.))); }
// lona cerrada que hace bolsa donde empuja el dron (bol0 = centro del empuje y radio que abarca el dron; bol1 = lo que se hunde; bol2 = normal de la lona y
// holgura del centro hasta los cantos cosidos, en la misma medida que k)
fn bolsa(p:vec3f,n:vec3f,k:f32)->Co{ let q=p-U.bol0.xyz; let e=dot(q,U.bol2.xyz); if(U.bol0.w<=0.||abs(e)>.13){ return Co(vec3f(0.),n); } let v=q-U.bol2.xyz*e; let r=length(v); let g=clamp(1.-(r-U.bol0.w)/1.1,0.,1.); let f=min(1.,k/max(U.bol2.w,.004))*g*sqrt(g); if(f<=0.){ return Co(vec3f(0.),n); }
  return Co(U.bol1.xyz*f,n+v/max(r,.01)*dot(U.bol1.xyz,n)*1.36*sqrt(g)*step(U.bol0.w,r)); }
fn vobj(i:VI)->VO{ var o:VO; let k=i.n.w; var co=cortina(i.p,i.n.xyz); if(u32(i.c.w*255.+.5)==24u){ co=bolsa(i.p,i.n.xyz,k); } var w=i.p+co.d+golpe(i.p); if(k>.001){ w+=viento(w,k,i.n.xyz*sign(i.t.w)); } o.wp=w; o.n=co.n; o.t=vec4f(i.t.xyz,select(abs(i.t.w),1.,k>.001));   // t.w: cara (las dos de una tela ondean juntas; 0, un mástil: se dobla sin ondear) y, en los drones, luz ambiente tapada
   o.uv=i.uv; o.mat=u32(i.c.w*255.+.5); o.tint=i.c.rgb*i.c.rgb; o.q=i.p; return o; }
@vertex fn vs_obj(i:VI)->VO{ var o=vobj(i); o.pos=proj(o.wp); return o; }
@group(1) @binding(0) var<uniform> V:mat4x4f;
@vertex fn vs_obj_s(i:VI)->@builtin(position) vec4f{ let k=i.n.w; var w=i.p; return V*vec4f(w,1.); }
struct Ob{m:mat4x4f,c:vec4f};
@group(1) @binding(0) var<uniform> O:Ob;
@vertex fn vs_din(i:VI)->VO{ var o:VO; o.wp=(O.m*vec4f(i.p,1.)).xyz; o.n=(O.m*vec4f(i.n.xyz,0.)).xyz; o.t=vec4f((O.m*vec4f(i.t.xyz,0.)).xyz,abs(i.t.w)); o.uv=i.uv; o.mat=u32(i.c.w*255.+.5); o.tint=i.c.rgb*i.c.rgb; o.q=o.wp; o.pos=proj(o.wp); return o; }
@vertex fn vs_din_s(i:VI)->@builtin(position) vec4f{ let c=U.shD*(O.m*vec4f(i.p,1.)); return vec4f(c.x*2.-1.,1.-c.y*2.,c.z,1.); }
// sarga 2/2 de mechas de 2 mm: devuelve la inclinación de la normal y si la mecha de arriba va a lo largo de x
fn sarga(uv:vec2f)->vec3f{ let p=uv*.5; let c=floor(p); let f=p-c-.5; let k=(i32(c.x)+i32(c.y)+40000)&3; let a=f32(k&1)-.5; if(k<2){ return vec3f((f.x+a)*.30,f.y,1.); } return vec3f(f.x,(f.y+a)*.30,0.); }
fn cieloEsp(d:vec3f,r:f32)->vec3f{ return textureSampleLevel(tSky,sR,skyuv(normalize(vec3f(d.xy,max(d.z,.02)))),r*7.).rgb; }
fn sombrea(i:VO,ff:bool)->vec3f{
  let v=normalize(U.cam.xyz-i.wp); var n=normalize(i.n); let gx=dpdx(i.uv); let gy=dpdy(i.uv); let m=i.mat; var alb=vec3f(.5); var rg=.8; var ao=i.t.w; var f0=.04; var tr=0.; var em=vec3f(0.); var met=0.; var wq=i.q; var nq=vec3f(0.); var sg=0.;
  if(m<14u){ let a=textureSampleGrad(tMA,sR,i.uv,m,gx,gy); let q=textureSampleGrad(tMN,sR,i.uv,m,gx,gy); alb=a.rgb*i.tint; rg=a.a; ao*=q.b; let x=q.xy*2.-1.; if(dot(n,v)<0.&&!ff){ n=-n; } let t=normalize(i.t.xyz-n*dot(i.t.xyz,n)); let b=cross(n,t); n=normalize(t*x.x+b*x.y+n*sqrt(max(1.-dot(x,x),.05))); if(m==9u){ f0=.20; met=.35; } }
  else if(m<26u){ let u=i.uv; alb=textureSampleGrad(tPr,sR,u,m-20u,gx,gy).rgb*i.tint*.86; let w=textureSampleGrad(tMN,sR,i.wp.xz*1.3+i.wp.y*.9,13u,dpdx(i.wp.xz)*1.3,dpdy(i.wp.xz)*1.3); if(!ff&&dot(n,v)<-.2){ n=-n; } n=normalize(n+vec3f((w.xy*2.-1.)*.35,0.)); tr=.34; rg=.72;
    if(m<22u){ let d=select(i.uv.x,i.uv.y,m==20u)*8.; let g=.012+(max(abs(gx.x),abs(gx.y))+max(abs(gy.x),abs(gy.y)))*4.; tr*=mix(.25,1.,smoothstep(-g,g,fract(d)-select(.055,.097,m==20u))); }   // a contraluz, el tubo de dentro de la funda hace sombra
    wq+=U.sun.xyz*.05; nq=U.sun.xyz; sg=.002; }   // la tela no se da sombra a sí misma ni se la da su tubo: con el grano del mapa de sombras salía una fila de puntos claros
  else if(m==32u){ em=i.tint*2.2; alb=vec3f(.1); } else if(m==33u){ alb=i.tint*.3; rg=.10; f0=.06; } else if(m==31u){ alb=i.tint; rg=.35; f0=.5; met=.8; } else if(m==34u){ if(!ff){ n=-n; } let g=max(length(gx),length(gy))*.5; let w=1.-smoothstep(.30,.95,g); let q=sarga(i.uv); let T=normalize(i.t.xyz-n*dot(i.t.xyz,n)); let B=cross(n,T); let h=abs(dot(v,select(B,T,q.z>.5))); alb=i.tint*mix(1.,mix(1.75,.45,h),w); n=normalize(n+(T*q.x+B*q.y)*.30*w); rg=.27; f0=.05; }
  else if(m==36u){ if(!ff){ n=-n; } alb=i.tint*(.93+.14*vn(i.uv*3.)); rg=.46; f0=.045; } else if(m==37u){ if(!ff){ n=-n; } alb=i.tint; rg=.20; f0=.05; tr=.55; } else if(m==38u){ if(!ff){ n=-n; } let T=normalize(i.t.xyz-n*dot(i.t.xyz,n)+vec3f(1e-5)); let q=i.uv*vec2f(.11,.34); let a=vn(q)+.5*vn(q*2.7+7.); let k=vec2f(vn(q+vec2f(.3,0.))+.5*vn((q+vec2f(.3,0.))*2.7+7.)-a,vn(q+vec2f(0.,.3))+.5*vn((q+vec2f(0.,.3))*2.7+7.)-a); n=normalize(n+(T*k.x+cross(n,T)*k.y)*.42); alb=i.tint; rg=.36; } else if(m==35u){ if(!ff){ n=-n; } let q=i.wp.xy; let z=pelo(q,max(length(dpdx(q)),length(dpdy(q)))); alb=i.tint*z.w; n=normalize(n+z.xyz); rg=1.; f0=0.; ao*=apoyo(i.wp); } else { alb=i.tint; rg=.55; if(!ff&&dot(n,v)<-.2){ n=-n; } }   // en el canto de un tubo se cuela a veces la cara de detrás: con su normal hacia fuera no se nota
  let l=U.sun.xyz; let nl=dot(n,l); if(sg==0.){ nq=n; sg=.012; } let s=sombra(wq,nq,i.pos.xy,sg)*sombraDron(i.wp)*select(1.,smoothstep(.05,.60,i.t.w),U.dron3.w<=0.); let A=ambiente(i.wp+n*.35,n); let At=select(vec3f(0.),ambiente(i.wp-n*.35,-n),tr>0.);
  var c=alb*(1.-met)*(U.sunc.rgb*(max(nl,0.)+tr*max(-nl,0.)*(alb*.4+.62))*s/PI+A*ao+At*tr*(alb*.5+.35));   // la tela a contraluz pierde menos blanco que con el color al cuadrado
  
  let r=reflect(-v,n); let fr=f0+(max(1.-rg,f0)-f0)*pow(1.-max(dot(n,v),0.),5.); let oc=clamp((A.g+.0001)/max(U.aG.x,.0001),0.,1.); c+=cieloEsp(r,rg)*fr*oc*ao*smoothstep(-.25,.15,r.z)*mix(vec3f(1.),i.tint,met)*(1.-rg*.55);
  if(s>0.&&nl>0.){ c+=U.sunc.rgb*ggx(n,v,l,max(rg,.12),f0)*s*mix(vec3f(1.),i.tint,met); }
  return niebla(c+em,i.wp); }
@fragment fn fs_obj(i:VO,@builtin(front_facing) ff:bool)->@location(0) vec4f{ return vec4f(sale(sombrea(i,ff)),1.); }
@fragment fn fs_nada()->@location(0) vec4f{ return vec4f(0.); }
// el dron del fantasma: el modelo de verdad, un poco transparente y con el contorno encendido
@fragment fn fs_espectro(i:VO,@builtin(front_facing) ff:bool)->@location(0) vec4f{ let v=normalize(U.cam.xyz-i.wp); let e=pow(1.-abs(dot(normalize(i.n),v)),2.2); let a=O.c.a*clamp(distance(i.wp,U.cam.xyz)*1.2-.3,0.,1.); let c=min(sale(sombrea(i,ff))*.80+O.c.rgb*(.09+.72*e),vec3f(.96)); return vec4f(c*a,a); }
// hélices girando: disco con la opacidad de tres palas a cada radio (uv en radios)
@fragment fn fs_disco(i:VO)->@location(0) vec4f{ let r=length(i.uv); let a=O.c.a*(1.-smoothstep(.965,1.,r))*smoothstep(.09,.14,r)*(.10+.30*exp(-r*2.6)+.16*smoothstep(.82,.95,r)); let c=sale(O.c.rgb*(U.sunc.rgb*max(U.sun.z,0.)*.32*sombra(i.wp,vec3f(0.,0.,1.),i.pos.xy,.02)+ambiente(i.wp,vec3f(0.,0.,1.)))); return vec4f(c*a,a); }
// tira de luces de otro piloto: un punto de luz de cara a la cámara, que a cualquier distancia ocupa por lo menos unos píxeles, como pasa con las de verdad
struct VL{@builtin(position) pos:vec4f,@location(0) uv:vec2f,@location(1) @interpolate(flat) k:f32};
@vertex fn vs_led(i:VI)->VL{ var o:VL; let c=O.m[3].xyz; let q=c-U.cam.xyz; let d=length(q); let f=q/max(d,.001); let r=normalize(cross(f,vec3f(0.,.001,1.))); let e=.065+d*.012; o.uv=i.uv; o.k=(.42+.58*smoothstep(-.35,.6,dot(f,normalize(O.m[0].xyz))))*smoothstep(.15,.6,d); o.pos=proj(c-f*.03+(r*i.uv.x+cross(r,f)*i.uv.y)*e); return o; }
@fragment fn fs_led(i:VL)->@location(0) vec4f{ let r=length(i.uv); let n=exp(-r*r*20.); let a=min(1.,n+.46*exp(-r*4.4)*(1.-smoothstep(.55,1.,r)))*i.k*O.c.a; return vec4f(mix(O.c.rgb,vec3f(1.),.42*n)*a,a*.85); }
// guía de carrera (guia.js). Colores de imagen, no de luz: se ven igual al sol que al atardecer. XR < 1 es la parte tapada por algo, que se trasluce
override XR:f32=1.;
struct VQ{@builtin(position) pos:vec4f,@location(0) wp:vec3f,@location(1) uv:vec2f,@location(2) @interpolate(flat) k:vec3f,@location(3) @interpolate(flat) mat:u32};
@vertex fn vs_guia(i:VI)->VQ{ var o:VQ; o.mat=u32(i.c.w*255.+.5); var w=i.p; if(o.mat==61u||o.mat==63u){ w+=i.t.xyz*1.4142*clamp(distance(w,U.cam.xyz)*.0036,.018,.12); } o.wp=w; o.uv=i.uv; o.k=i.c.rgb*i.c.rgb*10.; o.pos=proj(w); return o; }
@fragment fn fs_guia(i:VQ)->@location(0) vec4f{ let d=distance(i.wp,U.cam.xyz); let T=U.wind.w; var a=0.; var c=O.c.rgb; let x=abs(i.uv.x);
  let s=(i.uv.y+x*.40)/1.7-T*1.25; let g=fwidth(s); let gx=fwidth(i.uv.x);
  if(i.mat==60u){ let f=fract(s); let v=mix(smoothstep(0.,g+.01,f)*(1.-smoothstep(.34,.35+g,f)),.34,smoothstep(.35,.9,g)); let bo=smoothstep(.80-gx,.80,x); a=max(.13+.80*v,.62*bo)*smoothstep(.7,2.6,d)*(1.-smoothstep(24.,40.,d))*smoothstep(-.6,.8,i.uv.y-O.m[3].x); c=mix(c,vec3f(1.),.22*v); }
  else if(i.mat==62u){ let e=min(i.k.x-x,i.k.y-abs(i.uv.y)); a=(i.k.z*.09+.34*exp(-max(e,0.)*8.))*smoothstep(.5,3.2,d); }
  else { let y=abs(i.uv.y); a=.96*(1.-smoothstep(.45,1.,x)); if(i.mat==63u){ a*=.16+.84*smoothstep(i.k.x-.62,i.k.x-.55,y); } c=mix(c,vec3f(1.),.45*(1.-smoothstep(0.,.55,x))); a*=smoothstep(.12,.7,d); }
  a*=O.c.a*XR; return vec4f(c*.66*a,a); }
`;
var WG_ARB=/*wgsl*/`
struct VT{@builtin(position) pos:vec4f,@location(0) wp:vec3f,@location(1) n:vec3f,@location(2) uv:vec2f,@location(3) @interpolate(flat) k:vec4u,@location(4) ao:f32,@location(5) @interpolate(flat) tf:vec3f};
struct TI{@location(0) p:vec3f,@location(1) n:vec4u,@location(2) uv:vec2f,@location(3) x:vec4u,@location(4) a:vec4f,@location(5) b:vec4f};
fn sb(x:u32)->f32{ return f32(select(i32(x),i32(x)-256,x>127u))/127.; }
fn arb(i:TI,sw:f32)->VT{ var o:VT; let c=cos(i.a.w);let s=sin(i.a.w); let p=vec3f((i.p.x*c-i.p.y*s)*i.b.x,(i.p.x*s+i.p.y*c)*i.b.x,i.p.z*i.b.y); let n0=vec3f(sb(i.n.x),sb(i.n.y),sb(i.n.z)); let n=normalize(vec3f((n0.x*c-n0.y*s)/i.b.x,(n0.x*s+n0.y*c)/i.b.x,n0.z/i.b.y)); var w=p+i.a.xyz; let k=f32(i.x.x)/255.;
  if(sw>0.){ let t=U.wind.w; let f=i.a.x*.9+i.a.y*1.3; let g=.55+.45*sin(t*.9+f)+.25*sin(t*2.3+f*2.1); w+=vec3f(U.wind.xy,0.)*(U.wind.z*k*k*(p.z*.012+.03)*g); if(i.x.w!=0u){ let h=f32(i.x.z)*.41; w+=n*(U.wind.z*k*.018*(sin(t*5.3+h+p.z)+.7*sin(t*8.7+h*1.7))); } }
  o.wp=w; o.n=n; o.uv=i.uv; o.k=vec4u(i.x.w,i.x.y,u32(i.b.w),i.x.z); o.ao=f32(i.n.w)/255.; o.tf=vec3f(i.b.z,fract(i.b.w),i.b.y); return o; }
@vertex fn vs_arb(i:TI)->VT{ var o=arb(i,1.); o.pos=proj(o.wp); return o; }
@group(1) @binding(0) var<uniform> V:mat4x4f;
@vertex fn vs_arb_s(i:TI)->VT{ var o=arb(i,0.); o.pos=V*vec4f(o.wp,1.); return o; }
fn huella(i:VT,gx:vec2f,gy:vec2f)->f32{ let k=select(vec2f(512.),vec2f(1536.,512.),i.k.x==2u||i.k.x==4u); return max(length(gx*k),length(gy*k)); }
fn hoja(i:VT,gx:vec2f,gy:vec2f)->vec4f{ if(i.k.x==2u||i.k.x==4u){ return textureSampleGrad(tPA,sR,i.uv,i.k.y,gx,gy); } return textureSampleGrad(tHA,sR,i.uv,i.k.y,gx,gy); }
@fragment fn fs_arb_s(i:VT){ let gx=dpdx(i.uv);let gy=dpdy(i.uv); if(i.k.x!=0u){ let um=mix(.45,.06+.88*ign(i.pos.xy),smoothstep(1.,2.5,huella(i,gx,gy))); if(hoja(i,gx,gy).a<um){ discard; } } }
fn arbol(i:VT)->vec4f{
  let gx=dpdx(i.uv)*.75;let gy=dpdy(i.uv)*.75; let v=normalize(U.cam.xyz-i.wp); var n=normalize(i.n); let l=U.sun.xyz; let B=cota(n,i.wp,i.uv); var a=1.; var alb:vec3f; var ao=i.ao; var tr=0.; var sp=0.; let bu=vec2f(i.uv.x*2.,i.wp.z*.8); let bx=dpdx(bu);let by=dpdy(bu); let hj=i.k.x!=0u; let ra=i.k.x>=3u;
  if(!hj){ let t=textureSampleGrad(tMA,sR,bu,i.k.z,bx,by); let q=textureSampleGrad(tMN,sR,bu,i.k.z,bx,by); alb=t.rgb*cort(i.k.z)*(1.+i.tf.x*.4); n=normalize(n+B[0]*(q.x*2.-1.)*.8+B[1]*(q.y*2.-1.)*.8); ao*=q.b; if(dot(n,v)<-.3){ n=-n; } }
  else { let t=hoja(i,gx,gy); a=mix(clamp((t.a-.5)/max(fwidth(t.a),.0001)+.5,0.,1.),t.a,smoothstep(1.,2.6,huella(i,gx,gy))); if(a<=.008){ discard; } alb=t.rgb; let h=f32(i.k.w)/255.; alb*=(1.+i.tf.x)*(.86+.28*h)*vec3f(1.+i.tf.x*.5+(h-.5)*.16,1.,1.-(h-.5)*.12);
    if(!ra){ var q:vec4f; if(i.k.x==2u){ q=textureSampleGrad(tPN,sR,i.uv,i.k.y,gx,gy); } else { q=textureSampleGrad(tHN,sR,i.uv,i.k.y,gx,gy); } let x=(q.xy*2.-1.)*.75; n=normalize(n+B[0]*x.x-B[1]*x.y); ao*=mix(1.,q.b,.8); tr=.55; sp=1.; } }
  let sa=mix(1.,smoothstep(.0,.55,ao),select(0.,.55,hj));
  // ramilla sin hojas: se ilumina como un cilindro fino
  if(ra){ let s=sombra(i.wp,l,i.pos.xy,.10)*sa; return vec4f(sale(niebla(alb*(U.sunc.rgb*(cilindro(v,l)*s/PI)+ambiente(i.wp+v*.6,v)*sqrt(ao)),i.wp)),a); }
  let s=sombra(i.wp,n,i.pos.xy,select(.02,.10,hj)); let nl=dot(n,l); let am=ambiente(i.wp+n*1.2,n)*mix(ao,sqrt(ao),.35)*mix(vec3f(1.),dentro(ao),select(0.,1.,hj)); let wr=select(max(nl,0.),max((nl+.25)/1.25,0.)*.92,hj);
  var c=alb*(U.sunc.rgb*(wr*s*sa/PI)+am); if(tr>0.){ let bk=max(dot(-n,l),0.)*.6+.4*pow(max(dot(-v,l),0.),3.); c+=alb*vec3f(1.25,1.35,.45)*U.sunc.rgb*(tr*bk*s*sa/PI); }
  if(sp>0.&&nl>0.){ c+=U.sunc.rgb*ggx(n,v,l,.46,.035)*s*.3*sa*clamp(1.2+1.2*dot(v,l),0.,1.); }
  return vec4f(sale(niebla(c,i.wp)),a); }
@fragment fn fs_arb(i:VT)->SM{ if(i.tf.y>ignt(i.pos.xy)*.995+.001){ discard; } let c=arbol(i); let m=select(15u,muestras(c.a,i.pos.xy,f32(i.k.w)/255.+f32(i.k.x)),i.k.x!=0u); if(m==0u){ discard; } return SM(vec4f(c.rgb,1.),m); }
// follaje muy fino (ramillas sin hojas, pimientos): transparencia de verdad, del fondo hacia delante
@fragment fn fs_rama(i:VT)->@location(0) vec4f{ let c=arbol(i); let a=c.a*(1.-i.tf.y); return vec4f(c.rgb*a,a); }
`;
var WG_SUELO=/*wgsl*/`
struct VG{@builtin(position) pos:vec4f};
@vertex fn vs_suelo(@builtin(vertex_index) vi:u32)->VG{ let q=vi/6u; let k=vi%6u; let NS=96u; let i=q/NS; let j=q%NS; let a=select(0u,1u,k==1u||k==2u||k==4u); let b=select(0u,1u,k==2u||k==4u||k==5u); let ii=f32(i+b); let h=max(U.cam.z,.03); var r=h*tan(min(ii,25.)*.0523599); if(ii>25.){ r=h*3.732*pow(1.115,ii-25.); } r=min(r,900.); let t=f32((j+a)%NS)/f32(NS)*2.*PI; var o:VG; o.pos=proj(vec3f(U.cam.xy+r*vec2f(cos(t),sin(t)),0.)); return o; }
fn hexw(uv:vec2f)->array<vec3f,3>{ let s=vec2f(uv.x-uv.y*.57735027,uv.y*1.15470054); let b=floor(s); let f=s-b; let z=1.-f.x-f.y; if(z>0.){ return array<vec3f,3>(vec3f(b,z),vec3f(b+vec2f(0.,1.),f.y),vec3f(b+vec2f(1.,0.),f.x)); } return array<vec3f,3>(vec3f(b+vec2f(1.,1.),-z),vec3f(b+vec2f(1.,0.),1.-f.y),vec3f(b+vec2f(0.,1.),1.-f.x)); }
struct Cs{a:vec4f,n:vec4f};
fn capa(w:vec2f,l:u32,sc:f32,gx:vec2f,gy:vec2f)->Cs{ let u=w*sc; let x=gx*sc; let y=gy*sc; var h=hexw(u*1.6); var A=vec4f(0.);var N=vec4f(0.);var W=0.; for(var i=0;i<3;i++){ let c=vec2i(h[i].xy); let o=h2(c); let an=(h2(c+vec2i(7,3)).x-.5)*1.1; let cs=cos(an);let sn=sin(an); let R=mat2x2f(cs,sn,-sn,cs); let ctr=vec2f(0.); let uu=R*u+o; let k=pow(h[i].z,5.); if(k<.0008){ continue; } let a=textureSampleGrad(tMA,sR,uu,l,R*x,R*y); let q=textureSampleGrad(tMN,sR,uu,l,R*x,R*y); let kk=k*(.35+dot(a.rgb,vec3f(.3,.6,.1))*3.); A+=a*kk; let nn=(q.xy*2.-1.)*R; N+=vec4f(nn,q.b,0.)*kk; W+=kk; } return Cs(A/W,N/W); }
struct Suelo{c:vec3f,n:vec3f,ao:f32,v:f32,g:vec4f};
fn seca()->f32{ return clamp(-U.gnd.x*3.4,0.,1.); }
fn verdor(w:vec2f,m:f32)->f32{ let a=vn(w*2.3)*.5+vn(w*5.7+31.)*.3+vn(w*13.1)*.2; let b=vn(w*.31+7.)*.6+vn(w*.83+3.)*.4; return clamp((m+U.gnd.x-.5)*1.6+.44+(a-.5)*1.05+(b-.5)*.60,0.,1.); }
fn suelo(w:vec2f,gx:vec2f,gy:vec2f)->Suelo{ let g=textureSampleLevel(tGr,sC,vec2f(w.x*U.gnd.z+.5,.5-w.y*U.gnd.z),0.); let lod=length(gx)+length(gy); let vv=verdor(w,g.r); let A=capa(w,0u,.390625,gx,gy); let B=capa(w+vec2f(3.7,1.9),1u,.390625,gx,gy);
  let lA=dot(A.a.rgb,vec3f(.3,.6,.1));let lB=dot(B.a.rgb,vec3f(.3,.6,.1)); let k=smoothstep(.02,.88,vv+(lB*5.-lA*2.)*.12+(vn(w*31.)-.5)*.16)*.94; let se=seca(); var c=mix(A.a.rgb*mix(vec3f(.771,1.033,1.148),vec3f(1.20,1.37,1.76),se),B.a.rgb*mix(vec3f(.705,1.025,1.246),vec3f(1.02,1.12,1.50),se),k); var n=mix(A.n,B.n,k);
  let j=vn(w*3.1)*.5+vn(w*9.7)*.5; let d=smoothstep(.25,.75,g.g+(j-.5)*.55)*step(.02,g.g); if(d>.0){ let t=capa(w,2u,.5,gx,gy); c=mix(c,t.a.rgb*vec3f(1.12,1.0,.86),d); n=mix(n,t.n,d); }
  let r=smoothstep(.3,.7,g.b+(j-.5)*.4)*step(.02,g.b); if(r>.0){ let t=capa(w,3u,.6667,gx,gy); c=mix(c,t.a.rgb,r*.85); n=mix(n,t.n,r*.85); }
  let f=smoothstep(.3,.7,g.a+(j-.5)*.5)*step(.02,g.a); if(f>.0){ let t=capa(w,4u,.5,gx,gy); c=mix(c,t.a.rgb,f); n=mix(n,t.n,f); }
  var o:Suelo; o.c=c; o.n=normalize(vec3f(n.xy*1.1,1.)); o.ao=n.z; o.v=k*(1.-d)*(1.-r)*(1.-f); o.g=g; return o; }
// Césped de green de golf (opcional): corto, denso y parejo, sin calvas ni hojas, con las pasadas de la segadora. Cada pasada tumba la hierba hacia un lado y se ve
// clara si la hierba se aleja de quien mira y oscura si viene hacia él. Solo cubre la pradera: bajo los árboles, el picadero y los caminos siguen como son
const LVERDE:f32=.1033;   // luminancia media de la textura del césped
fn pradera(g:vec4f)->f32{ return (1.-smoothstep(.10,.45,g.a))*(1.-smoothstep(.25,.55,g.b))*(1.-smoothstep(.45,.75,g.g)); }
fn pasadas(w:vec2f,f:f32)->vec2f{ let q=vec2f(dot(w,vec2f(-.2113,.9774)),dot(w,vec2f(.9774,.2113)))+(vn(w*.4)-.5)*.10; let K=clamp(.9/max(f,.001),0.,14.); return clamp(sin(q*PI/vec2f(1.9))*K,vec2f(-1.),vec2f(1.))*min(1.,K*.8); }
fn cespedGreen(w:vec2f)->vec3f{ let a=vn(w*.33+5.)*.6+vn(w*1.3)*.4; return mix(vec3f(.060,.111,.027),vec3f(.078,.128,.034),a); }
fn green(w:vec2f,gx:vec2f,gy:vec2f,d:vec3f)->Suelo{
  let g=textureSampleLevel(tGr,sC,vec2f(w.x*U.gnd.z+.5,.5-w.y*U.gnd.z),0.); let L=pradera(g); var o:Suelo; if(L<.995){ o=suelo(w,gx,gy); } if(L<.005){ return o; }
  let z=2.6; let B=capa(w*z+vec2f(1.3,7.1),1u,.390625,gx*z,gy*z); let q=clamp(dot(B.a.rgb,vec3f(.3,.6,.1))/LVERDE,.3,2.); let s=pasadas(w,length(gx)+length(gy)); let u=normalize(d.xy+vec2f(1e-5,0.))*min(1.,length(d.xy)*1.3); let e=vec2f(.9774,.2113); let e2=vec2f(-.2113,.9774);
  let t=1.+.20*s.x*dot(u,e)+.11*s.y*dot(u,e2)+.035*s.x; var p:Suelo; p.c=cespedGreen(w)*t*mix(1.,q,.42); p.n=normalize(vec3f(B.n.xy*.42+(e*s.x+e2*s.y*.5)*.05,1.)); p.ao=mix(1.,B.n.z,.45); p.v=.75; p.g=vec4f(1.,0.,0.,0.); if(L>=.995){ return p; }
  p.c=mix(o.c,p.c,L); p.n=normalize(mix(o.n,p.n,L)); p.ao=mix(o.ao,p.ao,L); p.v=mix(o.v,p.v,L); p.g=mix(o.g,p.g,L); return p; }
@fragment fn fs_suelo(@builtin(position) px:vec4f)->@location(0) vec4f{
  let R=rayo(px.xy); let t=-R.o.z/min(R.d.z,-1e-5); let w=R.o+R.d*min(t,2000.); let P=w.xy; var gx=dpdx(P);var gy=dpdy(P); let lim=6.; if(dot(gx,gx)>lim){gx=normalize(gx)*sqrt(lim);} if(dot(gy,gy)>lim){gy=normalize(gy)*sqrt(lim);}
  var S:Suelo; if(U.esp.x>.5){ S=green(P,gx,gy,R.d); } else { S=suelo(P,gx,gy); } let r=min(t,900.); let v=-R.d; let l=U.sun.xyz; let wp=vec3f(P,0.); let s=sombra(wp,vec3f(0.,0.,1.),px.xy,.006)*sombraDron(wp); let A=ambiente(wp+vec3f(0.,0.,.25),normalize(mix(S.n,vec3f(0.,0.,1.),.5)));
  // moqueta de la salida: se pinta aquí, en la malla fina del suelo, porque la cámara está a 4 cm de ella y un polígono grande se deformaría con el gran angular
  var am=1.; { let O=U.misc.zw; if(distance(P,O)<4.){ let c0=cos(U.dron2.z);let s0=sin(U.dron2.z); let k=max(1.-.0165/max(U.cam.z,.02),0.); let e=mix(U.cam.xy,P,k)-O; let q=vec2f(e.x*c0+e.y*s0,e.y*c0-e.x*s0); let e1=P-O; let q1=vec2f(e1.x*c0+e1.y*s0,e1.y*c0-e1.x*s0); let g=max(length(gx),length(gy)); let f=max(g*.6,.0008); let d=min(.70-abs(q.x),1.75-abs(q.y)); let d1=min(.70-abs(q1.x),1.75-abs(q1.y)); let m=smoothstep(-f,f,d); let can=smoothstep(-f,f,d1);
    if(max(m,can)>0.){ var na=0.; for(var i=0;i<4;i++){ let y=abs(q.y+1.30-f32(i)*.8667); if(y<.24+f){ for(var j=0;j<3;j++){ let x=q.x+.35-f32(j)*.30+.17*y/.24; na=max(na,smoothstep(-f,f,min(min(x,.10-x),.24-y))); } } }
      let z=pelo(q,g); let tin=mix(vec3f(.030,.030,.032),vec3f(.64,.104,.016),na)*z.w; let w1=max(m,can); S.c=mix(S.c,mix(vec3f(.012),tin,m),w1); S.n=normalize(mix(S.n,vec3f(0.,0.,1.)+z.xyz,w1)); S.ao=mix(S.ao,apoyo(wp),w1); S.v*=1.-w1; S.g=mix(S.g,vec4f(0.,1.,0.,0.),w1); am=mix(1.,.5,can*(1.-m)); } } }
  // el césped visto de canto: algo más claro hacia la luz (hojas traslúcidas) y casi igual con el sol a la espalda
  let ho=normalize(vec3f(l.xy,.0001)); let bk=max(dot(-v,l),0.); let cv=1.-abs(v.z); let sh=1.+cv*(.08+.22*dot(-v.xy,ho.xy))*(1.-S.g.g)*(1.-S.g.b); let nl=max(dot(S.n,l),0.);
  var c=S.c*(U.sunc.rgb*(nl*s*sh*am/PI)+A*mix(1.,S.ao,.8)*am); c+=S.c*vec3f(1.1,1.3,.4)*U.sunc.rgb*(S.v*.35*pow(bk,3.)*cv*s/PI);
  return vec4f(sale(niebla(c,wp)),1.); }
// ---- briznas alrededor de la cámara
override GS:f32=.055; override GN:u32=58u; override G0:f32=0.; override G1:f32=1.6; override GW:f32=.0022;
struct VB{@builtin(position) pos:vec4f,@location(0) c:vec3f,@location(1) n:vec3f,@location(2) wp:vec3f,@location(3) k:vec3f};
@vertex fn vs_brizna(@builtin(vertex_index) vi:u32,@builtin(instance_index) ii:u32)->VB{ var o:VB; o.pos=vec4f(0.,0.,-1.,1.); let cp=U.cam.xy; let cell=vec2i(floor(cp/GS))-vec2i(i32(GN/2u))+vec2i(i32(ii%GN),i32(ii/GN)); let h=h2(cell); let b=(vec2f(cell)+h)*GS; if(fract(h.x*7.13+h.y*31.7)>U.gnd.w){ return o; } let d=distance(b,cp); if(d>G1||d<G0*.82){ return o; } { let pr=b-U.misc.zw; let c=cos(U.dron2.z); let q=vec2f(pr.x*c+pr.y*sin(U.dron2.z),pr.y*c-pr.x*sin(U.dron2.z)); if(all(abs(q)<vec2f(.72,1.77))){ return o; } }
  let g=textureSampleLevel(tGr,sC,vec2f(b.x*U.gnd.z+.5,.5-b.y*U.gnd.z),0.); let hf=(1.-g.g*1.6)*(1.-g.b*2.)*(1.-g.a*1.7)*step(.12,g.r); if(hf<.15){ return o; }
  let bl=i32(vi/7u); let k=vi%7u; let r=h2(cell*17+vec2i(bl,bl*31)); let r2=h2(cell*5+vec2i(bl*13,7)); let r3=h2(cell+vec2i(91*bl,17)); let base=b+(r-.5)*GS*1.7; let vv=verdor(base,g.r); 
  let edge=smoothstep(G1,G1*.80,d+(r2.x-.5)*G1*.2)*smoothstep(G0*.82-.02,G0+.001,d+(r2.y-.5)*G0*.1+.01); let tuft=smoothstep(.62,.9,vn(b*1.7+11.))*.045; let pg=select(0.,pradera(g),U.esp.x>.5); let ht=mix((.020+.022*vv+.020*r2.x+tuft)*hf*U.gnd.y,.0065+.0035*r2.x,pg)*edge; if(ht<.003){ return o; }
  let c0=irot(U.poses[8].q,vec3f(base,0.)-U.cam.xyz); if(atan2(length(c0.xy),c0.z)>1.75&&d>.25){ return o; }
  let t=array<f32,7>(0.,0.,.42,.42,.76,.76,1.)[k]; let sd=select(-1.,1.,(k&1u)==1u)*select(1.,0.,k==6u); let an=r.x*6.2832; let dir=vec2f(cos(an),sin(an)); let sidev=vec2f(-dir.y,dir.x); let bend=(.35+.9*r2.y)*t*t; let wn=U.wind.xy*U.wind.z*.25*t*t*(1.+.6*sin(U.wind.w*3.1+b.x*2.+b.y*1.3)); let wd=GW*(.7+.6*r3.x)*(1.-.62*t*t); let p=vec3f(base+(dir*bend+wn)*ht+sidev*sd*wd,ht*(t-.22*bend*t));
  let gr=step(r3.y,vv*1.15-.06+.12*r.y); let dry=mix(vec3f(.272,.226,.122),vec3f(.345,.254,.150),seca())*(.72+.62*r2.y); let grn=mix(vec3f(.078,.108,.036),vec3f(.134,.160,.062),r2.x)*(.80+.45*r3.x); o.c=mix(mix(dry,grn,gr),cespedGreen(base)*(.95+.5*r2.y),pg)*(.80+.35*t); o.n=normalize(vec3f(dir*(.30+.5*t)*select(-1.,1.,r.y>.5),1.)); o.wp=p; 
  let c=(U.shN*vec4f(p+vec3f(0.,0.,.01)+U.sun.xyz*.02,1.)).xyz; var s=1.; if(U.sunc.w<.5){ s=0.; } else if(all(c.xy>vec2f(0.))&&all(c.xy<vec2f(1.))){ s=textureSampleCompareLevel(tSN,sS,c.xy,c.z-.012/U.shp.w); } o.k=vec3f(.30+.70*smoothstep(0.,.7,t),s,gr); o.pos=proj(p); return o; }
@fragment fn fs_brizna(i:VB,@builtin(front_facing) ff:bool)->@location(0) vec4f{ let v=normalize(U.cam.xyz-i.wp); let n=normalize(i.n); let l=U.sun.xyz; let s=i.k.y*sombraDron(i.wp); let nl=dot(n,l); let A=ambiente(vec3f(i.wp.xy,.3),vec3f(0.,0.,1.)); let bk=max(dot(-v,l),0.); var c=i.c*(U.sunc.rgb*(max(nl,0.)*.85+.12)*s*mix(.55,1.,i.k.x)/PI+A*i.k.x); c+=i.c*mix(vec3f(1.),vec3f(1.15,1.4,.35),i.k.z)*U.sunc.rgb*(.75*pow(bk,4.)*s*i.k.x/PI); return vec4f(sale(c),1.); }
`;
// ---- árboles lejanos: cada especie se retrata desde 8 lados (color, normales, oclusión y profundidad) y se ilumina en vivo
var WG_IMPH=/*wgsl*/`
struct HV{m:mat4x4f,r:vec4f,u:vec4f,d:vec4f};
@group(1) @binding(0) var<uniform> V:HV;
struct VT{@builtin(position) pos:vec4f,@location(0) wp:vec3f,@location(1) n:vec3f,@location(2) uv:vec2f,@location(3) @interpolate(flat) k:vec4u,@location(4) ao:f32};
struct TI{@location(0) p:vec3f,@location(1) n:vec4u,@location(2) uv:vec2f,@location(3) x:vec4u};
fn sb(x:u32)->f32{ return f32(select(i32(x),i32(x)-256,x>127u))/127.; }
@vertex fn vs_imph(i:TI)->VT{ var o:VT; o.wp=i.p; o.n=normalize(vec3f(sb(i.n.x),sb(i.n.y),sb(i.n.z))); o.uv=i.uv; o.k=vec4u(i.x.w,i.x.y,u32(V.d.w),i.x.z); o.ao=f32(i.n.w)/255.; o.pos=V.m*vec4f(i.p,1.); return o; }
struct SI{@location(0) a:vec4f,@location(1) b:vec4f};
@fragment fn fs_imph(i:VT)->SI{ let gx=dpdx(i.uv)*.55;let gy=dpdy(i.uv)*.55; var n=normalize(i.n); let B=cota(n,i.wp,i.uv); var alb:vec3f; var ao=i.ao; let v=-V.d.xyz; let bu=vec2f(i.uv.x*2.,i.wp.z*.8); let bx=dpdx(bu);let by=dpdy(bu);
  if(i.k.x==0u){ let t=textureSampleGrad(tMA,sR,bu,i.k.z,bx,by); let q=textureSampleGrad(tMN,sR,bu,i.k.z,bx,by); alb=t.rgb*cort(i.k.z); n=normalize(n+B[0]*(q.x*2.-1.)*.8+B[1]*(q.y*2.-1.)*.8); ao*=q.b; }
  else { var t:vec4f; var q:vec4f; if(i.k.x==2u||i.k.x==4u){ t=textureSampleGrad(tPA,sR,i.uv,i.k.y,gx,gy); q=textureSampleGrad(tPN,sR,i.uv,i.k.y,gx,gy); } else { t=textureSampleGrad(tHA,sR,i.uv,i.k.y,gx,gy); q=textureSampleGrad(tHN,sR,i.uv,i.k.y,gx,gy); } let hk=select(vec2f(512.),vec2f(1536.,512.),i.k.x==2u||i.k.x==4u); let um=mix(.45,.06+.88*ign(i.pos.xy),smoothstep(1.,2.5,max(length(gx*hk),length(gy*hk)))); if(t.a<um){ discard; } let x=(q.xy*2.-1.)*.75; n=normalize(n+B[0]*x.x-B[1]*x.y); let h=f32(i.k.w)/255.; alb=t.rgb*(.86+.28*h)*vec3f(1.+(h-.5)*.16,1.,1.-(h-.5)*.12); ao*=mix(1.,q.b,.8); }
  let c=dot(n,v); if(c<.05){ n=normalize(n+v*(.05-c)); } var o:SI; o.a=vec4f(alb,1.); o.b=vec4f(dot(n,V.r.xyz)*.5+.5,dot(n,V.u.xyz)*.5+.5,ao,clamp(dot(i.wp-vec3f(0.,0.,V.u.w),v)/V.r.w*.5+.5,0.,1.)); return o; }
`;
var WG_IMPM=/*wgsl*/`
@group(0) @binding(0) var a:texture_2d<f32>;
@group(0) @binding(1) var b:texture_2d<f32>;
@vertex fn vs(@builtin(vertex_index) i:u32)->@builtin(position) vec4f{ return vec4f(f32(i32(i&1u)*4-1),f32(i32(i>>1u)*4-1),0.,1.); }
struct SI{@location(0) a:vec4f,@location(1) b:vec4f};
@fragment fn fs_impm(@builtin(position) p:vec4f)->SI{ let q=vec2i(p.xy)*2; let m=vec2i(textureDimensions(a))-1; var A=vec4f(0.);var B=vec4f(0.);var W=0.; for(var y=0;y<2;y++){ for(var x=0;x<2;x++){ let k=min(q+vec2i(x,y),m); let t=textureLoad(a,k,0); let w=t.a+.0005; A+=vec4f(t.rgb*w,t.a); B+=textureLoad(b,k,0)*w; W+=w; } } var o:SI; o.a=vec4f(A.rgb/W,A.a*.25); o.b=B/W; return o; }
`;
var WG_IMP=/*wgsl*/`
@group(1) @binding(0) var tIA:texture_2d_array<f32>;
@group(1) @binding(1) var tIN:texture_2d_array<f32>;
struct VP{@builtin(position) pos:vec4f,@location(0) uv:vec2f,@location(1) wp:vec3f,@location(2) @interpolate(flat) k:vec4f,@location(3) @interpolate(flat) r:vec4f,@location(4) @interpolate(flat) t:vec4f};
@vertex fn vs_imp(@builtin(vertex_index) vi:u32,@location(0) a:vec4f,@location(1) b:vec4f)->VP{ let q=vi/6u; let c=vi%6u; let NX=3u; let i=f32(q%NX+select(0u,1u,c==1u||c==2u||c==4u))/f32(NX); let j=f32(q/NX+select(0u,1u,c==2u||c==4u||c==5u))/6.;
  let d=a.xy-U.cam.xy; let l=max(length(d),.01); let f=d/l; let R=vec3f(f.y,-f.x,0.); let W=abs(a.w); let g=atan2(-d.x*0.-d.y,-d.x)-a.z; let ph=fract(g/(2.*PI)+1.)*8.; let n0=floor(ph+.0001); let w=ph-n0; let t=U.wind.w; let z=j*b.x; let sw=U.wind.z*(z*.006)*(.55+.45*sin(t*.9+a.x*.9+a.y*1.3));
  let p=vec3f(a.xy,0.)+R*((i*2.-1.)*W)+vec3f(0.,0.,z*1.04-.02*b.x)+vec3f(U.wind.xy*sw,0.); var o:VP; o.wp=p; o.uv=vec2f(i,1.-j); o.k=vec4f(b.z+n0%8.,b.z+(n0+1.)%8.,0.,b.w); o.r=vec4f(R,W); o.t=vec4f(b.y,b.x,w,0.); o.pos=proj(p); return o; }
struct Vi{a:vec4f,n:vec4f};
// vista guardada l, girada de grados respecto a la cámara: se busca en ella el punto que de verdad se ve en este píxel, con la profundidad que guarda
fn vista(uv:vec2f,l:u32,de:f32,gx:vec2f,gy:vec2f)->Vi{ let s=sin(de);let c=cos(de); let x=uv.x*2.-1.; var d=.45*sqrt(max(1.-x*x,0.)); var u=vec2f(clamp((x-d*s)/c,-1.,1.)*.5+.5,uv.y);
  for(var k=0;k<2;k++){ let t=textureSampleGrad(tIA,sC,u,l,gx*4.,gy*4.).a; let q=textureSampleGrad(tIN,sC,u,l,gx*4.,gy*4.).a; d=mix(d,q*2.-1.,clamp(t*3.,0.,1.)); u.x=clamp((x-d*s)/c,-1.,1.)*.5+.5; }
  return Vi(textureSampleGrad(tIA,sC,u,l,gx,gy),textureSampleGrad(tIN,sC,u,l,gx,gy)); }
fn impostor(i:VP,ra:bool)->vec4f{ let gx=dpdx(i.uv);let gy=dpdy(i.uv); let l0=u32(i.k.x+.5);let l1=u32(i.k.y+.5); let f=i.t.z; let w=smoothstep(.44,.56,f); let P8=.78539816; var A:vec4f;var N:vec4f;
  if(w<=0.){ let q=vista(i.uv,l0,-f*P8,gx,gy); A=q.a;N=q.n; } else if(w>=1.){ let q=vista(i.uv,l1,(1.-f)*P8,gx,gy); A=q.a;N=q.n; }
  else { let q=vista(i.uv,l0,-f*P8,gx,gy); let z=vista(i.uv,l1,(1.-f)*P8,gx,gy); let wa=q.a.a*(1.-w)+.0001; let wb=z.a.a*w+.0001; A=vec4f((q.a.rgb*wa+z.a.rgb*wb)/(wa+wb),mix(q.a.a,z.a.a,w)); N=(q.n*wa+z.n*wb)/(wa+wb); }
  let tx=max(length(gx*vec2f(256.,512.)),length(gy*vec2f(256.,512.))); let ob=1.-pow(1.-A.a,1.7); let al=mix(clamp((ob-.5)*1.9+.5,0.,1.),ob,smoothstep(.35,1.1,tx)); if(al<.02||(!ra&&1.-i.k.w<=ignt(i.pos.xy)*.995+.001)){ discard; }
  let R=i.r.xyz; let F=vec3f(-R.y,R.x,0.); let nxy=N.xy*2.-1.; let n=normalize(R*nxy.x+vec3f(0.,0.,nxy.y)-F*sqrt(max(1.-dot(nxy,nxy),.0025))); let wp=i.wp-F*((N.a*2.-1.)*i.r.w); let v=normalize(U.cam.xyz-wp); let L=U.sun.xyz; let ao=N.b; let verde=clamp((A.g/max(A.r,.004)-1.02)*5.,0.,1.); let alb=A.rgb*(1.+i.t.x)*vec3f(1.+i.t.x*.5,1.,1.);
  let s=sombra(wp,n,i.pos.xy,.12); let nl=dot(n,L); let am=ambiente(wp+n*1.2,n)*mix(ao,sqrt(ao),.35)*mix(vec3f(1.),dentro(ao),verde); let wr=mix(select(max(nl,0.),cilindro(v,L),ra),max((nl+.25)/1.25,0.)*.92,verde); let sa=mix(1.,smoothstep(.0,.55,ao),.5); var c=alb*(U.sunc.rgb*(wr*s*sa/PI)+am); let bk=max(dot(-n,L),0.)*.6+.4*pow(max(dot(-v,L),0.),3.); c+=alb*vec3f(1.25,1.35,.45)*U.sunc.rgb*(.55*verde*bk*s*sa/PI); if(nl>0.){ c+=U.sunc.rgb*ggx(n,v,L,.5,.035)*s*.25*sa*verde*clamp(1.2+1.2*dot(v,L),0.,1.); }
  return vec4f(sale(niebla(c,wp)),al); }
@fragment fn fs_imp(i:VP)->SM{ let c=impostor(i,false); let m=muestras(c.a,i.pos.xy,fract(i.r.x*7.7+i.t.x*3.1+i.t.y)); if(m==0u){ discard; } return SM(vec4f(c.rgb,1.),m); }
@fragment fn fs_impr(i:VP)->@location(0) vec4f{ let c=impostor(i,true); let a=c.a*(1.-i.k.w); return vec4f(c.rgb*a,a); }
`;
var WG_CIELO=/*wgsl*/`
@vertex fn vs_pant(@builtin(vertex_index) i:u32)->@builtin(position) vec4f{ return vec4f(f32(i32(i&1u)*4-1),f32(i32(i>>1u)*4-1),0.,1.); }
@fragment fn fs_cielo(@builtin(position) px:vec4f)->@location(0) vec4f{ let d=normalize(rayo(px.xy).d); let uv=skyuv(d); let e=1.6/f32(textureDimensions(tSky).x); var c=textureSampleLevel(tSky,sR,uv,0.).rgb; if(d.z<-.02){ c=mix(c,U.fog.rgb*.6,smoothstep(-.02,-.05,d.z)); } let m=dot(d,U.sun.xyz); if(U.sunc.w>.5){ let a=acos(min(m,1.)); c+=U.sunc.rgb*(smoothstep(.0054,.0042,a)*9000.+.9*exp(-a*30.)+.12*exp(-a*6.)); } return vec4f(sale(c),1.); }
`;
var WG_POST=/*wgsl*/`
struct Pose{p:vec4f,q:vec4f};
struct PF{ res:vec4f, dst:vec4f, a:vec4f, b:vec4f, c:vec4f, d:vec4f, e:vec4f, f:vec4f, q0:vec4f, q1:vec4f, qm:vec4f, dp:vec4f, lens:vec4f, osd:vec4f, can:vec4f, can2:vec4f, fan:vec4f, fand:vec4f, can3:vec4f, fle:vec4f, flc:vec4f, hz:vec4f, hr:array<vec4f,17> };
@group(0) @binding(0) var<uniform> F:PF;
@group(0) @binding(1) var sL:sampler;
@group(0) @binding(2) var tA:texture_2d<f32>;
@group(0) @binding(3) var tB:texture_2d<f32>;
@group(0) @binding(4) var tO:texture_2d<f32>;
@group(0) @binding(5) var tZ:texture_depth_multisampled_2d;
@group(0) @binding(6) var<storage,read_write> X:array<f32,8>;
@group(0) @binding(7) var<storage,read> XR:array<f32,8>;
@group(0) @binding(8) var tC:texture_2d<f32>;
@vertex fn vs(@builtin(vertex_index) i:u32)->@builtin(position) vec4f{ return vec4f(f32(i32(i&1u)*4-1),f32(i32(i>>1u)*4-1),0.,1.); }
fn des(c:vec3f)->vec3f{ return c/max(1.-max(c.r,max(c.g,c.b)),.0015); }
fn rot(q:vec4f,v:vec3f)->vec3f{ let t=2.*cross(q.xyz,v); return v+q.w*t+cross(q.xyz,t); }
const LK=.297;
fn dirc(uv:vec2f)->vec3f{ let a=(uv*2.-1.)*F.lens.xy; let t=length(a); let th=atan(t)/LK; return vec3f(a*select(1./LK,sin(th)/t,t>1e-5),cos(th)); }
fn proy(v:vec3f)->vec2f{ let rho=length(v.xy); let k=tan(LK*atan2(rho,v.z))/max(rho,1e-7); let a=v.xy*k/F.lens.xy; return a*.5+.5; }
// ---- desenfoque de movimiento durante la exposición: giro y avance reales, con la profundidad de cada píxel
@fragment fn fs_mov(@builtin(position) px:vec4f)->@location(0) vec4f{ let uv=px.xy*F.res.zw; let c0=textureSampleLevel(tA,sL,uv,0.).rgb; let z=textureLoad(tZ,vec2i(px.xy),0); let r=F.lens.z/max(z,1e-5); let d=dirc(uv); let v=d*min(r,3000.); 
  var dp=F.dp.xyz; if(distance(v,F.fan.xyz)<F.fan.w){ dp-=F.fand.xyz; } // el fantasma se mueve por su cuenta
  let a=proy(rot(F.q0,v-dp*-.5)); let b=proy(rot(F.q1,v-dp*.5)); var m=(b-a); let l=length(m*F.res.xy); if(l<.6){ return vec4f(c0,1.); } let mx=F.a.w; if(l>mx){ m*=mx/l; } let n=i32(clamp(l*.85,4.,F.b.w)); let j=fract(52.9829189*fract(.06711056*px.x+.00583715*px.y+F.a.x*.123)); var s=vec3f(0.); for(var i=0;i<n;i++){ let t=(f32(i)+j)/f32(n)-.5; s+=des(textureSampleLevel(tA,sL,uv+m*t,0.).rgb); } s/=f32(n); return vec4f(s/(1.+max(s.r,max(s.g,s.b))),1.); }
@fragment fn fs_baja(@builtin(position) px:vec4f)->@location(0) vec4f{ let e=1./vec2f(textureDimensions(tA)); let uv=px.xy*2.*e; var c=vec3f(0.); let k=F.d.x>.5; for(var y=-1;y<=1;y++){ for(var x=-1;x<=1;x++){ let q=textureSampleLevel(tA,sL,uv+vec2f(f32(x),f32(y))*e*1.35,0.).rgb; let w=select(1.,2.,x==0)*select(1.,2.,y==0)/16.; c+=select(q,min(des(q),vec3f(60.)),k)*w; } } return vec4f(c,1.); }
@fragment fn fs_sube(@builtin(position) px:vec4f)->@location(0) vec4f{ let e=1./vec2f(textureDimensions(tA)); let uv=px.xy/vec2f(textureDimensions(tB)); var c=vec3f(0.); for(var y=-1;y<=1;y++){ for(var x=-1;x<=1;x++){ let w=select(1.,2.,x==0)*select(1.,2.,y==0)/16.; c+=textureSampleLevel(tA,sL,uv+vec2f(f32(x),f32(y))*e*1.1,0.).rgb*w; } } return vec4f(mix(textureSampleLevel(tB,sL,uv,0.).rgb,c,.62),1.); }
@fragment fn fs_copia(@builtin(position) px:vec4f)->@location(0) vec4f{ return textureSampleLevel(tA,sL,px.xy/F.dst.xy,0.); }
// ---- exposición automática ponderada al centro, como la de una cámara FPV
// exposición automática: busca la que deja el nivel medio de la imagen ya procesada en F.e.x, que es lo que hace la cámara real (medido en un DVR)
@compute @workgroup_size(1) fn cs_expo(){ var L:array<f32,432>; let x0=X[0]; let ini=F.e.w>.5||!(x0>0.); var me=0.;
  for(var i=0u;i<432u;i++){ let uv=(vec2f(f32(i%24u),f32(i/24u))+.5)/vec2f(24.,18.); let c=min(textureSampleLevel(tA,sL,uv,0.).rgb/max(x0,1e-6),vec3f(1e4)); L[i]=dot(c,vec3f(.25,.65,.10))*caida(length(angulo(uv))); me+=L[i]/432.; }
  var e=select(x0,.2/max(me,1e-6),ini); for(var k=0;k<6;k++){ var m=0.; for(var i=0u;i<432u;i++){ m+=srgb(curva(vec3f((L[i]+F.fand.w*me)*e*F.b.y))).x; } e*=pow(F.e.x/max(m/432.,.004),2.); }
  X[0]=select(x0*pow(e/max(x0,1e-6),F.e.y),e,ini); X[1]=me; }
// ---- procesado de la cámara y del enlace HDZero
// curva de tono y=x(ax+b)/(x(cx+d)+e)
// tono: la curva se aplica al canal mayor y los otros dos lo siguen en proporción, como se ve en su DVR y en las fotos (el naranja a pleno sol no palidece);
// lo que está muy por encima del blanco sí se quema canal a canal
fn tono(c:vec3f)->vec3f{ let m=max(max(c.r,max(c.g,c.b)),1e-5); return mix(curva(c),c*(curva(vec3f(m)).x/m),.92*(1.-smoothstep(1.,3.5,m))); }
fn curva(x:vec3f)->vec3f{  let y=max(x,vec3f(0.)); return clamp((y*(F.b.x*y+F.qm.x))/(y*(F.qm.y*y+F.qm.z)+F.qm.w),vec3f(0.),vec3f(1.)); }
// ángulo de cada punto de la imagen respecto al eje de la lente, y luz que llega a él
fn angulo(q:vec2f)->vec2f{ let a=vec2f((q.x*2.-1.)*F.lens.x,(1.-q.y*2.)*F.lens.y); let t=length(a); return a*select(1./LK,atan(t)/(LK*t),t>1e-5); }
fn caida(r:f32)->f32{ return pow(max(cos(r*.82),0.),F.d.y)*(1.-smoothstep(F.d.z-.075,F.d.z+.02,r/1.4137)*F.d.w); }
fn srgb(x:vec3f)->vec3f{ return select(1.055*pow(max(x,vec3f(0.)),vec3f(1./2.4))-.055,x*12.92,x<vec3f(.0031308)); }
fn cub(uv:vec2f)->vec3f{ let R=F.res.xy; let p=uv*R-.5; let i=floor(p);let f=p-i; let w0=f*(-.5+f*(1.-.5*f)); let w1=1.+f*f*(-2.5+1.5*f); let w2=f*(.5+f*(2.-1.5*f)); let w3=f*f*(-.5+.5*f); let w12=w1+w2; let t0=(i-.5)/R; let t3=(i+2.5)/R; let t12=(i+.5+w2/w12)/R; var c=textureSampleLevel(tA,sL,vec2f(t12.x,t0.y),0.).rgb*(w12.x*w0.y)+textureSampleLevel(tA,sL,vec2f(t0.x,t12.y),0.).rgb*(w0.x*w12.y)+textureSampleLevel(tA,sL,t12,0.).rgb*(w12.x*w12.y)+textureSampleLevel(tA,sL,vec2f(t3.x,t12.y),0.).rgb*(w3.x*w12.y)+textureSampleLevel(tA,sL,vec2f(t12.x,t3.y),0.).rgb*(w12.x*w3.y); let w=w12.x*w0.y+w0.x*w12.y+w12.x*w12.y+w3.x*w12.y+w12.x*w3.y; return clamp(c/w,vec3f(0.),vec3f(.9995)); }
fn h3(p:vec3u)->vec3f{ var v=p*1664525u+1013904223u; v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y; v=v^(v>>vec3u(16u)); v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y; return vec3f(v&vec3u(0xffffffu))/16777216.; }
// ---- errores del enlace HDZero (ver enlace.js): bloques de 8 × 8 puntos de una imagen de 720 × 540; el color va a la mitad de columnas. F.hr = parte de los bloques que
// llega mal en cada fila; F.hz = (activo, semilla, grano). Qué coeficiente se rompe sale de estas listas (8·vertical+horizontal) y cuánto, de la caída medida en el DVR
const HZY=array<u32,32>(0,0,0,0,0,0,1,1,1,2,2,2,3,3,3,8,8,8,9,9,9,10,10,10,12,12,16,16,16,17,19,26);
const HZC=array<u32,16>(0,0,0,0,0,1,1,2,2,3,8,8,9,9,16,16);
fn dcos(k:u32,x:f32)->f32{ return select(.5*cos((2.*x+1.)*f32(k)*.19634954),.35355339,k==0u); }
fn roto(b:vec3u,u:vec2f,luz:bool)->f32{ var s=0.; for(var k=0u;k<5u;k++){ let r=h3(vec3u(b.x+k*131u,b.y+k*977u,b.z)); let q=h3(vec3u(b.y+17u,b.x+k*53u,b.z+3u)); if(k>0u&&r.x>.5){ break; } let n=select(HZC[u32(r.y*15.999)],HZY[u32(r.y*31.999)],luz);
  let e=-log(max(r.z,.002)); let A=select(min(40.+58.*e*(1.+.3*e),600.),70.+90.*e*(1.+.12*e),luz); s+=select(-A,A,q.x>.5)*dcos(n>>3u,u.y)*dcos(n&7u,u.x); } return s/255.; }
fn enlace(q:vec2f,c:vec3f)->vec3f{ let p=q*vec2f(720.,540.); let b=min(vec2u(p*.125),vec2u(89u,67u)); let f=F.hr[b.y>>2u][b.y&3u]; if(f<=0.){ return c; } let sm=u32(F.hz.y); let u=p-vec2f(b)*8.-.5; let bc=vec2u(b.x>>1u,b.y); let uc=vec2f((p.x-f32(bc.x)*16.)*.5-.5,u.y);
  let ry=h3(vec3u(b,sm+11u)).x; let rc=h3(vec3u(bc+vec2u(500u,0u),sm+23u)); var o=c; if(ry<f){ o+=vec3f(roto(vec3u(b,sm+31u),u,true)); } if(rc.x<f){ let v=roto(vec3u(bc,sm+47u),uc,false); o+=vec3f(1.403,-.714,0.)*v; } if(rc.y<f){ let v=roto(vec3u(bc,sm+59u),uc,false); o+=vec3f(0.,-.344,1.773)*v; } return clamp(o,vec3f(0.),vec3f(1.)); }
fn osdc(px:vec2f,c:vec3f)->vec3f{ if(F.osd.x<1.){ return c; } let q=(px-F.osd.zw)/F.osd.xy; if(any(q<vec2f(0.))||any(q>vec2f(1.))){ return c; } let o=textureSampleLevel(tO,sL,q,0.); return mix(c,o.rgb,o.a); }
// arco delantero del canopy del STB5 visto por el gran angular, desenfocado, como en el DVR: una banda con el campo a los dos lados.
// can2=(inclinación media,-,borde,ancho) en radianes; can3 = luz de la cara de dentro y del canto, a la izquierda y a la derecha
fn aro(a:vec2f)->vec2f{ let t=length(a); let s=-a.y/max(t,1e-4); let q=smoothstep(-.25,.25,a.x); let g=max(vec2f(0.),vec2f(s)-vec2f(.70,.88)); let z=mix(-.1235+.869*s-2.3*g.x*g.x,-.110+.900*s-8.*g.y*g.y,q); let d=(t-atan2(1.,z))/F.can2.w+.5; let e=F.can2.z/F.can2.w; let m=smoothstep(-e,e,d)*(1.-smoothstep(1.-e,1.+e,d));
  let L=mix(F.can3.xy,F.can3.zw,q); let c=smoothstep(.40,.86,d+.05*sin(a.x*7.)); return vec2f(m,mix(L.x,L.y,c)*(1.+.10*sin(d*17.+a.x*2.)+.07*sin(a.x*11.+d*5.))); }
// flecha hacia el hueco siguiente cuando no se ve: dos galones en el borde de la imagen
fn galon(q:vec2f,x:f32)->f32{ let p=vec2f(q.x-x,abs(q.y)); let b=vec2f(-.026,.036); return distance(p,b*clamp(dot(p,b)/dot(b,b),0.,1.)); }
fn flecha(px:vec2f,c:vec3f)->vec3f{ if(F.fle.w<=0.){ return c; } let p=(px-F.dst.zw-F.fle.xy*F.dst.xy)/F.dst.y; if(dot(p,p)>.0081){ return c; } let k=cos(F.fle.z); let s=sin(F.fle.z); let q=vec2f(p.x*k+p.y*s,p.y*k-p.x*s); let u=F.flc.w; let d=min(galon(q,.030+u),galon(q,-.004+u)); let e=1.2/F.dst.y;
  return mix(mix(c,vec3f(0.),.45*F.fle.w*(1.-smoothstep(.006,.017,d))),F.flc.rgb,F.fle.w*(1.-smoothstep(.0068-e,.0068+e,d))); }
@fragment fn fs_final(@builtin(position) px:vec4f)->@location(0) vec4f{
  let q=(px.xy-F.dst.zw)/F.dst.xy; if(any(q<vec2f(0.))||any(q>vec2f(1.))){ return vec4f(osdc(px.xy,vec3f(0.)),1.); }
  let a=angulo(q); let th=length(a)/1.4137; let r2=th*th; let ca=F.c.x*r2; var c:vec3f; let ctr=vec2f(.5);
  if(ca>.00002){ c=vec3f(des(cub(ctr+(q-ctr)*(1.+ca))).r,des(cub(q)).g,des(cub(ctr+(q-ctr)*(1.-ca))).b); } else { c=des(cub(q)); }
  let e=F.res.zw; let sh=F.c.y; // realce de bordes propio de estas cámaras
  { let k=1.15; let b=(des(textureSampleLevel(tA,sL,q+vec2f(e.x*k,0.),0.).rgb)+des(textureSampleLevel(tA,sL,q-vec2f(e.x*k,0.),0.).rgb)+des(textureSampleLevel(tA,sL,q+vec2f(0.,e.y*k),0.).rgb)+des(textureSampleLevel(tA,sL,q-vec2f(0.,e.y*k),0.).rgb))*.25; let lc=dot(c,vec3f(.3,.6,.1)); let lb=dot(b,vec3f(.3,.6,.1)); let s=mix(sh,-.55,smoothstep(.55,1.05,th)*F.c.z); let g=clamp((lc-lb)/(max(lc,lb)+.05),-.35,.35)*s*2.; c=max(c+(c-b)*max(-1.,min(s,0.))+c*max(g,0.)*step(0.,s)+c*min(g,0.)*step(0.,s),vec3f(0.)); }
  c+=(textureSampleLevel(tB,sL,q,0.).rgb-c)*F.c.w; 
  if(F.can.w>0.&&a.y<.1){ let k=aro(a); c=mix(c,F.can.rgb*(k.y*XR[0]),k.x*F.can.w); }
  // caída de luz de la lente y borde del círculo de imagen en las esquinas
  c*=caida(length(a));
  // velo: parte de toda la luz que entra se reparte por el sensor y levanta las sombras (en el DVR los árboles nunca bajan a negro)
  c+=vec3f(F.fand.w*XR[0]*XR[1]*min(1.,2.*caida(length(a))));
  // la cámara aviva los rojos y naranjas (en el DVR, la tela naranja sale más clara que la blanca); los colores apagados no cambian
  c.r*=1.+F.lens.w*smoothstep(.45,.85,(c.r-max(c.g,c.b))/max(c.r,1e-4));
  c=tono(c*F.b.y); let l=dot(c,vec3f(.299,.587,.114)); c=mix(vec3f(l),c,F.b.z); c=srgb(c); c=c*F.f.x+F.f.yzw; 
  let vz=vec2u(q*F.a.yz); let n=h3(vec3u(vz,u32(F.a.x))); let lum=clamp(dot(c,vec3f(.33)),0.,1.); let ns=F.dp.w+F.hz.z; c+=((n.x+n.y-1.)*ns*(1.15-lum)+(n-.5)*ns*.55)*vec3f(1.); 
  if(F.hz.x>0.){ c=enlace(q,c); }
  c=osdc(px.xy,flecha(px.xy,c));
  c+=(h3(vec3u(vec2u(px.xy),7u+u32(F.a.x))).x-.5)/255.; return vec4f(c,1.); }
`;
var WG_CARGA=/*wgsl*/`
@group(0) @binding(0) var s:sampler;
@group(0) @binding(1) var a:texture_2d<f32>;
@group(0) @binding(2) var b:texture_2d<f32>;
@group(0) @binding(3) var c:texture_2d<f32>;
struct K{k:vec4f,t:vec4f}; @group(0) @binding(4) var<uniform> P:K;
@vertex fn vs(@builtin(vertex_index) i:u32)->@builtin(position) vec4f{ return vec4f(f32(i32(i&1u)*4-1),f32(i32(i>>1u)*4-1),0.,1.); }
@fragment fn fs_mip(@builtin(position) p:vec4f)->@location(0) vec4f{ return textureSampleLevel(a,s,p.xy*2./vec2f(textureDimensions(a)),0.); }
@fragment fn fs_cielo(@builtin(position) p:vec4f)->@location(0) vec4f{ let uv=p.xy*P.k.yz; let e=textureLoad(a,vec2i(p.xy),0).rgb; let e2=e*e; let L=P.k.x*e2/max(1.-e2,vec3f(.004)); let al=textureLoad(b,vec2i(p.xy),0).r; let d=vec2f(textureDimensions(c)); let q=uv*d-.5; let i=floor(q);let f=q-i; var o=vec3f(0.); for(var y=0;y<2;y++){for(var x=0;x<2;x++){ var t=vec2i(i)+vec2i(x,y); t.x=(t.x+i32(d.x))%i32(d.x); t.y=clamp(t.y,0,i32(d.y)-1); o+=textureLoad(c,t,0).rgb*select(1.-f.x,f.x,x==1)*select(1.-f.y,f.y,y==1); }} return vec4f((o*(1.-al)+L)*P.t.rgb,1.); }
@fragment fn fs_junta(@builtin(position) p:vec4f)->@location(0) vec4f{ return vec4f(textureLoad(a,vec2i(p.xy),0).rgb,textureLoad(b,vec2i(p.xy),0).r); }
`;
// ---- horneado de la luz ambiente: por cada dirección, qué parte del cielo ve cada punto
var WG_HORNO=/*wgsl*/`
struct H{ m:mat4x4f, d:vec4f, L:vec4f, o:vec4f, s:vec4f, n:vec4u, sun:vec4f, sunc:vec4f, amb:vec4f, sh:mat4x4f, gt:vec4f };
@group(0) @binding(0) var<uniform> P:H;
@group(0) @binding(1) var<storage,read_write> A:array<vec4f>;
@group(0) @binding(2) var tD:texture_depth_2d;
@group(0) @binding(3) var sS:sampler_comparison;
@group(0) @binding(4) var oR:texture_storage_3d<rgba16float,write>;
@group(0) @binding(5) var oG:texture_storage_3d<rgba16float,write>;
@group(0) @binding(6) var oB:texture_storage_3d<rgba16float,write>;
fn pos(g:vec3u)->vec3f{ return P.o.xyz+(vec3f(g)+.5)*P.s.xyz; }
@compute @workgroup_size(8,8,4) fn cs_acum(@builtin(global_invocation_id) g:vec3u){ if(any(g>=P.n.xyz)){ return; } let i=(g.x+P.n.x*(g.y+P.n.y*g.z))*3u; let w=pos(g); let c=(P.m*vec4f(w+P.d.xyz*.30,1.)).xyz; let e=1.2/f32(textureDimensions(tD).x); let v=.25*(textureSampleCompareLevel(tD,sS,c.xy+vec2f(e,e),c.z)+textureSampleCompareLevel(tD,sS,c.xy+vec2f(-e,e),c.z)+textureSampleCompareLevel(tD,sS,c.xy+vec2f(e,-e),c.z)+textureSampleCompareLevel(tD,sS,c.xy-vec2f(e,e),c.z)); let L=mix(P.amb.rgb*P.L.w,P.L.rgb,v); let b=vec4f(1.,P.d.xyz)*P.d.w; A[i]+=b*L.r; A[i+1u]+=b*L.g; A[i+2u]+=b*L.b; }
// rebote del suelo: lo que llega de abajo, según esté al sol o a la sombra
@compute @workgroup_size(8,8,4) fn cs_suelo(@builtin(global_invocation_id) g:vec3u){ if(any(g>=P.n.xyz)){ return; } let i=(g.x+P.n.x*(g.y+P.n.y*g.z))*3u; let w=pos(g); for(var k=0;k<20;k++){ let z=-(f32(k)+.5)/20.; let a=f32(k)*2.39996; let r=sqrt(1.-z*z); let d=vec3f(r*cos(a),r*sin(a),z); let t=min(w.z/-z,60.); let p=w+d*t; let c=(P.sh*vec4f(p.xy,.05,1.)).xyz; var s=1.; if(all(c.xy>vec2f(0.))&&all(c.xy<vec2f(1.))){ s=textureSampleCompareLevel(tD,sS,c.xy,c.z-.002); } let gi=vec3u(clamp((p-P.o.xyz)/P.s.xyz,vec3f(0.),vec3f(P.n.xyz-1u))); let j=(gi.x+P.n.x*(gi.y+P.n.y*0u))*3u; let sk=vec3f(A[j].x,A[j+1u].x,A[j+2u].x)*2.; let L=P.gt.rgb*(P.sunc.rgb*max(P.sun.z,0.)*s/PI+min(sk,P.amb.rgb*2.)); let b=vec4f(1.,d)*(.5/20.); A[i]+=b*L.r; A[i+1u]+=b*L.g; A[i+2u]+=b*L.b; } }
const PI=3.14159265;
@compute @workgroup_size(8,8,4) fn cs_fin(@builtin(global_invocation_id) g:vec3u){ if(any(g>=P.n.xyz)){ return; } let i=(g.x+P.n.x*(g.y+P.n.y*g.z))*3u; textureStore(oR,g,A[i]); textureStore(oG,g,A[i+1u]); textureStore(oB,g,A[i+2u]); }
`;
