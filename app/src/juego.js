// Juego: une el núcleo (Betaflight + física), los gráficos, la emisora, el sonido y la carrera
'use strict';
const VERSION='3.7',VERSION_RED='3.7';   // la segunda, la que se compara en las salas: solo cambia si ya no se compite en igualdad (en la 3.7, las telas)
const CIELOS={
  inv:{n:'Invierno despejado',d:'Tarde de julio, sol a 28° y álamos sin hoja',rho:1.138,temp:14,est:'invierno',expo:.004,verdor:-.10},
  ver:{n:'Verano',d:'Media tarde de enero, sol a 46° y álamos con hoja',rho:1.074,temp:31,est:'verano',expo:.002,verdor:.12},
  nub:{n:'Nublado',d:'Luz plana de día cubierto, sin sombras',rho:1.126,temp:17,est:'invierno',expo:.010,verdor:-.03},
  ata:{n:'Atardecer',d:'Última luz, sol a 4,5° y contraluz',rho:1.099,temp:24,est:'verano',expo:.012,verdor:0}};
const VIENTOS=[['Calma',0,0],['Brisa',1.4,.7],['Moderado',3.6,1.7],['Fuerte',6.5,3.2]];
// Escalones de la calidad automática: [resolución interna respecto a 1440x1080, dibujo ligero, líneas como mucho de la imagen final]. Los cuatro primeros solo bajan la
// resolución; los demás son para gráficas flojas y además simplifican el dibujo (ver Motor3D.ligero)
const ESCALONES=[[1,0,1600],[.9,0,1600],[.8,0,1600],[.7,0,1600],[.7,1,1080],[.6,1,1080],[.5,1,900],[.5,2,900],[.42,2,720]];
const FIJOS={alta:[1.2,0,1600],media:[1,0,1600],baja:[.75,0,1600],camara:[.6667,0,1600],ligera:[.5,1,900]};   // los que se eligen a mano en «Ajustes»
const LECTURA=.0138;                                   // lo que tarda el sensor en leer las 720 filas
const PUESTO=[-13,4.5,1.7];                             // donde se ponen los pilotos, junto a la zona de boxes
const FOTOS=[[-10.5,-2.6,.02],[1,-2.5,.10],[15.5,-13,2.2],[3,-17.5,1.2]];   // sitios para la foto del menú: x, y, hacia dónde mira la cámara
// copia para los compañeros (build.py --equipo): sin nombre puesto, y el que escriba cada uno sale también en el OSD
const EQUIPO=typeof window!=='undefined'&&window.EDICION==='equipo';
const nombreOSD=s=>s.normalize('NFD').replace(/[^\x20-\x7e]/g,'').trim().slice(0,16);
// en la copia para otros pilotos, el nombre del OSD es el suyo y los interruptores son los que eligen en «Emisora» (armar en AUX1, estabilizado en AUX4 y tortuga en AUX5), no los del dron de delaCasa
const deOtroPiloto=n=>[`set craft_name = ${nombreOSD(n)||'PIRQUE GP'}`,'aux 0 0 0 1700 2100 0 0','aux 1 1 3 900 1300 0 0','aux 2 35 4 1700 2100 0 0',...Array.from({length:17},(_,i)=>`aux ${i+3} 0 0 900 900 0 0`)];
const BASE={piloto:EQUIPO?'':'delaCasa',dron:'STB5',masa:{},pala:{FOX:'gf3020',STB5:'yuki5129',TT:'gf3020',TTHD:'hq35253'},cam:{},pista:'gp2',vueltas:3,cielo:'inv',viento:1,escala:REAL,v:2,fantasma:'mejor',
  vol:.6,oido:'bordo',voz:true,isp:'hdzero',enlace:false,osd:true,marcador:true,canopy:true,encuadre:'alto',calidad:'auto',guia:'completa',nombres:true,sala:'',cesped:'pirque',bateria:'real',danos:true,latencia:0,retrasoRC:0,diario:!EQUIPO,emisora:{},cambios:{FOX:{},STB5:{},TT:{},TTHD:{}},cli:{},tasasTodos:EQUIPO,vistoRates:false,pistas:[]};
const copia=o=>JSON.parse(JSON.stringify(o));

class Juego{
  constructor(){
    this.cfg=copia(BASE); try{
      const g=JSON.parse(localStorage.getItem('pirque.cfg')||'null'); if(g&&!(g.v>=2)) delete g.escala;   // la primera versión traía de serie las puertas de Velocidrone
      if(g) for(const k in BASE) if(g[k]!==undefined&&typeof g[k]===typeof BASE[k]) this.cfg[k]=typeof BASE[k]==='object'&&!Array.isArray(BASE[k])?Object.assign(copia(BASE[k]),g[k]):g[k];
    }catch(e){}
    this.estado='carga'; this.oye={}; this.poses=new Float32Array(136); this.fr=[]; this.nc=0; this.av=[]; this.nR=0; this.sala=new Sala(this); this.clis=new Map();
  }
  guarda(){ try{ localStorage.setItem('pirque.cfg',JSON.stringify(this.cfg)); }catch(e){} }
  on(k,f){ (this.oye[k]=this.oye[k]||[]).push(f); }
  emite(k,...a){ (this.oye[k]||[]).forEach(f=>f(...a)); }

