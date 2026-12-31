// En línea, segunda parte: la sala. Quién está, el reloj común, los drones de los demás, la salida con el tono y la clasificación
// Cada uno vuela en su ordenador, con su física, y manda unas 40 veces por segundo dónde está; los demás lo dibujan donde estará en ese instante. Los drones se atraviesan.
'use strict';
const COLORES=['#ff6a2b','#49a9ea','#a9c46a','#ffd23f','#f277c6','#9d7bff','#3fd9c4','#f3f0e8'];
const LUCES=COLORES.map(c=>[1,3,5].map(i=>(parseInt(c.slice(i,i+2),16)/255)**1.8));   // los mismos colores, para la luz que lleva detrás cada dron
const TOPE_SALA=8,ESPERA_PUERTA=2000,ESTADOS=['en los menús','volando','en pausa','cargando la pista'];
const _n=(x,a,b)=>typeof x==='number'&&isFinite(x)&&x>=a&&x<=b,_txt=(s,n)=>typeof s==='string'?s.replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g,'').trim().slice(0,n):'';

// ---------------------------------------------------------------- posición de un dron en un paquete de 54 bytes
const Pose={
  mete(o){ const b=new ArrayBuffer(54),d=new DataView(b); d.setUint8(0,1); d.setUint8(1,o.f); d.setUint16(2,o.s&65535,true); d.setFloat64(4,o.T,true); for(let k=0;k<3;k++){ d.setFloat32(12+4*k,o.p[k],true); d.setInt16(32+2*k,Math.max(-32000,Math.min(32000,Math.round(o.v[k]*100))),true); d.setInt16(38+2*k,Math.max(-32000,Math.min(32000,Math.round(o.a[k]*50))),true); d.setInt16(44+2*k,Math.max(-32000,Math.min(32000,Math.round(o.w[k]*500))),true); } for(let k=0;k<4;k++) d.setInt16(24+2*k,Math.round(o.q[k]*32767),true); d.setUint16(50,Math.min(65535,Math.round(o.r)),true); d.setUint16(52,o.n&65535,true); return b; },
  saca(d){ if(d.byteLength!==54) return null; const T=d.getFloat64(4,true),v3=(i,e)=>[0,1,2].map(k=>d.getInt16(i+2*k,true)/e),p=[0,1,2].map(k=>d.getFloat32(12+4*k,true)); if(!isFinite(T)||!p.every(x=>_n(x,-2000,2000))) return null; let q=[0,1,2,3].map(k=>d.getInt16(24+2*k,true)/32767); const l=Math.hypot(...q); if(l<.5) return null; q=q.map(x=>x/l); return {f:d.getUint8(1),s:d.getUint16(2,true),T,p,q,v:v3(32,100),a:v3(38,50),w:v3(44,500),r:d.getUint16(50,true),n:d.getUint16(52,true)}; }};
