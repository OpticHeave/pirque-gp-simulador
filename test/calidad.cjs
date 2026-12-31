// Calidad automática: se simula la gráfica (cuánto tarda cada fotograma según la resolución y el dibujo) y se comprueba a qué escalón se llega al arrancar y en vuelo.
//   node test/calidad.cjs
const fs=require('fs'),vm=require('vm'),S=__dirname+'/../app/src/'; let RELOJ=0;
const nada=()=>{},g={console,performance:{now:()=>RELOJ},navigator:{userAgent:'Windows Chrome/160'},location:{hash:''},GPUTextureUsage:{RENDER_ATTACHMENT:16},Math,module:undefined,sessionStorage:{d:{},setItem(k,v){ this.d[k]=v; },getItem(k){ return this.d[k]||null; },removeItem(k){ delete this.d[k]; }},localStorage:{getItem:nada,setItem:nada},setTimeout,addEventListener:nada};
g.window=g; vm.createContext(g); g.lenteDe=()=>({}); g.REAL=.78; vm.runInContext(fs.readFileSync(S+'equipo.js','utf8')+';\n'+fs.readFileSync(S+'juego.js','utf8')+';\n_graf={n:"Intel UHD",t:"integrada"}; globalThis.X={Juego,ESCALONES,FIJOS,apuntaCaida,pon:n=>{ _graf={n,t:"propia"}; }};',g);
const {Juego,ESCALONES,FIJOS}=g.X; let mal=0; const ok=(c,t)=>{ if(!c) mal++; console.log((c?'bien ':'MAL  ')+t); };
// v: ms de gráfica a 1440×1080 con todo; r: parte que depende de la resolución
function hace(v,r=.75,cal='auto',ts=true){
  const J=Object.create(Juego.prototype); Object.assign(J,{cfg:{calidad:cal},oye:{},fr:[],nc:0,cv:{width:1600,height:1000},cola:0}); const cuesta=()=>{ const e=J.M.IH/1080,l=J.M.ligero; return v*(r*e*e*(J.lineas<1600?.93:1)+(1-r))*[1,.8,.7][l]; };
  J.M={ts,IW:1440,IH:1080,ligero:0,tam(w,h){ this.IW=w; this.IH=h; },dev:{createTexture:()=>({destroy:nada}),queue:{onSubmittedWorkDone:async()=>{ RELOJ+=J.cola+1; J.cola=0; }}}}; J.pinta=()=>{ RELOJ+=.4; J.cola+=cuesta(); }; J.cuesta=cuesta; J.guarda=nada; J.talla(); return J;
}
// vuela s segundos en una pantalla de hz
function vuela(J,s,hz=60,cpu=2){ let n=0; const T=1000/hz,fin=RELOJ+s*1000; while(RELOJ<fin){ const c=J.cuesta(),t=Math.ceil(Math.max(c,cpu)/T-1e-9)*T; RELOJ+=t; J.nc++; J.fr.push([t,cpu*.6,cpu*.4,c,c*.8,c*.1]); if(J.fr.length>240) J.fr.shift(); J._calidad(); n++; } return n/s; }
(async()=>{
  { const J=hace(9000),t0=RELOJ; await J.tantea(); ok(J.iE===ESCALONES.length-1&&RELOJ-t0<20000,`sin gráfica de verdad (9 s por fotograma): directo al último escalón, tanteo de ${((RELOJ-t0)/1000).toFixed(0)} s`); }
  for(const [v,r] of [[3,.75],[6.4,.75],[11,.75],[18,.75],[30,.75],[30,.55],[60,.75],[60,.6],[110,.75],[200,.75]]){ const J=hace(v,r),t0=RELOJ; await J.tantea(); const c=J.cuesta(),i=J.iE||0; ok(c<=14.5||i===ESCALONES.length-1,`gráfica de ${v} ms (${r}): escalón ${i} (${J.M.IW}×${J.M.IH}, ligero ${J.M.ligero}), ${c.toFixed(1)} ms, tanteo de ${((RELOJ-t0)/1000).toFixed(1)} s`); if(v<=11) ok(i===0,'   una gráfica que llega no pierde calidad'); }
  { g.X.pon('Apple M5'); const J=hace(6.4); await J.tantea(); ok(!J.iE&&RELOJ>=0&&J.M.IW===1440,'Mac con chip de Apple: no se tantea y sale a 1440×1080'); const f=vuela(J,60); ok(!J.iE&&f>59,`   y en vuelo se queda ahí (${f.toFixed(0)} fps)`); const K=hace(30); await K.tantea(); vuela(K,20); ok(K.cuesta()<16.7,`Mac viejo (30 ms), sin tanteo: en vuelo acaba en el escalón ${K.iE}, ${K.cuesta().toFixed(1)} ms`); g.X.pon('Intel UHD'); }
  for(const ts of [true,false]) for(const v of [20,35,90]){ const J=hace(v,.75,'auto',ts); const t0=RELOJ; let t=0; while(J.cuesta()>16.7&&t<40&&(J.iE||0)<ESCALONES.length-1){ vuela(J,.5); t+=.5; } ok(t<=(v>30?6:14),`sin tanteo y ${v} ms${ts?'':' (sin reloj de gráfica)'}: en vuelo tarda ${t} s en quedarse a gusto, escalón ${J.iE}, ${J.cuesta().toFixed(1)} ms`); }
  { const J=hace(6); vuela(J,10,60,40); ok(!J.iE,'procesador lento y gráfica de sobra: no se toca la imagen'); }
  { const J=hace(30); await J.tantea(); const i=J.iE; J.M.ts=true; const f0=J.cuesta; J.cuesta=()=>f0()*.45; vuela(J,6); J._ajusta(); ok(J.iE===i-1,`si luego va sobrada, al volver a la salida recupera un escalón (${i} → ${J.iE})`); }
  { g.X.apuntaCaida(); const J=hace(5,.75,'alta'); await J.tantea(); ok(J.cfg.calidad==='auto'&&J.M.ligero===1,`tras caerse la gráfica arranca con el dibujo ligero (${J.M.IW}×${J.M.IH})`); const K=hace(5); await K.tantea(); ok(!K.iE,'   y a la siguiente ya no'); }
  for(const k in FIJOS){ const J=hace(200,.75,k); await J.tantea(); ok(!J.iE,`elegida a mano «${k}»: ${J.M.IW}×${J.M.IH}, ligero ${J.M.ligero}, hasta ${J.lineas} líneas`); }
  console.log(mal?`FALLAN ${mal}`:'todo bien'); process.exit(mal?1:0);
})();