  // ---------------------------------------------------------------- arranque
  async arranca(pk,fab,canvas,prog,opMotor){
    this.pk=pk; this.cv=canvas; prog(.02,'Preparando la tarjeta gráfica');
    this.M=new Motor3D(); await this.M.init(canvas,pk,opMotor||{}); prog(.30,'Cargando Betaflight 2026.6.2');
    this.N=await Nucleo.crea(fab,pk.get('sim.wasm')); this.sitio=pk.json('sitio.json'); this.osd=new OSD(); await this.osd.carga(pk);
    this.mod=new Modelos(pk,this.M); this.M.dv=this.mod.dv.slice();
    this.marcas=new Marcas(); await this.marcas.abre(); this.diario=new Diario(this); if(!EQUIPO) await this.diario.abre(); this.son=new Sonido(); this.son.vol=this.cfg.vol; this.em=new Emisora(this.cfg.emisora); this.em.propios=EQUIPO; this.em.arranca();
    prog(.36,'Calculando la luz de Pirque'); await this.escena(p=>prog(.36+.5*p,'Calculando la luz de Pirque'));
    prog(.88,'Arrancando la controladora'); await this.prepara(); prog(.95,'Ajustando la imagen a tu gráfica'); await this.tantea(); prog(1,'');
    addEventListener('visibilitychange',()=>{ if(document.hidden&&this.estado==='vuelo') this.pausa(); });
    this.estado='menu'; this.emite('estado'); this.tA=performance.now(); this.fallos=0; this._raf=t=>{ requestAnimationFrame(this._raf); try{ this.marco(t); }catch(e){ if(this.fallos++<5) console.error('fotograma',e&&e.stack||e); } };   // un fotograma que falle no para el simulador
     if(!this.manual) requestAnimationFrame(this._raf);
  }
  // las pistas hechas a medida del lugar (real) no cambian de tamaño: siempre van con las puertas de Pirque
  get escala(){ return this.pistaDe(this.cfg.pista).real?REAL:this.cfg.escala; }
  pistaDe(id){ return this.todas().find(t=>t.id===id)||this.todas()[0]; }
  todas(){ return this.pk.json('pistas.json').concat(this.cfg.pistas); }
  // cielo, estación y pista: lo que obliga a recalcular sombras y luz ambiente
  async escena(prog){
    const c=this.cfg,C=CIELOS[c.cielo],k=[c.cielo,c.pista,this.escala,JSON.stringify(this.cfg.pistas.find(t=>t.id===c.pista)||0)].join('|'); if(k===this.kEsc) return; const M=this.M; this.ocupado=true;
    const T=this.pistaDe(c.pista); c.pista=T.id; this.T=T;
    if(this.cielo!==c.cielo){ if(M.estacion!==C.est){ M.estacion=C.est; M._arboles(); M._impT(); } await M.cielo(c.cielo); this.cielo=c.cielo; }
    this.P=construyePista(T,{escala:this.escala}); M.pista(this.P.malla); const pr=T.objetos.find(o=>o.k==='parrilla'); M.mat=pr?[pr.x,pr.y,pr.yaw]:null; this.salida=pr?[pr.x,pr.y,.045,pr.yaw]:[T.puertas[0].x-9*Math.cos(T.puertas[0].yaw),T.puertas[0].y-9*Math.sin(T.puertas[0].yaw),.03,T.puertas[0].yaw];
    this.foto=null; this._guia(); await M.hornea(prog); this.kEsc=k; this.kNuc=null; this.carrera=new Carrera(this.P.puertas,c.vueltas); this.ocupado=false;
  }

  // guía: la trazada es la del piloto automático (la de nivel medio) y, en las pistas que no la tienen, una curva por el centro de los pasos
  _guia(){ const L=TRAZADA_DE(this,'m'),b=this.mod.dv.length; this.guia=this.guia||new Guia(this.M); const v=this.guia.monta(this.P.puertas,L,this.salida,b); this.M.dv.length=b; this.M.dv.push(...v); }