// pista que manda otro ordenador: solo pasan números, palabras cortas y síes o noes, con topes
function limpiaPista(T){ const L=(A,n)=>{ if(!Array.isArray(A)||A.length>n) throw new Error('no es una pista'); return A.map(o=>{ const r={}; if(!o||typeof o!=='object') throw new Error('no es una pista'); for(const k of Object.keys(o).slice(0,24)){ const v=o[k]; if(!/^[a-z_]{1,14}$/i.test(k)) continue; if(_n(v,-1e4,1e4)||typeof v==='boolean') r[k]=v; else if(typeof v==='string') r[k]=_txt(v,40); } if(!_n(r.x,-300,300)||!_n(r.y,-300,300)||(r.z!==undefined&&!_n(r.z,-1,60))||(r.yaw!==undefined&&!_n(r.yaw,-50,50))) throw new Error('no es una pista'); return r; }); }; const P=L(T.puertas,120); if(!P.length) throw new Error('no tiene puertas'); return {id:'',nombre:_txt(T.nombre,40)||'Pista de la sala',...(T.real?{real:1}:{}),puertas:P,objetos:L(T.objetos,300),...(T.estructuras?{estructuras:L(T.estructuras,120)}:{})}; }
const giro=(q,w,t)=>{ const n=Math.hypot(...w)*t; if(n<1e-6) return q; const s=Math.sin(n/2)*t/n; return qmul(q,[w[0]*s,w[1]*s,w[2]*s,Math.cos(n/2)]); };
// Dónde está ahora un dron del que se supo hace un momento: se sigue su movimiento desde el último dato y, al llegar otro, lo que se había fallado se corrige en unas décimas, sin saltos
class Rival{
  constructor(){ this.b=null; this.ep=[0,0,0]; this.eq=[0,0,0,1]; this.tE=0; }
  _va(b,T){ const t=Math.max(-.05,Math.min(.30,(T-b.T)/1000)),u=Math.min(t,.14),h=u*u/2+u*(t-u); return {p:[0,1,2].map(k=>b.p[k]+b.v[k]*t+b.a[k]*h),q:giro(b.q,b.w,Math.min(t,.10)),t}; }
  mete(b,T){ const a=this.b; if(a&&((b.s-a.s)&65535)>32767&&b.T<=a.T) return; if(!a||T-this.tV>900){ this.b=b; this.ep=[0,0,0]; this.eq=[0,0,0,1]; } else { const d=this.en(T); this.b=b; const n=this._va(b,T); this.ep=[0,1,2].map(k=>d.p[k]-n.p[k]); this.eq=qmul(d.q,qinv(n.q)); if(this.eq[3]<0) this.eq=this.eq.map(x=>-x); if(Math.hypot(...this.ep)>2.5||(b.f^a.f)&8){ this.ep=[0,0,0]; this.eq=[0,0,0,1]; } } this.tE=T; this.tV=T; }
  en(T){ const b=this.b,n=this._va(b,T),e=Math.exp(-Math.max(0,T-this.tE)/75),p=n.p.map((x,k)=>x+this.ep[k]*e),s=this.eq,h=[s[0]*e,s[1]*e,s[2]*e,1-(1-s[3])*e],l=Math.hypot(...h)||1; if(p[2]<.01) p[2]=.01; return {p,q:qmul(h.map(x=>x/l),n.q),v:b.v,edad:T-this.tV}; }
}

class Sala{
  constructor(J){ this.J=J; this.hay=false; this.G=new Map(); this.off=0; this.C=null; this.oye=()=>{}; this.seq=0; }
  // ---------------------------------------------------------------- entrar y salir
  async entra(cod,crea){ if(this.hay) this.sale(); this.hay=true; this.cod=cod; this.G.clear(); this.C=null; this.mejor=null; this.off=0; this.muestras=[]; this.sinc=!!crea; this.rango=crea?1:1e9+Math.floor(Math.random()*1e9); this.color=Math.floor(Math.random()*8); this.t0=performance.now(); this.firma=''; this.kConf=null; this.aviso=null;
    const R=this.R=new Red({entra:id=>this._llega(id),sale:id=>this._seva(id),ev:(id,o)=>this._ev(id,o),pos:(id,d)=>this._pos(id,d),cambia:()=>this.oye('cambia')}); this.yo=R.yo; this.reloj=setInterval(()=>this._tic(),250); this.oye('cambia'); await R.abre(cod); }
  sale(){ if(!this.hay) return; this._retira(); this.hay=false; clearInterval(this.reloj); this.R.cierra(); this.G.clear(); this.C=null; this.kConf=null; this._mat(); this.J.son.rivales&&this.J.son.rivales([]); this.oye('cambia'); this.oye('fuera'); }
  // organiza quien la creó; si se va, el que lleve más tiempo. El rango es 1 para quien la crea y, para los demás, la hora de la sala a la que entraron (mientras no la saben, un número grande al azar)
  get anf(){ let id=this.yo,g=this.rango; for(const [i,x] of this.G) if(x.ok&&(x.rango<g||(x.rango===g&&i<id))){ g=x.rango; id=i; } return id; }
  get mando_(){ return this.hay&&this.anf===this.yo; }
  get gente(){ return [{id:this.yo,yo:true,nombre:this._nombre(),dron:this.J.cfg.dron,est:this._est(),color:this.color,mejor:this.mejor,rango:this.rango},...[...this.G].filter(([,x])=>x.ok).map(([id,x])=>({id,...x}))].sort((a,b)=>a.rango-b.rango||(a.id<b.id?-1:1)); }
  _nombre(){ return _txt(this.J.cfg.piloto,18)||'Piloto'; }
  _est(){ const J=this.J; return J.ocupado||this.cargando?3:J.estado==='vuelo'?1:J.estado==='pausa'?2:0; }
  color_(id){ return COLORES[id===this.yo?this.color:(this.G.get(id)||{}).color||0]; }
  nombre_(id){ return id===this.yo?this._nombre():(this.G.get(id)||this.idos&&this.idos.get(id)||{}).nombre||'Piloto'; }
  _soy(){ const c=this.J.cfg; return {t:'soy',v:VERSION_RED,n:this._nombre(),d:c.dron,p:this.J.pala,g:this.rango,c:this.color,e:this._est(),mv:this.mejor}; }
  _anuncia(){ const s=JSON.stringify(this._soy()); if(s!==this.firma){ this.firma=s; this.R.todos(JSON.parse(s)); this.oye('cambia'); } }
  _llega(id){ this.G.set(id,{ok:false,R:new Rival(),color:0,rango:1e9,t:performance.now()}); this.R.manda(id,this._soy()); if(this.mando_&&this.rango<1e6) this._mandaConf(id); }
  _seva(id){ const x=this.G.get(id); this.G.delete(id); if(x&&x.ok){ (this.idos=this.idos||new Map()).set(id,{nombre:x.nombre,color:x.color}); this.oye('aviso',`${x.nombre} ha salido de la sala`); if(x.rango<this.rango&&this.anf===this.yo){ this.rango=Math.min(x.rango+1,this.rango); this._anuncia(); this.oye('aviso','Ahora organizas tú la sala'); } } if(this.C&&this.C.X.has(id)&&!this.C.X.get(id).fin) this.C.X.get(id).fuera=true; this._acaba(); this.oye('cambia'); }

