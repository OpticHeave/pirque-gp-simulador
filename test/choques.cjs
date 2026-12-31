// Choques contra lo que hay en la pista: llega en modo Angle a la velocidad pedida y comprueba que ni atraviesa, ni gana energía, ni se rompe el cálculo
const fs=require('fs'),path=require('path'),S=path.join(__dirname,'..')+'/',G=globalThis,vm=require('vm');
const NU=path.resolve(S,process.env.NUCLEO||'core/build_wasm'),createSim=require(NU+'/sim.js'),{Nucleo}=require(S+'app/src/nucleo.js'); Object.assign(G,require(S+'app/src/drones.js'),require(S+'app/src/tasas.js'));
const carga=f=>vm.runInThisContext(fs.readFileSync(path.resolve(S+'app/src',f),'utf8').replace(/^'use strict';/m,''),{filename:f}); vm.runInThisContext('var module;'); carga('malla.js');
vm.runInThisContext(fs.readFileSync(S+'app/src/render.js','utf8').split('var Motor3D')[0].replace("'use strict';",'')); carga('estructuras.js'); carga(process.env.PISTA||'pista.js');
(async()=>{
  const k=process.argv[2]||'STB5',D=DRONES[k],N=await Nucleo.crea(createSim,fs.readFileSync(NU+'/sim.wasm')); const T=JSON.parse(fs.readFileSync(S+'assets/pistas.json')).find(t=>t.id==='gp2'),si=JSON.parse(fs.readFileSync(S+'assets/sitio.json')),P=vm.runInThisContext('construyePista')(T,{escala:1});
  const g=P.puertas.find(p=>p.k==='p'),l=[-g.n[1],g.n[0]]; const C=si.col,tr=C.filter(c=>c[0]===0&&c[1]===4&&Math.hypot(c[2],c[3])<60).sort((a,b)=>b[8]-a[8])[0],ho=C.filter(c=>c[0]===2&&c[4]-c[7]<2.5&&Math.hypot(c[2],c[3])<60)[0],mu=C.filter(c=>c[0]===1&&c[7]>1.2&&Math.hypot(c[2],c[3])<60)[0];
  // objetivo [x,y,z], rumbo de llegada
  const casos=[['poste de puerta',[g.x+l[0]*(g.w-.2),g.y+l[1]*(g.w-.2),1.2],g.yaw],['travesaño',[g.x,g.y,2.4],g.yaw]]; if(tr) casos.push(['tronco',[tr[2],tr[3],1.4],2]); if(ho) casos.push(['copa',[ho[2],ho[3],Math.max(1.5,ho[4])],1]); if(mu) casos.push(['muro',[mu[2],mu[3],Math.min(1.6,mu[4]+mu[7]*.5)],mu[9]]); casos.push(['suelo',null,0]);
  const E=(s,m)=>.5*m*(s[3]**2+s[4]**2+s[5]**2)+m*9.794*s[2];
  // «ganada»: respecto a la energía de justo antes del golpe; los tubos ceden y devuelven parte de lo que guardan, pero nunca más
  for(const inc of [25,55]) for(const [n,o,yaw] of casos){
    const d=(inc>40?26:14)+(+process.env.MUEVE||0)/100,f=[Math.cos(yaw),Math.sin(yaw)],s0=o?[o[0]-f[0]*d,o[1]-f[1]*d,.05,yaw]:[0,0,.05,yaw]; let cols=si.col.concat(P.col); // solo queda en el camino lo que se quiere golpear
    cols=cols.filter(c=>{ const x=(c[2]-s0[0])*f[0]+(c[3]-s0[1])*f[1],y=-(c[2]-s0[0])*f[1]+(c[3]-s0[1])*f[0]; const r=Math.max(c[5]||0,c[6]||0,c[8]||0); return o?(Math.hypot(c[2]-o[0],c[3]-o[1])<2.2||Math.abs(y)>4+r&&x<d||x>d-2):false; });
    await N.prepara({p:{...D.p,...PALAS[D.palas[0]].p,rho:1.138,damage:1},cli:require(S+'app/src/cli.js').cliDeDron(fs.readFileSync(S+'assets/cli/'+D.cli+'.txt','latin1'),D.p),cols,sale:s0}); N.reinicia(s0,1); const zo=o?o[2]:3; let I=0,v0=null,golpe=null,e0=0,t0=0,ganada=0,malo=false,hondo=0,ult=null;
    const m=D.p.mass; for(let i=0;i<500*9;i++){ const s=N.estado(),t=i/500; const c=[1500,1500,988,1500,988,2012,988,988,988,988,988,988,988,988,988,988]; if(t>.3) c[4]=2012; if(t>.5&&!golpe){ const ez=zo-s[2]; I=Math.max(-.2,Math.min(.3,I+ez*.002*.25)); const inc2=Math.min(1,Math.max(0,(t-1.4)/.5))*inc; const u=.22/Math.max(.45,Math.cos(inc2*Math.PI/180))+ez*.16-s[5]*.09+I; c[2]=988+1024*Math.max(.03,Math.min(1,u)); c[1]=1500+512*Math.min(1,inc2/60*1.0); if(!o&&t>2.6){ c[1]=2012; c[2]=1500; } }
      else if(golpe&&t-t0<.6) c[2]=1300; for(let q=0;q<16;q++) N.rc(q,c[q]); const v=Math.hypot(s[3],s[4],s[5]); if(!golpe) v0=v; const ea=E(s,m); N.paso(16); const z=N.estado(); if(!Number.isFinite(z[0]+z[3]+z[10]+z[13])){ malo=true; break; } if(z[34]>1&&t>1&&!golpe){ golpe=[z[34],z[35]]; t0=t; e0=ea; } if(golpe&&t-t0<.03) ganada=Math.max(ganada,E(z,m)-e0); if(golpe) hondo=Math.min(hondo,z[2]); ult=z.slice(0,70); if(golpe&&t-t0>3) break; }
    const s=ult; let pasa=''; if(o&&golpe){ const x=(s[0]-o[0])*f[0]+(s[1]-o[1])*f[1]; pasa=`queda a ${x.toFixed(1)} m del obstáculo`; }
    console.log(`${k} ${inc}° ${n}: llega a ${(v0*3.6).toFixed(0)} km/h, ${golpe?`golpe ${golpe[0].toFixed(1)} m/s con ${golpe[1]}`:'SIN GOLPE'}, energía ganada ${ganada.toFixed(2)} J de ${e0.toFixed(1)}, ${pasa}, z ${s[2].toFixed(2)} (mín ${hondo.toFixed(2)}), v final ${Math.hypot(s[3],s[4],s[5]).toFixed(1)}${malo?' NO FINITO':''}`); }
  process.exit(0);
})();
