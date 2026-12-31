// Planos inclinados y pisos: cubo en picado, torre negra desde arriba y su piso intermedio. Se lanza el dron con posición y velocidad puestas a mano y se
// mira qué toca antes, durante y después del plano.   node test/inclinados.cjs DRON
const fs=require('fs'),path=require('path'),S=path.join(__dirname,'..')+'/',G=globalThis,vm=require('vm');
const NU=path.resolve(S,process.env.NUCLEO||'core/build_wasm'),createSim=require(NU+'/sim.js'),{Nucleo}=require(S+'app/src/nucleo.js'); Object.assign(G,require(S+'app/src/drones.js'),require(S+'app/src/tasas.js'));
const carga=f=>vm.runInThisContext(fs.readFileSync(path.resolve(S+'app/src',f),'utf8').replace(/^'use strict';/m,''),{filename:f}); vm.runInThisContext('var module;'); carga('malla.js');
vm.runInThisContext(fs.readFileSync(S+'app/src/render.js','utf8').split('var Motor3D')[0].replace("'use strict';",'')); carga('estructuras.js'); carga(process.env.PISTA||'pista.js');
(async()=>{
  const k=process.argv[2]||'STB5',D=DRONES[k],N=await Nucleo.crea(createSim,fs.readFileSync(NU+'/sim.wasm')),semi=D.p.arm_y+PALAS[D.palas[0]].p.p_d/2;
  const T=JSON.parse(fs.readFileSync(S+'assets/pistas.json')).find(t=>t.id==='xibalba'),P=vm.runInThisContext('construyePista')(T,{escala:.78}),g=n=>P.puertas[T.puertas.findIndex(p=>p.n===n)],dq=vm.runInThisContext('enMarco');
  await N.prepara({p:{...D.p,...PALAS[D.palas[0]].p,rho:1.138,damage:1},cli:require(S+'app/src/cli.js').cliDeDron(fs.readFileSync(S+'assets/cli/'+D.cli+'.txt','latin1'),D.p),cols:P.col,sale:[-6,0,.05,0]});
  N.reinicia([-7.4567,3.2109,.08765,0],1); const H=N.M.HEAPF32; let o=-1; for(let i=0;i<H.length-12;i++) if(Math.abs(H[i]+7.4567)<1e-5&&Math.abs(H[i+1]-3.2109)<1e-5&&Math.abs(H[i+2]-.08765)<1e-5&&H[i+3]===0&&H[i+4]===0){ o=i; break; }
  const lanza=(n,F,u,q,v,dur=.35,antes=.6)=>{ const p0=dq([F.x,F.y,F.z],F,u,q,-antes),s0=[8,-8,.05,0]; N.reinicia(s0,1); const c=[1500,1500,988,1500,988,2012,988,988,988,988,988,988,988,988,988,988],rc=()=>{ for(let i=0;i<16;i++) N.rc(i,c[i]); };
    for(let i=0;i<500;i++){ const s=N.estado(),t=i/500; if(t>.25) c[4]=2012; if(t>.4) c[2]=988+1024*Math.max(.05,Math.min(.8,.24+(1.2-s[2])*.25-s[5]*.14)); rc(); N.paso(16); }
    const h=N.M.HEAPF32,pit=Math.max(-.9,Math.min(1.0,-F.inc*.8)),cy=Math.cos(F.yaw/2),sy=Math.sin(F.yaw/2),cp=Math.cos(pit/2),sp=Math.sin(pit/2); h.set([...p0,...F.n.map(x=>x*v),0,0,0,cy*cp,-sy*sp,cy*sp,sy*cp],o); c[2]=1300;
    let cruza=null,ev=[],ant=-1,hon=-9; for(let i=0;i<dur*1000;i++){ rc(); N.paso(8); const z=N.estado(),d=(z[0]-F.x)*F.n[0]+(z[1]-F.y)*F.n[1]+(z[2]-F.z)*F.n[2]; hon=Math.max(hon,d); if(cruza===null&&d>0) cruza=i; const g70=z[70]||0; if((g70>.3||z[34]>.5)&&(ev.length===0||i-ev[ev.length-1][0]>30)){ ev.push([i,d.toFixed(2),`${(g70>.3?'tela '+g70.toFixed(0)+' g':'tubo o suelo '+z[34].toFixed(1)+' m/s')} con ${z[34]>.5?z[35]:z[71]}`]); } }
    console.log(`${k} ${n}: cruza el plano a los ${cruza} ms, llega a ${hon.toFixed(2)} m; ${ev.length?ev.map(e=>`a ${e[1]} m del plano, ${e[2]}`).join('; '):'no toca nada'}`); };
  const c1=g(2),tn=g(27),p2=g(28),ip=1.15; lanza('cubo 1, por el centro',c1,0,ip,12); lanza('cubo 1, pala 5 cm dentro de la tela de un lado',c1,.70-semi+.05,ip,12); lanza('cubo 1, por el canto de atrás',c1,0,.30+semi-.06,12); lanza('cubo 1, contra el tubo de un lado',c1,.98-D.p.arm_y,ip,12);
  lanza('torre negra, por el centro en picado',tn,0,1,8,.6); lanza('torre negra, en picado hasta el suelo',tn,.2,1,16,.6); lanza('torre negra, salida por el piso 2',p2,0,.9,9,.3); lanza('torre negra, piso 1 entero',g(29),0,.85,10,.5,.8); lanza('ventana de la torre 2',g(14),0,.95,10,.12); lanza('puerta de salida',g(0),0,.95,14);
  process.exit(0);
})();