  // ---------------------------------------------------------------- reloj común: el de quien manda. Cada uno mide cuánto se lleva con él mandando preguntas y quedándose con las respuestas más rápidas
  hora(p=performance.now()){ return p+this.off; }
  _pregunta(id){ const b=new DataView(new ArrayBuffer(9)); b.setUint8(0,2); b.setFloat64(1,performance.now(),true); this.R.suelta(id,b); }
  _pos(id,d){ const x=this.G.get(id); if(!x) return; const t=d.getUint8(0); if(t===1){ const b=Pose.saca(d); if(b&&x.ok&&Math.abs(b.T-this.hora())<20000) x.R.mete(b,this.hora()); }
    else if(t===2&&d.byteLength===9){ const b=new DataView(new ArrayBuffer(17)); b.setUint8(0,3); b.setFloat64(1,d.getFloat64(1,true),true); b.setFloat64(9,this.hora(),true); this.R.suelta(id,b); }
    else if(t===3&&d.byteLength===17){ const t1=performance.now(),t0=d.getFloat64(1,true),T=d.getFloat64(9,true),r=t1-t0; if(!(r>=0&&r<5000)||!isFinite(T)) return; x.rtt=x.rtt?x.rtt*.7+r*.3:r; const p=this.R.P.get(id); if(p) p.rtt=x.rtt; if(id===this.anf) this._ajusta(r,T+r/2-t1); } }
  _ajusta(r,o){ const M=this.muestras; M.push({r,o,t:performance.now()}); if(M.length>24) M.shift(); const m=M.reduce((a,b)=>b.r+(M[M.length-1].t-b.t)*.0004<a.r+(M[M.length-1].t-a.t)*.0004?b:a),d=m.o-this.off; if(!this.sinc&&M.length>=3){ this.off=m.o; this.sinc=true; const x=this.G.get(this.anf); if(x&&x.rango<1e6) this.rango=1e6+Math.max(0,Math.min(9e8,Math.round(this.hora()))); this.oye('cambia'); } else if(this.sinc){ if(Math.abs(d)>400&&!(this.C&&this.C.fase!=='fin')) this.off=m.o; else this.off+=Math.max(-2,Math.min(2,d*.25)); } }