  // ---------------------------------------------------------------- configuración del dron
  get D(){ return DRONES[this.cfg.dron]; }
  get cam(){ const v=this.cfg.cam[this.cfg.dron]; return v===undefined?this.D.cam:v; }
  get pala(){ const p=this.cfg.pala[this.cfg.dron]; return this.D.palas.includes(p)?p:this.D.palas[0]; }
  // Con qué arranca cada dron: lo que haya pegado el piloto, traducido a este Betaflight; si no, lo de serie, que es la configuración de delaCasa o, en la copia para compañeros,
  // lo que Betaflight trae de fábrica. El piloto automático de la copia (patron) vuela con la de delaCasa, que es con la que están hechas sus trazadas
  cliDe(d=this.cfg.dron){
    const T=!this.patron&&this.cfg.cli[d]||'',k=d+!!this.patron,c=this.clis.get(k); if(c&&c.T===T) return c.r; const p=DRONES[d].p,o=new TextDecoder().decode(this.pk.get(`cli/${DRONES[d].cli}.txt`)),L=o.split(/\r?\n/);
    const serie=EQUIPO&&!this.patron?deFabrica(o):cliDeDron(o,p); let r={cli:serie};
    if(T){ const q=leeCLI(T,{fijas:cliFijas(o,p),sinAux:EQUIPO,osd:L.filter(l=>/^set osd_\w+_pos\b/.test(l)),base:serie.split('\n').filter(l=>!/^\s*(?:save|defaults.*|batch.*|#.*)?\s*$/.test(l))}); r=q.mal?{cli:serie,mal:q.mal}:q; }
    this.clis.set(k,{T,r}); return r;
  }
  cliBase(d){ return this.cliDe(d).cli; }
  // cambios hechos en los menús, como órdenes de CLI: {'p2':{p_roll:50}, 'r0':{...}, 'g':{...}}
  // los deslizadores se aplican antes que lo cambiado a mano, como en el Configurador
  lineasDe(G){ const s=[],r=[]; for(const q in G||{}) (q.startsWith('simplified_')?s:r).push(`set ${q} = ${G[q]}`); return s.length?[...s,'simplified_tuning apply',...r]:r; }
  ordenes(d=this.cfg.dron){
    const X=!this.patron&&this.cfg.cambios[d]||{},o=this.lineasDe(X.g); let np,nr; const m=this.cliBase(d).matchAll(/^\s*(profile|rateprofile)\s+(\d)/gm); for(const x of m) x[1]==='profile'?np=x[2]:nr=x[2];
    for(const k in X) if(k!=='g'&&Object.keys(X[k]).length){ o.push(`${k[0]==='p'?'profile':'rateprofile'} ${k.slice(1)}`,...this.lineasDe(X[k])); }
    if(X.perfil!==undefined) np=X.perfil; o.push(`profile ${np||0}`,`rateprofile ${nr||0}`); return o;
  }
  cambia(d,g,k,v){ const X=this.cfg.cambios[d]=this.cfg.cambios[d]||{}; (X[g]=X[g]||{})[k]=v; this.kNuc=null; this.guarda(); }
  // parámetro que se puede tocar con la simulación en marcha
  par2(k,v){ this.N.par(k,v); this.kNuc=null; }
  get masa(){ return (this.cfg.masa||{})[this.cfg.dron]||Math.round(this.D.p.mass*1000); }
  // con otro peso, las inercias cambian en la misma proporción
  parametros(){ const c=this.cfg,V=VIENTOS[c.viento]||VIENTOS[1],C=CIELOS[c.cielo]; const a=-.9,D=this.D.p,r=this.masa/Math.round(D.mass*1000); return {...D,mass:D.mass*r,ixx:D.ixx*r,iyy:D.iyy*r,izz:D.izz*r,...PALAS[this.pala].p,rho:C.rho,b_tamb:C.temp,wind_x:V[1]*Math.cos(a),wind_y:V[1]*Math.sin(a),gust:V[2],damage:c.danos?1:0,rc_delay_ms:c.retrasoRC}; }
  async prepara(){
    const c=this.cfg,p=this.parametros(),ex=this.ordenes(); if(EQUIPO) ex.push(...deOtroPiloto(c.piloto)); else if(!c.cli[c.dron]&&window.NOMBRE_OSD&&NOMBRE_OSD[c.dron]) ex.push('set craft_name = '+NOMBRE_OSD[c.dron]); const k=JSON.stringify([c.dron,p,ex,this.cliBase(),this.kEsc]); if(k===this.kNuc) return this.N.err; this.ocupado=true;
    try{ await this.N.prepara({p,cli:this.cliBase(),extra:ex,cols:this.sitio.col.concat(this.P.col),sale:this.salida,semilla:7}); this.kNuc=k; } finally{ this.ocupado=false; }
    this.osd.vacia(); this.anima=null; this.emite('nucleo'); return this.N.err;
  }

  // ---------------------------------------------------------------- vuelo
  async vuela(op={}){
    await this.vuelve; if(this.ocupado) return; await this.escena(); this.patron=EQUIPO&&!!op.auto; await this.prepara(); if(!op.sinSonido) this.son.arranca().then(()=>this.son.volumen(this.cfg.vol)).catch(()=>{}); this.auto=op.auto?new Piloto(this,op.auto):null; await this.cargaFantasma(); this._empieza(); this.estado='vuelo'; this.emite('estado');
  }
  // en una carrera en línea no se vuelve a la salida, sino a la última puerta; y en una sala cada uno sale de su sitio
  reinicia(){ if(!this.sala.vuelve()) this._empieza(); }
  _empieza(){
    this._ajusta(); this.nR++; this.enSala=this.sala.corriendo&&!this.sala.mio.fin;
    this.N.reinicia(this.sala.lugar()||this.salida,1); this.carrera=new Carrera(this.P.puertas,this.cfg.vueltas); this.tR=this.N.t; this.libre=false; this.tw=null; this.pa=null; this.rastro=null; this.limpia=true; this.hist=[]; this.maxV=0; this.choques=0; this.roces=0; this.tG=this.tT=-9; this.vG=this.vT=0; this.gol=this.te=this.bol=null; this.tCaido=0; this.dif=null; this.result=null; if(this.auto) this.auto.reinicia(); this.diario.nuevo(); this.emite('reinicio');
  }
  // recoloca en la última puerta: sirve para practicar; esa carrera ya no cuenta para el ranking
  enPuerta(g){ return g.inc?[g.x,g.y,g.z+.9]:enMarco([g.x,g.y,g.z],g,0,Math.min(1.2,g.ih*.5),-.4); }
  recoloca(){
    const C=this.carrera,n=this.P.puertas.length; if(this.sala.vuelve()) return; if(C.t0===null) return this.reinicia(); const g=this.P.puertas[(C.sig-1+n)%n],p=this.enPuerta(g); this.nR++; this.N.M._sim_move(p[0],p[1],p[2],g.yaw,0); this.limpia=false; this.pa=null; this.avTxt={s:'RECOLOCADO: NO PUNTUA',h:performance.now()+2200};
  }
  pausa(){ if(this.estado!=='vuelo') return; this.estado='pausa'; this.son.pon(this.N.estado(),this._dSon(),PUESTO,true); this.emite('estado'); }
  sigue(){ if(this.estado!=='pausa') return; this.tw=null; this.estado='vuelo'; this.emite('estado'); }
  menu(){ this.estado='menu'; this.auto=null; if(this.patron){ this.patron=false; this.vuelve=this.prepara().catch(e=>console.error(e)); } if(this.N.M) this.son.pon(this.N.estado(),this._dSon(),PUESTO,true); this.son.rivales([]); this.emite('estado'); }
  _dSon(){ const p=PALAS[this.pala].p; return {d:p.p_d,polos:this.D.p.m_poles}; }

  // avanza la simulación hasta el instante «hasta» (reloj de la página, ms)
  avanza(hasta){
    const N=this.N; if(this.tw===null||hasta-this.tw>120||hasta<this.tw-50) this.tw=hasta-16.67; const C=this.carrera; let g=0;
    while(this.tw<hasta-.06&&g++<80){
      const n=Math.min(16,Math.max(1,Math.round((hasta-this.tw)/.125))),t1=this.tw+n*.125; let c=this.auto?this.auto.canales(N.estado(),N.t):this.em.en(t1);
      // tras reiniciar, el interruptor de armado se mantiene bajo hasta que el gas está abajo; después manda la emisora
      const t=N.t; if(!this.libre){ const cc=this.cc||(this.cc=new Float32Array(16)); cc.set(c); cc[4]=988; if(t-this.tR>.12&&c[2]<1035){ this.libre=true; } else c=cc; }
      c=this.sala.palancas(c,t1); for(let i=0;i<16;i++) N.rc(i,c[i]); const a=this.pa||N.estado().slice(0,3),ta=t; N.paso(n); this.sala.frena(N,t1); const s=N.estado(),b=[s[0],s[1],s[2]],tb=N.t; this.tw=t1;
      const ev=C.paso(a,b,ta,tb); this.pa=b; if(ev) this.suceso(ev); this._graba(s,tb);
      const v=Math.hypot(s[3],s[4],s[5]); if(v>this.maxV) this.maxV=v; if(s[34]>1.2&&(tb-this.tG>.22||s[34]>1.5*this.vG)){ if(tb-this.tG>.22) this.choques++; this.tG=tb; this.vG=s[34]; this.son.ev('golpe',Math.min(1,s[34]/14)); if(s[34]>4) this.son.ev('pala',Math.min(.8,s[34]/25)); this.emite('choque',s[34],s[35]); }
      if(s[70]>.35&&(tb-this.tT>.22||s[70]>2.5*this.vT)){ if(tb-this.tT>.22){ this.roces++; this.fT=false; } if(s[70]>12&&!this.fT){ this.fT=true; this.roces--; this.choques++; } this.tT=tb; this.vT=s[70]; this.son.ev(s[71]>=100?'malla':'tela',.22+.78*(1-Math.exp(-s[70]/10))); }
      this.diario.toma(c,s,tb); this._sacude(s,tb-ta,tb); if(this.P.lonas.length) this._lonas(s,tb);
    }
    if(this.cfg.bateria==='infinita') N.M._sim_soc(.92);
  }
  // La puerta o la bandera golpeada se cimbrea: mientras el dron aparta un tubo va con él; después oscila suelta a 1,9 Hz (la bandera, a 1,3). La tela tira de
  // ella con el impulso que le ha quitado al dron. Y la hoja que lleva por delante se abre como una cortina y, al soltarse, vuelve: la malla de la puerta, tiesa, enseguida; la bandera, ondeando
  _sacude(s,dt,t){
    let id=Math.round(s[77]),g=this.gol; const tubo=id>=0; if(!tubo&&Math.hypot(s[82],s[83],s[84])>1e-4) id=Math.round(s[85]);
    if(id>=60&&(!g||g.id!==id)){ const b=id<100,o=b?this.T.objetos[id-60]:id>=200?this.P.zonas[id]:this.P.puertas[id-100]; if(o&&(!b||o.k==='bandera')){ const q=b&&this.P.pie[id-60]||[o.x,o.y]; g=this.gol={id,x:q[0],y:q[1],r:b?1.1:o.r||o.w+.45,w:2*Math.PI*(b?1.3:id>=200?1.5:1.9),m:b?.6:id>=200?5:2.5,p:[0,0],v:[0,0],t}; } }
    if(g){ if(tubo&&g.id===id){ const k=1/Math.pow(Math.max(.25,Math.min(1.6,s[81]/2)),1.5),L=g.id<100?.8:.6; for(let q=0;q<2;q++){ const x=Math.max(-L,Math.min(L,s[78+q]*k)); g.v[q]=Math.max(-6,Math.min(6,(x-g.p[q])/Math.max(dt,1e-3)*.5)); g.p[q]=x; } g.t=t; }
      else { const c=g.id===id; for(let q=0;q<2;q++){ if(c) g.v[q]+=s[82+q]/g.m; g.v[q]-=(g.w*g.w*g.p[q]+2.9*g.v[q])*dt; g.p[q]+=g.v[q]*dt; } if(c) g.t=t; } if(t-g.t>3.5) this.gol=null; }
    const c=s[72]>=0?this.P.col[Math.round(s[72])-this.sitio.col.length]:null; if(c&&c[8]){ const f=Math.abs(c[8])-1,n=c[5]<c[6]?0:1,k=3-f-n,sg=Math.sign(c[8]),K=marco3(c[9],c[12]||0),E=[K.n,K.l,K.m],h=c[5+f]; this.te={p:[0,1,2].map(q=>c[2+q]-E[f][q]*sg*h+E[k][q]*s[74]),n:E[n].map(q=>q*-s[76]),f:E[f].map(q=>q*sg),L:2*h,r:Math.min(.75,.34+h*.6),a:Math.min(1.5,Math.atan2(s[73],s[75]+.02)),t,k:f?[5,16]:[3.2,10.5]}; }
  }
  // Las lonas cerradas hacen bolsa por donde empuja el dron: cuánto rebasa el plano la punta de pala que va delante, contando desde el lado por el que llegó
  _lonas(s,t){
    const D=this.D.p,R=PALAS[this.pala].p.p_d/2; for(const q of this.P.lonas){ const d=[s[0]-q.p[0],s[1]-q.p[1],s[2]-q.p[2]],e=v=>d[0]*v[0]+d[1]*v[1]+d[2]*v[2],n=e(q.N),a=e(q.F),b=e(q.G),B=q.b+q.i*Math.max(-q.a,Math.min(q.a,a)); if(Math.abs(n)>1||Math.abs(a)>q.a+.12||b<-q.b-.12||b>B+.12){ q.s=0; continue; }
      const l=q.s||(n>0?1:-1),w=qrot(qinv([s[6],s[7],s[8],s[9]]),q.N),h=D.arm_x*Math.abs(w[0])+D.arm_y*Math.abs(w[1])+R*Math.sqrt(Math.max(0,1-w[2]*w[2]))+.035*Math.abs(w[2])-l*n; if(h>0){ q.s=l; if(h>.012) this.bol={q,l,h,a:Math.max(-q.a+.06,Math.min(q.a-.06,a)),b:Math.max(-q.b+.06,Math.min(B-.06,b)),B,r:Math.hypot(D.arm_x,D.arm_y)+R*.6,t}; } else q.s=0; }
  }
  // para el dibujo: la puerta que se mueve, la tela abierta y la bolsa de la lona
  _golpes(st){ const g=this.gol,c=this.te,t=this.N.t; if(g) st.golpe=[g.x,g.y,0,g.r,g.p[0],g.p[1],0,0]; if(c){ const d=t-c.t; if(d<0||d>1.6) this.te=null; else st.cortina=[...c.p,c.r,...c.n,c.a*Math.exp(-d*c.k[0])*Math.cos(d*c.k[1]),...c.f,c.L]; }
    const o=this.bol; if(o){ const d=t-o.t,q=o.q; if(d<0||d>1.3) this.bol=null; else { const h=-o.l*o.h*Math.exp(-d*4.5)*Math.cos(d*15); st.bolsa=[...[0,1,2].map(k=>q.p[k]+q.F[k]*o.a+q.G[k]*o.b),o.r,...q.N.map(v=>v*h),0,...q.N,.13*Math.cos(o.a/q.a*Math.PI/2)*Math.sin((o.b+q.b)/(o.B+q.b)*Math.PI)]; } } }
  _graba(s,t){ const C=this.carrera; if(C.t0===null||this.finGrab) return; const R=this.rastro; if(!R) return; const k=(t-C.t0-R.t0)/R.dt; while(R.n<=k){ const p=this.N.poses(C.t0+R.t0+R.n*R.dt,0,1); R.mete(p,[p[3],p[4],p[5],p[6]]); } }
  suceso(ev){
    const C=this.carrera,n=C.parc.length; this.sala.paso(ev,this.tw-(this.N.t-ev.t)*1000); if(ev.salida){ this.rastro=new Rastro(); this.finGrab=false; this.son.tono(880,.12,.22); }
    else this.son.tono(ev.vuelta?1320:1050,ev.vuelta?.16:.045,ev.vuelta?.22:.10);
    let dif=null; if(this.ref&&this.ref.parc&&n>1){ const r=this.ref.parc[n-1]; if(r!==undefined){ dif=C.parc[n-1]-r; this.dif={v:dif,t:ev.t}; } }
    if(ev.vuelta&&!ev.fin) this.son.di(`Vuelta ${C.vuelta}, ${this._dice(ev.vuelta)}`); this.emite('puerta',ev,dif);
    if(ev.fin){ this.son.di(`Carrera terminada, ${this._dice(ev.fin)}`); this.termina(ev); }
  }
  _dice(t){ const s=mmss(t,1); return s.replace(':',' minuto '); }
  async termina(ev){
    const C=this.carrera,c=this.cfg; setTimeout(()=>{ this.finGrab=true; },600); if(!this.limpia||this.auto){ this.emite('fin',null); return; }
    const r={pista:c.pista,nombre:this.T.nombre,vueltas:c.vueltas,escala:this.escala,piloto:c.piloto||'Sin nombre',dron:c.dron,pala:this.pala,cam:this.cam,masa:this.masa,cielo:c.cielo,viento:c.viento,bateria:c.bateria,total:C.total,mejor:Math.min(...C.tiempos),tiempos:C.tiempos.slice(),parc:C.parc.slice(),vmax:this.maxV,choques:this.choques,roces:this.roces};
    const ant=this.marcas.tabla(r)[0],antV=this.marcas.tabla(r,'mejor')[0]; const R=this.rastro; await new Promise(k=>setTimeout(k,650)); await this.marcas.mete(r,R); r.puesto=this.marcas.tabla(r).findIndex(x=>x.id===r.id)+1; r.puestoV=this.marcas.tabla(r,'mejor').findIndex(x=>x.id===r.id)+1; r.antes=ant&&ant.total; r.antesV=antV&&antV.mejor; this.result=r; await this.cargaFantasma(); this.emite('fin',r);
  }

  // ---------------------------------------------------------------- fantasma
  // «mejor»: mejor carrera con este dron · «todos»: la mejor con cualquier dron · «vuelta»: la mejor vuelta, en bucle · «piloto»: el piloto automático · o la marca concreta que se elija
  async cargaFantasma(){
    const c=this.cfg,f={pista:c.pista,escala:this.escala,vueltas:c.vueltas,dron:c.dron}; this.ref=null; let m=null,modo=c.fantasma; if(modo==='no'||this.sala.corriendo) return; const con=L=>L.find(x=>!x.sinRastro);
    if(modo==='mejor') m=con(this.marcas.tabla(f)); else if(modo==='todos') m=con(this.marcas.tabla({...f,dron:null})); else if(modo==='vuelta') m=con(this.marcas.tabla(f,'mejor')); else if(!modo.startsWith('piloto')) m=this.marcas.L.find(x=>x.id===modo&&x.pista===c.pista&&x.escala===this.escala&&!x.sinRastro)||con(this.marcas.tabla(f));
    if(!m){ const p=this._reserva(modo.startsWith('piloto_')?modo.slice(7):null)||this._reserva(); if(p) this.ref=p; return; }
    const R=await this.marcas.rastro(m.id); if(!R) return; if(modo==='vuelta'){ const i=m.tiempos.indexOf(m.mejor),a=m.tiempos.slice(0,i).reduce((x,y)=>x+y,0); this.ref={n:`Mejor vuelta · ${mmss(m.mejor)}`,dron:m.dron,R:R.trozo(a,a+m.mejor),bucle:m.mejor,m}; }
    else this.ref={n:`${m.piloto} · ${mmss(m.total)}`,dron:m.dron,R,parc:m.vueltas===c.vueltas?m.parc:m.parc.slice(),m};
  }
  // vueltas grabadas del piloto automático: {nivel} l tranquilo, m medio, f rápido
  _reserva(nivel){
    const c=this.cfg; if(!this.pk.m.has('fantasmas.json')) return null; const L=this.pk.json('fantasmas.json').filter(x=>x.pista===c.pista&&x.escala===this.escala&&x.dron===c.dron),F=nivel?L.find(x=>x.nivel===nivel):L.find(x=>x.nivel==='m')||L[0]; if(!F) return null;
    if(!F._R){ const b=Uint8Array.from(atob(F.P),k=>k.charCodeAt(0)),q=Uint8Array.from(atob(F.Q),k=>k.charCodeAt(0)); F._R=Rastro.lee({dt:F.dt,t0:0,n:F.n,P:b.buffer,Q:q.buffer}); } return {n:`Piloto automático · ${mmss(F.vuelta)} por vuelta`,dron:F.dron,R:F._R,auto:true,vuelta:F.vuelta,fin:F.total,parc:F.parc,total:F.total};
  }
  posturaFantasma(dt=0){ const r=this.ref,C=this.carrera; if(!r||C.t0===null) return null; let t=this.N.t-C.t0+dt; if(r.bucle){ t=this.N.t-(C.tv===null?C.t0:C.tv)+dt; if(t>r.bucle) t=r.bucle; } else if(r.auto&&t>r.fin) t=r.fin-r.vuelta+(t-r.fin)%r.vuelta; return r.R.en(t); }

  // ---------------------------------------------------------------- imagen
  marco(ts){
    if(this.ocupado||!this.M||this.M.lost) return; const vuelo=this.estado==='vuelo'; if(!vuelo){ if(ts-(this.tMenu||0)<31) return; this.tMenu=ts; }
    const t0=performance.now(); if(vuelo){ this.avanza(ts); const s=this.N.estado(); this.son.modo=this.cfg.oido; this.son.pon(s,this._dSon(),PUESTO,false); this._caido(s); } else if(this.estado==='menu') this._reposo(ts); this.sala.cuadro(ts);
    const t1=performance.now(); this.pinta(ts); const t2=performance.now(); if(vuelo){ if(this.tF) { const g=this.M.gpu,m=[ts-this.tF,t1-t0,t2-t1,g[2],g[0],g[1]]; this.fr.push(m); if(this.medida) this.medida.push(m); } this.tF=ts; if(this.fr.length>240) this.fr.shift(); this._calidad(); } else this.tF=0; this.emite('marco',ts);
  }
  // con el dron quieto en la parrilla mientras se está en los menús, la imagen de fondo es la de su cámara o una vuelta de reconocimiento
  _reposo(ts){ if(this.enCabina&&ts<this.enCabina){ this.vista=null; return; } this.sol=this._plano(ts); }
  _caido(s){ const q=[s[6],s[7],s[8],s[9]],up=1-2*(q[0]*q[0]+q[1]*q[1]); const q0=s[33]>0&&Math.hypot(s[3],s[4],s[5])<.4; this.tCaido=q0&&(up<.3||!s[42])&&this.carrera.t0!==null?this.tCaido+1:0; if(this.tCaido===45) this.emite('caido'); }
  camara(t1){
    const N=this.N,off=this.D.off,a=this.cam*Math.PI/180,m=qcam([0,-1,0],[-Math.sin(a),0,Math.cos(a)],[Math.cos(a),0,Math.sin(a)]); const ex=CIELOS[this.cfg.cielo].expo,te=t1-ex/2; const una=(o,i)=>{ const q=[o[i+3],o[i+4],o[i+5],o[i+6]],d=qrot(q,off); return [[o[i]+d[0],o[i+1]+d[1],o[i+2]+d[2]],qmul(q,m)]; };
    let o=N.poses(te-LECTURA,LECTURA/16,17); for(let i=0;i<17;i++){ const [p,q]=una(o,7*i); this.poses.set([p[0],p[1],p[2],0,q[0],q[1],q[2],q[3]],8*i); }
    const tm=te-LECTURA/2; o=N.poses(tm-ex/2,ex/2,3); const A=una(o,0),B=una(o,7),C=una(o,14); return {q0:qmul(qinv(A[1]),B[1]),q1:qmul(qinv(C[1]),B[1]),dp:qrot(qinv(B[1]),[0,1,2].map(k=>C[0][k]-A[0][k]))};
  }
  pinta(ts){
    const M=this.M,c=this.cfg,C=CIELOS[c.cielo],V=VIENTOS[c.viento]; this.nc++; const st={canopy:c.dron==='STB5'&&c.canopy&&c.isp==='hdzero'&&this.estado!=='menu'?{c:[.02,.40,.37],f:[0,0,.016,.080]}:null,isp:ISP[c.isp],t:ts/1000,cuadro:this.nc,capas:this.capas,verdor:C.verdor+(c.cesped==='green'?.12:0),altoCesped:1,green:c.cesped==='green',viento:[Math.cos(-.9),Math.sin(-.9),.12+V[1]*.20]};
    const vista=this.vista; if(vista&&this.estado!=='vuelo'&&this.estado!=='pausa'){ st.poses=this._fija(vista); st.isp=this.ispM||(this.ispM={...ISP.limpia,obj:.37}); st.solidos=this.sol; const D0=this.D.p,S0=this.sol[0]; st.moqueta=this.foto; st.dron={p:S0.p,q:S0.q,a:D0.arm_x,ay:D0.arm_y,rp:0,caja:APOYO[c.dron],radio:Math.hypot(D0.arm_x,D0.arm_y)+PALAS[this.pala].p.p_d/2+.015}; M._l=lenteDe(vista.tx||.62,M.cv.width/M.cv.height); st.aspecto=M.cv.width/M.cv.height; M.sinOSD=true; this._forma(Math.max(1,Math.min(2,st.aspecto))); }
    else { const s=this.N.estado(); Object.assign(st,this.camara(this.N.t-c.latencia/1000)); st.poses=this.poses; M._l=LENTE; st.aspecto=4/3; this._forma(0); const d=this.D.p; st.dron={p:[s[0],s[1],s[2]],q:[s[6],s[7],s[8],s[9]],a:d.arm_x,ay:d.arm_y,rp:PALAS[this.pala].p.p_d/2}; M.sinOSD=!c.osd&&!c.marcador; const O=this.osd; if(c.osd) O.pinta(this.N.osd()); this._marcador(); const z=O.cambio(); if(z) try{ M.osd(O.cv,z[0],z[1]); }catch(e){ O.y0=z[0]; O.y1=z[0]+z[1]; }
      if(c.enlace&&c.isp==='hdzero'&&(this.estado==='vuelo'||this.estado==='pausa')) st.enlace=this._enlace(s);
      this._golpes(st);
      if(this.estado==='vuelo'||this.estado==='pausa'){ const f=this.posturaFantasma(); if(f){ const d2=Math.hypot(f.p[0]-s[0],f.p[1]-s[1],f.p[2]-s[2]),k=Math.max(0,Math.min(1,(d2-.30)/.6)); if(k>.02){ const f0=this.posturaFantasma(-.004),e=C.expo/.004,D=DRONES[this.ref.dron].p; st.fan={p:f.p,r:Math.hypot(D.arm_x,D.arm_y)*1.75,d:f0?[0,1,2].map(q=>(f.p[q]-f0.p[q])*e):[0,0,0]}; st.fantasmas=this.mod.espectro(this.ref.dron,(this.ref.m&&this.ref.m.pala)||DRONES[this.ref.dron].palas[0],f.p,f.q,DRONES[this.ref.dron].color,.92*k); } }
        this._rivales(st,s,C); if(c.guia!=='no'){ const P=this.poses,o=[P[64],P[65],P[66]],G=this.guia; st.fantasmas=(st.fantasmas||[]).concat(G.lista(this.carrera,c.guia,o,ts/1000)); const f=G.flecha(this.carrera,o,[P[68],P[69],P[70],P[71]],LENTE,4/3,[s[3],s[4],s[5]]); if(f[3]) st.flecha=[...f,...AHORA.map(v=>.12+v*.88),.006*Math.sin(ts/90)]; } } }
    M.encuadre=c.encuadre; M.cuadro(st);
  }
  // los drones de los que están en la misma sala, y dónde cae el nombre de cada uno en la imagen. El más cercano lleva su propio desenfoque de movimiento
  _rivales(st,s,C){ const S=this.sala; this.vR=null; if(!S.hay) return; const L=S.rivales(this.tw||performance.now()),P=this.poses,o=[P[64],P[65],P[66]],qi=qinv([P[68],P[69],P[70],P[71]]); let m=null; for(const r of L){ const d=[0,1,2].map(k=>r.p[k]-o[k]),l=r.l=Math.hypot(...d),v=qrot(qi,d),e=Math.hypot(v[0],v[1])||1e-6,k=Math.tan(LENTE_K*Math.min(3.1,Math.atan2(e,v[2])))/e; r.d=d; r.X=v[0]*k/LENTE.tx; r.Y=v[1]*k/LENTE.ty; r.ve=v[2]>-.3*l&&Math.abs(r.X)<1.02&&Math.abs(r.Y)<1.02; }
    [...L].sort((a,b)=>a.l-b.l).forEach((r,i)=>{ const l=r.l; if(l>.22){ const x=this.mod.rival(r.x.dron,r.x.pala,r.p,r.q,l>4||i>2||this.M.ligero>0,r.rpm>1500,LUCES[r.x.color]); (st.solidos=st.solidos||[]).push(...x.so); (st.fantasmas=st.fantasmas||[]).push(...x.fa); m=m||r; } });
    if(m&&!st.fan){ const D=DRONES[m.x.dron].p; st.fan={p:m.p,r:Math.hypot(D.arm_x,D.arm_y)*1.75,d:m.v.map(x=>x*C.expo)}; } this.vR=L; this.son.rivales(this.estado==='vuelo'?L:[],this.cfg.oido==='bordo'?{p:[s[0],s[1],s[2]],v:[s[3],s[4],s[5]],f:qrot([s[6],s[7],s[8],s[9]],[1,0,0]),k:2.2}:{p:PUESTO,v:[0,0,0],f:[1,0,0],k:7}); }
  // señal de vídeo del momento: se rehace al cambiar de estación, porque los álamos sin hoja tapan menos
  _enlace(s){ const M=this.M; if(this.hzE!==M.arb){ this.hzE=M.arb; this.hz=new Enlace(M.arb.map(t=>({x:t.x,y:t.y,R:M.grupos[t.g].m.R*t.sxy,H:t.H,seco:M.grupos[t.g].seco})),PUESTO); } if(this.estado==='vuelo') this.hz.cuadro([s[0],s[1],s[2]],[s[3],s[4],s[5]],[s[6],s[7],s[8],s[9]]); return this.hz; }
  // cómo se llama el paso que toca, en las pistas que les ponen nombre (la fuente del OSD solo tiene mayúsculas sin acento)
  _nombre(i){ const t=this.T.puertas[i]&&this.T.puertas[i].t; return t?t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase():''; }
  // marcador de carrera, con la fuente de las gafas y en las filas de arriba
  _marcador(){
    const O=this.osd,C=this.carrera,c=this.cfg,t=this.N.t,V='#7dff6e',R='#ff7a66',N='#ffb347'; if(!c.marcador||this.estado==='menu'){ for(const k of ['v','t','p','n','m','a','f','d','x','y','q','z']) O.texto(k,'',0,0); return; }
    const S=this.sala,Z=this.enSala&&S.C&&S.mio?S.C:null,hs=Z&&Z.fase!=='carga'?(S.hora(this.tw||performance.now())-Z.T0)/1000:0;   // carrera en línea: cuenta desde el tono
    const n=C.P.length,corre=C.t0!==null&&!C.fin; O.texto('v',C.fin?'CARRERA':`VUELTA ${Math.min(C.vuelta+1,C.N)}/${C.N}`,1,0); O.texto('t',C.fin?mmss(Z&&S.mio.fin?S.mio.fin.T/1000:C.total):corre?mmss(t-(C.tv===null?C.t0:C.tv),2):Z&&hs>0?mmss(hs,2):'0,00',1,1,2); O.texto('q',Z&&Z.fase!=='carga'&&Z.fase!=='cuenta'?`PUESTO ${S._pos_(S.yo)}/${Z.o.length}`:'',1,5); O.texto('p',C.fin?'':`PUERTA ${C.sig+1}/${n}`,1,3); O.texto('n',C.fin?'':this._nombre(C.sig),1,4);
    const mj=C.tiempos.length?Math.min(...C.tiempos):null; O.texto('m',mj?`MEJOR ${mmss(mj)}`:'',49,0,1,null,1); O.texto('a',C.tiempos.length>1?`ANTERIOR ${mmss(C.tiempos[C.tiempos.length-1])}`:'',49,1,1,null,1);
    const E=Z&&S.dif&&performance.now()-S.dif.t<2200?S.dif:null; O.texto('z',E?nombreOSD(S.nombre_(E.id)).toUpperCase():'',25,3,1,null,.5); const D=E?{v:E.v,t}:Z?null:this.dif; O.texto('d',D&&t-D.t<1.5?(D.v>0?'+':'-')+mmss(Math.abs(D.v),2):'',25,1,2,D&&D.v>0?R:V,.5);
    let x='',y='',col=null,cy=V; const qt=S.quieto?S.quieto.h-performance.now():0; if(Z&&Z.fase!=='fin'&&!C.fin&&(Z.fase!=='corre'||hs<1.1||qt>0)){ const ar=this.N.estado()[42]; x=Z.fase==='carga'?'ESPERANDO A LOS DEMAS':Z.fase==='corre'?qt>0?`ESPERA ${Math.ceil(qt/1000)}`:'YA':ar?'SALIDA CON EL TONO':this.libre?'ARMA YA':'GAS ABAJO'; if(Z.fase==='corre'&&!qt) col=V; if(Z.fase==='cuenta'&&!ar) col=N; if(qt>0){ y=`PUERTA ${C.sig||C.P.length}`; cy=null; } } else if(this.avTxt&&performance.now()<this.avTxt.h) x=this.avTxt.s; else if(corre&&C.pasado(this.pa)>5&&t-C.fuera.t<5){ x=`PUERTA ${C.sig+1} SIN PASAR`; y='VUELVE A POR ELLA'; col=cy=N; } else if(C.fin&&Z){ x=`PUESTO ${S._pos_(S.yo)}`; } else if(C.fin){ const r=this.result; x=r?(r.puesto===1?'RECORD':`PUESTO ${r.puesto}`):''; y=r&&r.antes&&r.puesto===1?`-${mmss(r.antes-r.total)}`:''; col=r&&r.puesto===1?N:null; } else if(!corre&&this.estado==='vuelo'){ const s=this.N.estado(); if(!s[42]) x=this.libre?'ARMA PARA SALIR':'GAS ABAJO'; else if(t-this.tR<6&&!Z) x='EL RELOJ ARRANCA EN LA PUERTA 1'; }
    O.texto('x',x,25,5,x&&x.length<14?2:1,col,.5); O.texto('y',y,25,7,1,cy,.5);
  }
  // plano del menú: el dron elegido sobre una moqueta al sol, a la derecha de los paneles
  _plano(ts){
    const [x,y,az]=this.foto||(this.foto=this._sitioFoto()),k=this.D.p.arm_x/.067,u=Math.sin(ts/9000)*.09,b=az+u,f=[Math.cos(b),Math.sin(b)],r=[f[1],-f[0]],d=.36*k+.20,h=.115+.05*k,q=.375; const p=[x-f[0]*d-r[0]*d*q,y-f[1]*d-r[1]*d*q,h]; this.vista={p,a:[p[0]+f[0],p[1]+f[1],h-.115],tx:.56}; const a=az+Math.PI-.62,Q=[0,0,Math.sin(a/2),Math.cos(a/2)];
    return [...this.mod.entero(this.cfg.dron,this.pala,[x,y,.0172+this.mod.pata(this.cfg.dron)],Q),{p:[x,y,0],q:[0,0,Math.sin(az/2),Math.cos(az/2)],m:this.mod.ix.moqueta}];
  }
  // sitio despejado para la foto: el primero de la lista que quede a más de 2,2 m de lo que haya en la pista
  _sitioFoto(){ const T=this.T,O=T.puertas.concat(T.objetos,T.estructuras||[]).map(o=>[o.x,o.y]); return FOTOS.find(f=>O.every(o=>Math.hypot(o[0]-f[0],o[1]-f[1])>2.2))||FOTOS[0]; }
  _fija(v){ const f=vnz([0,1,2].map(k=>v.a[k]-v.p[k])),r=vnz(vcr(f,[0,0,1])),u=vcr(r,f),q=qcam(r,u,f),o=this.poses; for(let i=0;i<17;i++) o.set([...v.p,0,...q],8*i); return o; }

  // ---------------------------------------------------------------- resolución automática
  // Manda lo que se ve: fotogramas que llegan tarde (más de 25 ms) con la CPU libre. El tiempo de GPU solo no sirve, porque el Mac baja la frecuencia
  // de la gráfica cuando le sobra tiempo. El cambio se hace al volver a la salida, para no dar un tirón en plena vuelta, salvo que vaya mal de verdad.
  _calidad(){
    const c=this.cfg; if(c.calidad!=='auto'||this.nc%30) return; const i=this.iE||0; if(this._ahogo(i)||this.fr.length<120) return; const L=this.fr.slice(-120),tarde=L.filter(x=>x[0]>25).length,cpu=L.reduce((a,x)=>a+x[1]+x[2],0)/120;
    if(tarde<6||cpu>11||(this.M.ts&&L.map(x=>x[3]).sort((a,b)=>a-b)[96]<12)) return; if(i>=ESCALONES.length-1) return; if(tarde>=18){ this.iE=i+1; this.talla(); this.fr.length=0; this.malo=0; } else this.malo=1;
  }
  // al volver a la salida: baja lo pendiente o recupera un escalón si la carrera anterior ha ido sobrada
  _ajusta(){ if(this.cfg.calidad!=='auto') return; const i=this.iE||0,F=this.fr; if(this.malo&&i<ESCALONES.length-1){ this.iE=i+1; this.techo=i+1; } else if(i>(this.techo||0)&&F.length>=240&&!F.some(x=>x[0]>25)&&this.M.ts&&F.map(x=>x[3]).sort((a,b)=>a-b)[216]<9.5) this.iE=i-1; else return; this.malo=0; this.talla(); this.fr.length=0; }
  // Muy por debajo de 60, por culpa de la gráfica: a 10 fotogramas por segundo no se puede esperar a juntar 120 ni bajar de uno en uno
  _ahogo(i){ const L=this.fr.slice(-24),m=k=>L.map(x=>x[k]).sort((a,b)=>a-b)[12]; if(L.length<24||i>=ESCALONES.length-1) return false; const t=m(0),g=this.M.ts?m(3):t; if(t<30||g<16||m(1)+m(2)>t*.5) return false; this.iE=Math.max(i+1,this._escalon(i,g)); this.talla(); this.fr.length=0; this.malo=0; return true; }
  // escalón al que hay que ir para que un fotograma que en el escalón i cuesta t ms de gráfica baje de 12,5. Una parte del coste no depende de la resolución
  _escalon(i,t){ const k=([e,l])=>(e*e+.18)*[1,.8,.7][l]; let j=i; while(j<ESCALONES.length-1&&t*k(ESCALONES[j])/k(ESCALONES[i])>12.5) j++; return j; }
  // Al arrancar se dibujan unos fotogramas seguidos en la parrilla y se parte del escalón que aguanta esta gráfica. En los Mac con chip de Apple no hace falta:
  // van sobrados y su gráfica, recién arrancada, va a una frecuencia baja que engañaría
  async tantea(){
    const M=this.M,c=this.cfg; if(this.manual) return; if(leeCaida()){ c.calidad='auto'; this.iE=this.techo=ESCALONES.findIndex(n=>n[1]); return this.talla(); } if(c.calidad!=='auto'||/apple/i.test(grafica().n)) return;
    const d=M.dev,K=4,t0=performance.now(),oc=this.ocupado,vi=this.vista; let tx=null; this.ocupado=true; this.vista=null;   // con la imagen de vuelo, también si se pide desde el menú
    const hoja=()=>{ if(tx) tx.destroy(); M.destino=tx=d.createTexture({size:[this.cv.width,this.cv.height],format:M.fmt,usage:GPUTextureUsage.RENDER_ATTACHMENT}); };
    const mide=async(k=K)=>{ const t=performance.now(); for(let i=0;i<k;i++) this.pinta(t+i*16.7); await d.queue.onSubmittedWorkDone(); return (performance.now()-t)/k; };
    try{ hoja(); await mide(1); this.costeG=await mide(1); if(this.costeG>250){ this.iE=ESCALONES.length-1; return this.talla(); }   // el primero prepara cosas que luego ya están
      for(let n=0;n<6;n++){ const i=this.iE||0,t=Math.min(await mide(),await mide()); this.costeG=t; if(t<14||i>=ESCALONES.length-1||performance.now()-t0>6000) break; this.iE=Math.max(i+1,this._escalon(i,t)); this.talla(); hoja(); await mide(); } }
    catch(e){ console.error('tanteo',e); } finally{ M.destino=null; if(tx) tx.destroy(); M.primera=true; this.ocupado=oc; this.vista=vi; }
  }
  talla(){ const c=this.cfg,[e,lig,lin]=c.calidad==='auto'?ESCALONES[this.iE||0]:FIJOS[c.calidad]||FIJOS.media; this.M.ligero=lig; if(lin!==this.lineas){ this.lineas=lin; this.emite('lienzo'); } const h=Math.round(1080*e/8)*8,w=Math.round(h*(this.asp||4/3)/8)*8; if(this.M.IW!==w||this.M.IH!==h) this.M.tam(w,h); }
  // en los menús la imagen va a 30 por segundo, así que se dibuja a pantalla completa sin estirarla; al volar vuelve al 4:3 de la cámara
  _forma(a){ if(Math.abs(a-(this.asp||0))<.01) return; this.asp=a; this.talla(); }
  ritmo(){ const L=this.fr.map(x=>x[0]).sort((a,b)=>a-b); if(L.length<30) return null; const m=this.fr.reduce((a,x)=>a+x[0],0)/this.fr.length; return {fps:1000/m,p99:L[Math.floor(L.length*.99)],cpu:this.fr.reduce((a,x)=>a+x[1]+x[2],0)/this.fr.length,gpu:this.fr.map(x=>x[3]).sort((a,b)=>a-b)[this.fr.length>>1],lentos:this.fr.filter(x=>x[0]>20).length}; }
}
var LENTE=lenteDe(66*Math.PI/180,4/3);
if(typeof module!=='undefined') module.exports={Juego,CIELOS,VIENTOS,LENTE};