  // ---------------------------------------------------------------- pista y condiciones: las del que organiza
  conf(){ const c=this.J.cfg,o={pista:c.pista,vueltas:c.vueltas,escala:c.escala,cielo:c.cielo,viento:c.viento,bateria:c.bateria,danos:c.danos}; return o; }
  _mandaConf(id){ const o=this.conf(),T=this.J.cfg.pistas.find(t=>t.id===o.pista),m={t:'conf',c:o,...(T?{T}:{})}; id?this.R.manda(id,m):this.R.todos(m); }
  _valeConf(o){ const c=o&&o.c; if(!c||typeof c!=='object') return null; const p=_txt(c.pista,40); if(!p||!Number.isInteger(c.vueltas)||!_n(c.vueltas,1,20)||!_n(c.escala,.5,2)||!Object.hasOwn(CIELOS,c.cielo)||!VIENTOS[c.viento]||!['real','infinita'].includes(c.bateria)) return null; return {pista:p,vueltas:c.vueltas,escala:c.escala,cielo:c.cielo,viento:c.viento,bateria:c.bateria,danos:!!c.danos}; }
  async _aplica(c,T){ const J=this.J,L=J.cfg.pistas,k=JSON.stringify(c); let nueva=false; this.kConf=c; if(!J.pk.json('pistas.json').some(t=>t.id===c.pista)){ const i=L.findIndex(t=>t.id===c.pista); if(T&&typeof T==='object') try{ const P=limpiaPista(T); P.id=c.pista; P.sala=true; if(i<0){ L.push(P); nueva=true; } else if(this._huella(limpiaPista(L[i]))!==this._huella(P)){ if(!L[i].sala) L.push({...L[i],id:'mia_'+hexa(alAzar(5)),nombre:L[i].nombre+' (la tuya)'}); L[i]=P; nueva=true; } }catch(e){ return this.oye('aviso','No he podido montar la pista de la sala: '+e.message); } else if(i<0) return this.oye('aviso','La pista de la sala no la tienes, y no ha llegado'); }
    if(!nueva&&k===JSON.stringify(this.conf())) return; Object.assign(J.cfg,c); J.guarda(); await this._monta(); }
  _huella(t){ return JSON.stringify([t.nombre,t.real||0,t.puertas,t.objetos,t.estructuras||[]]); }
  // rehace la escena y el dron. Si se estaba volando, se vuelve a la salida
  async _monta(){ const J=this.J; if(this.cargando) return this.cargando.then(()=>this._monta()); let fin; this.cargando=new Promise(r=>{ fin=r; }); this._anuncia(); try{ for(let i=0;J.ocupado&&i<400;i++) await new Promise(r=>setTimeout(r,50)); await J.escena(); await J.prepara(); if(J.estado==='vuelo'||J.estado==='pausa'){ await J.cargaFantasma(); J._empieza(); } }catch(e){ console.error('sala',e); } finally{ this.cargando=null; fin(); this._mat(); this.oye('pista'); if(this.hay) this._anuncia(); } }

  // ---------------------------------------------------------------- mensajes
  _ev(id,o){ const x=this.G.get(id),C=this.C; if(!x) return;
    if(o.t==='soy'){ const nu=!x.ok; if(nu&&[...this.G.values()].filter(y=>y.ok).length>=TOPE_SALA-1) return; if(!Object.hasOwn(DRONES,o.d)||!_n(o.g,1,1e10)) return; Object.assign(x,{nombre:_txt(o.n,18)||'Piloto',dron:o.d,pala:Object.hasOwn(PALAS,o.p)&&DRONES[o.d].palas.includes(o.p)?o.p:DRONES[o.d].palas[0],rango:o.g,color:Number.isInteger(o.c)&&_n(o.c,0,7)?o.c:0,est:Number.isInteger(o.e)&&_n(o.e,0,3)?o.e:0,mejor:_n(o.mv,1,3600)?o.mv:null,ver:_txt(o.v,8),ok:true});
      if(nu){ if(performance.now()-this.t0>6000||this.rango<1e6) this.oye('aviso',`${x.nombre} ha entrado en la sala`); if(x.ver!==VERSION_RED) this.oye('aviso',`${x.nombre} tiene la versión ${x.ver} y tú la ${VERSION_RED}: poneos la misma para competir en igualdad`); } if(x.color===this.color&&(x.rango<this.rango||(x.rango===this.rango&&id<this.yo))) this.color=[0,1,2,3,4,5,6,7].find(c=>c!==this.color&&![...this.G.values()].some(y=>y.ok&&y.color===c))??this.color; this._anuncia(); this.oye('cambia'); return; }
    if(!x.ok) return; const manda=id===this.anf;
    if(o.t==='conf'){ if(!manda) return; const c=this._valeConf(o); if(c) this._aplica(c,o.T); }
    else if(o.t==='prepara'){ const c=this._valeConf(o); if(!manda||!c||!this._id(o.id)||!Array.isArray(o.o)) return; this._prepara(o.id,o.o.filter(i=>typeof i==='string'&&ID_RED.test(i)).slice(0,TOPE_SALA),c,o.T); }
    else if(o.t==='salida'){ if(manda&&C&&o.id===C.id&&_n(o.T0,-1e12,1e13)&&C.fase==='carga') this._salida(o.T0); }
    else if(o.t==='cierra'){ if(manda&&C&&o.id===C.id) this._cierra(); }
    else if(C&&o.id===C.id){ const X=C.X.get(id); if(!X) return; if(o.t==='listo') C.listos.add(id); else if(o.t==='paso'){ if(Number.isInteger(o.n)&&_n(o.n,0,4000)&&_n(o.T,0,7.2e6)) X.T[o.n]=o.T; this._tras(id,o.n); } else if(o.t==='meta'){ if(_n(o.T,0,7.2e6)&&!X.fin){ X.fin={T:o.T,mv:_n(o.mv,1,3600)?o.mv:null}; C.tMeta=C.tMeta||performance.now(); if(id!==this.yo) this.oye('aviso',`${x.nombre} ha terminado: ${this._pos_(id)}.º, ${mmss(o.T/1000,2)}`); this._acaba(); } } else if(o.t==='fuera'){ X.fuera=true; this._acaba(); } this.oye('orden'); } }
  _id(s){ return typeof s==='string'&&/^[0-9a-f]{8}$/.test(s); }

  // ---------------------------------------------------------------- carrera
  get corriendo(){ const C=this.C; return !!(this.hay&&C&&C.fase!=='fin'&&C.X.has(this.yo)&&!C.X.get(this.yo).fuera); }
  get mio(){ return this.C&&this.C.X.get(this.yo)||null; }
  empieza(){ if(!this.mando_||this.cargando||(this.C&&this.C.fase!=='fin')) return; const o=[this.yo,...[...this.G].filter(([,x])=>x.ok).map(([i])=>i)],r=alAzar(o.length); const O=o.map((i,k)=>[r[k],i]).sort((a,b)=>a[0]-b[0]).map(x=>x[1]),id=hexa(alAzar(4)),c=this.conf(),T=this.J.cfg.pistas.find(t=>t.id===c.pista); this.R.todos({t:'prepara',id,o:O,c,...(T?{T}:{})}); this._prepara(id,O,c,T); }
  async _prepara(id,o,c,T){ const C=this.C={id,o,fase:'carga',T0:null,X:new Map(o.map(i=>[i,{T:[],fin:null,fuera:false}])),listos:new Set(),t:performance.now()}; this.quieto=null; this.oye('carrera'); if(!C.X.has(this.yo)) return; const J=this.J; await this._aplica(c,T); if(this.cargando) await this.cargando; for(let i=0;J.ocupado&&i<400;i++) await new Promise(r=>setTimeout(r,50)); if(this.C!==C) return; await J.vuela({sala:true}); if(this.C!==C) return; if(J.estado!=='vuelo'){ C.X.get(this.yo).fuera=true; this.R.todos({t:'fuera',id}); return; } C.listos.add(this.yo); this.R.todos({t:'listo',id}); this._anuncia(); }
  // cuando todos están en la parrilla (o a los 40 s, sin el que falte): voz y, en menos de cinco segundos, el tono
  _reparte(){ const C=this.C,t=performance.now(); if(C.fase!=='carga'||!this.mando_) return; const F=C.o.filter(i=>!C.listos.has(i)&&!C.X.get(i).fuera&&(i===this.yo||this.G.has(i))); if(!C.listos.size||(F.length&&t-C.t<40000)) return; const T0=this.hora()+4300+500+(alAzar(1)[0]/255)*3900; this.R.todos({t:'salida',id:C.id,T0}); this._salida(T0); }
  _salida(T0){ const C=this.C; C.T0=T0; C.fase='cuenta'; for(const [i,X] of C.X) if(i!==this.yo&&!this.G.has(i)) X.fuera=true; if(C.X.has(this.yo)&&this.J.estado==='vuelo'){ this.J.son.di('Pilotos, armad. Salida con el tono, en menos de cinco segundos'); } this.oye('carrera'); }
  // el piloto se sale de la carrera
  _retira(){ const C=this.C; if(!C||C.fase==='fin') return; const X=C.X.get(this.yo); if(X&&!X.fin&&!X.fuera){ X.fuera=true; this.R.todos({t:'fuera',id:C.id}); this.quieto=null; this._acaba(); this.oye('orden'); } }
  termina(){ if(this.mando_&&this.C&&this.C.fase!=='fin'){ this.R.todos({t:'cierra',id:this.C.id}); this._cierra(); } }
  _cierra(){ const C=this.C; for(const X of C.X.values()) if(!X.fin) X.fuera=true; this._acaba(); }
  _acaba(){ const C=this.C; if(!C||C.fase==='fin'||(C.fase==='carga'&&[...C.X.values()].some(X=>!X.fuera))) return; if([...C.X.values()].every(X=>X.fin||X.fuera)){ C.fase='fin'; this.quieto=null; this.oye('carrera'); } this.oye('orden'); }
  // orden de la carrera: los que han llegado, por tiempo; los demás, por huecos pasados y, a igualdad, por quién pasó antes el último
  orden(){ const C=this.C; if(!C) return []; const L=C.o.map((id,i)=>{ const X=C.X.get(id); return {id,i,X,n:X.T.length}; }); return L.sort((a,b)=>{ const f=(b.X.fin?1:0)-(a.X.fin?1:0); if(f) return f; if(a.X.fin) return a.X.fin.T-b.X.fin.T; const r=(a.X.fuera?1:0)-(b.X.fuera?1:0); return r||b.n-a.n||(a.n?(a.X.T[a.n-1]||0)-(b.X.T[b.n-1]||0):0)||a.i-b.i; }); }
  _pos_(id){ return this.orden().findIndex(x=>x.id===id)+1; }
  // paso del propio dron: t es el instante en el reloj de la página
  paso(ev,t){ if(!this.hay) return; const C=this.C; if(ev.vuelta&&this.J.limpia&&!this.J.auto){ const m=this.mejor; if(!m||ev.vuelta<m){ this.mejor=ev.vuelta; this._anuncia(); this.oye('orden'); } } if(!this.corriendo||C.fase!=='corre') return; const X=C.X.get(this.yo),n=this.J.carrera.parc.length-1,T=Math.round((this.hora(t)-C.T0)*10)/10; if(X.fin||T<0) return; X.T[n]=T; this.R.todos({t:'paso',id:C.id,n,T}); this._delante(n,T,ev.t);
    if(ev.fin){ X.fin={T,mv:Math.min(...this.J.carrera.tiempos)}; C.tMeta=C.tMeta||performance.now(); this.R.todos({t:'meta',id:C.id,T,mv:X.fin.mv}); this._acaba(); } this.oye('orden'); }
  // diferencia con el que va justo delante, al pasar por el mismo hueco; y, si se va primero, con el primero que pase detrás
  _delante(n,T,te){ let m=null; for(const [id,X] of this.C.X) if(id!==this.yo&&X.T[n]!==undefined&&X.T[n]<=T&&(!m||X.T[n]>m.T)) m={id,T:X.T[n]}; this.dif=m?{v:(T-m.T)/1000,id:m.id,t:performance.now()}:null; this.ult=m?null:{n,T}; }
  _tras(id,n){ const u=this.ult,X=this.C.X.get(id); if(u&&u.n===n&&X&&X.T[n]>u.T){ this.dif={v:(u.T-X.T[n])/1000,id,t:performance.now()}; this.ult=null; } }
  // volver a la última puerta durante la carrera: dos segundos quieto en ella. Antes del tono, a la parrilla
  vuelve(){ const J=this.J,C=J.carrera,t=performance.now(); if(!this.corriendo||this.C.X.get(this.yo).fin) return false; if(this.C.fase!=='corre'||C.t0===null){ J._empieza(); return true; } const g=J.P.puertas[(C.sig-1+J.P.puertas.length)%J.P.puertas.length],p=J.enPuerta(g); this.quieto={h:t+ESPERA_PUERTA,p:[...p,g.yaw]}; J.limpia=false; J.pa=null; J.nR++; J.N.M._sim_move(p[0],p[1],p[2],g.yaw,0); return true; }
  // palancas: hasta el tono, el gas no llega a los motores; recolocado en una puerta, el dron espera quieto en el aire
  palancas(c,t){ const C=this.C; if(!this.corriendo) return c; const q=this.quieto&&t<this.quieto.h; if(!q&&C.fase==='corre'&&this.hora(t)>=C.T0) return c; const o=this.cc||(this.cc=new Float32Array(16)); o.set(c); o[2]=988; if(q) o[0]=o[1]=o[3]=1500; return o; }
  frena(N,t){ const q=this.quieto; if(!q) return; if(t>=q.h||!this.corriendo){ this.quieto=null; return; } N.M._sim_move(q.p[0],q.p[1],q.p[2],q.p[3],0); }

  // ---------------------------------------------------------------- parrilla: sitios libres alrededor de la salida, los mismos en todos los ordenadores
  _rejilla(){ const J=this.J,s=J.salida,T=J.T; if(this.kRej===J.kEsc) return this.rej; const f=[Math.cos(s[3]),Math.sin(s[3])],l=[-f[1],f[0]],O=T.puertas.concat(T.estructuras||[]).map(g=>[g.x,g.y,-Math.sin(g.yaw||0),Math.cos(g.yaw||0),1.1*Math.max(1,J.escala)]).concat(T.objetos.filter(o=>o.k!=='parrilla').map(o=>[o.x,o.y,0,0,.1])),R=[];
    for(const a of [0,-1.5]) for(const b of [0,1.15,-1.15,2.3,-2.3,3.45,-3.45]){ const x=s[0]+f[0]*a+l[0]*b,y=s[1]+f[1]*a+l[1]*b; if(O.every(([ox,oy,ux,uy,h])=>{ const dx=x-ox,dy=y-oy,u=Math.max(-h,Math.min(h,dx*ux+dy*uy)); return Math.hypot(dx-ux*u,dy-uy*u)>.75; })) R.push([x,y,s[2],s[3],Math.abs(b)-a*1.2]); }
    R.sort((a,b)=>a[4]-b[4]); while(R.length<TOPE_SALA) R.push([s[0]-f[0]*1.5*R.length,s[1]-f[1]*1.5*R.length,s[2],s[3],0]); this.kRej=J.kEsc; return this.rej=R; }
  lugar(){ if(!this.hay||!this.J.T) return null; const R=this._rejilla(),L=this.C&&this.C.fase!=='fin'&&this.C.X.has(this.yo)?this.C.o:this.gente.map(g=>g.id); return R[Math.max(0,L.indexOf(this.yo))%R.length].slice(0,4); }
  // la moqueta de salida se dibuja donde despega cada uno
  _mat(){ const J=this.J,M=J.M; if(!M||!J.salida) return; if(!M.mat0||this.kMat!==J.kEsc){ this.kMat=J.kEsc; M.mat0=M.mat; } const l=this.lugar(); M.mat=M.mat0&&(l?[l[0],l[1],l[3]]:M.mat0); }

  // ---------------------------------------------------------------- cada fotograma y cada cuarto de segundo
  cuadro(ts){ if(!this.hay) return; const J=this.J,C=this.C,t=performance.now(),v=J.estado==='vuelo'; if(C&&C.fase==='cuenta'&&this.hora()>=C.T0){ C.fase='corre'; if(v&&C.X.has(this.yo)) J.son.tono(1000,.75,.3); this.oye('carrera'); }
    if((v&&t-(this.tP||0)>23)||((J.estado==='pausa'||J.estado==='menu')&&t-(this.tP||0)>400&&this.pub)){ this.tP=t; this._publica(v); } }
  _publica(v){ const J=this.J,s=J.N.estado(),T=this.hora(v&&J.tw?J.tw:performance.now()),u=this.pv,k=u&&T-u.T>4&&T-u.T<90?1000/(T-u.T):0,a=k?[0,1,2].map(i=>Math.max(-150,Math.min(150,(s[3+i]-u.v[i])*k))):[0,0,0]; this.pv={T,v:[s[3],s[4],s[5]]}; const q=!!(this.quieto&&performance.now()<this.quieto.h); this.pub=v;
    const b=Pose.mete({f:(s[42]?1:0)|(v?2:0)|(q?4:0)|(J.nR&1?8:0),s:this.seq++,T,p:[s[0],s[1],s[2]],q:[s[6],s[7],s[8],s[9]],v:v&&!q?this.pv.v:[0,0,0],a:v&&!q?a:[0,0,0],w:v&&!q?[s[10],s[11],s[12]]:[0,0,0],r:v?(Math.abs(s[13])+Math.abs(s[14])+Math.abs(s[15])+Math.abs(s[16]))/4:0,n:J.carrera.parc.length}); for(const [id,x] of this.G) if(x.ok) this.R.suelta(id,b); }
  _tic(){ const t=performance.now(),J=this.J; this.kt=(this.kt||0)+1; for(const [id] of this.G) if(this.kt%(t-this.t0<8000||!this.sinc?2:6)===0||(id===this.anf&&this.muestras.length<8)) this._pregunta(id);
    if(this.rango>=1e6&&t-this.t0>7000&&this.anf===this.yo&&this.R.C&&this.R.C.vivos){ this.rango=1000; this.sinc=true; } this._anuncia(); if(this.kAnf!==this.anf){ this.kAnf=this.anf; this.muestras=[]; this.oye('cambia'); } if(this.mando_&&this.rango<1e6){ this.sinc=true; const k=JSON.stringify(this.conf())+(J.cfg.pistas.some(t=>t.id===J.cfg.pista)?J.kEsc:''); if(k!==this.kMando){ this.kMando=k; this._mandaConf(); this.oye('cambia'); } } else { this.kMando=null; if(this.kConf&&!this.mando_&&!this.cargando&&!J.ocupado&&JSON.stringify(this.conf())!==JSON.stringify(this.kConf)){ this.oye('aviso','La pista y las condiciones las elige quien organiza la sala'); this._aplica(this.kConf); } }
    if(this.kGente!==(this.kGente=this.gente.map(g=>g.id).join()+(this.C&&this.C.id+this.C.fase))) this._mat(); const C=this.C; if(C){ if(C.fase==='carga') this._reparte(); if(C.fase==='corre'&&C.tMeta&&t-C.tMeta>90000&&this.mando_) this.termina(); if(C.fase!=='fin'&&J.estado==='menu'&&C.listos.has(this.yo)) this._retira(); } }
  // los drones de los demás en este instante, con lo que hace falta para dibujarlos y oírlos
  rivales(tpag){ if(!this.hay) return []; const T=this.hora(tpag),L=[]; for(const [id,x] of this.G){ if(!x.ok||!x.R.b) continue; const p=x.R.en(T); if(p.edad>2500&&x.est===1||p.edad>30000) continue; if(!(x.R.b.f&2)&&x.est===0) continue; L.push({id,x,...p,rpm:x.R.b.r,vivo:!!(x.R.b.f&2)&&p.edad<700}); } return L; }
}
if(typeof module!=='undefined') module.exports={Sala,Rival,Pose};
