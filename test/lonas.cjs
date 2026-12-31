// Lonas cerradas de las torres: se lanza el dron contra una pared de lonas (posición y velocidad puestas a mano) y se mide cuánto se hunde la tela,
// con cuántos g frena, a qué velocidad vuelve, si la atraviesa y si gana energía.   node test/lonas.cjs DRON [km/h]      NUCLEO=carpeta compara con otra versión
const fs=require('fs'),path=require('path'),S=path.join(__dirname,'..')+'/',G=globalThis,vm=require('vm');
const NU=path.resolve(S,process.env.NUCLEO||'core/build_wasm'),createSim=require(NU+'/sim.js'),{Nucleo}=require(S+'app/src/nucleo.js'); Object.assign(G,require(S+'app/src/drones.js'),require(S+'app/src/tasas.js'));
const carga=f=>vm.runInThisContext(fs.readFileSync(path.resolve(S+'app/src',f),'utf8').replace(/^'use strict';/m,''),{filename:f}); vm.runInThisContext('var module;'); carga('malla.js');
vm.runInThisContext(fs.readFileSync(S+'app/src/render.js','utf8').split('var Motor3D')[0].replace("'use strict';",'')); carga('estructuras.js'); carga(process.env.PISTA||'pista.js');
(async()=>{
  const k=process.argv[2]||'STB5',vels=process.argv[3]?[+process.argv[3]]:[12,30,50,80],D=DRONES[k],N=await Nucleo.crea(createSim,fs.readFileSync(NU+'/sim.wasm')),m=D.p.mass; const E=s=>.5*m*(s[3]**2+s[4]**2+s[5]**2)+m*9.794*s[2];
  const T={id:'t',real:1,puertas:[],objetos:[],estructuras:[0,2].flatMap(z=>[0,2].map(y=>({k:'mod',x:0,y,yaw:0,z,t:'lona',e:0,c:0})))}; const col=vm.runInThisContext('construyePista')(T,{escala:.78}).col;
  await N.prepara({p:{...D.p,...PALAS[D.palas[0]].p,rho:1.138,damage:1},cli:require(S+'app/src/cli.js').cliDeDron(fs.readFileSync(S+'assets/cli/'+D.cli+'.txt','latin1'),D.p),cols:col,sale:[-6,0,.05,0]});
  // dónde guarda el núcleo la posición: se busca un punto que no puede salir por casualidad
  N.reinicia([-7.4567,3.2109,.08765,0],1); const H=N.M.HEAPF32; let o=-1; for(let i=0;i<H.length-12;i++) if(Math.abs(H[i]+7.4567)<1e-5&&Math.abs(H[i+1]-3.2109)<1e-5&&Math.abs(H[i+2]-.08765)<1e-5&&H[i+3]===0&&H[i+4]===0){ o=i; break; } if(o<0) throw Error('no encuentro el estado');
  const casos=[['centro',0,1],['a 30 cm del poste',.7,1],['a 25 cm del tubo de abajo, piso 2',0,2.25],['esquina de arriba',.75,3.75],['poste compartido',1,1.2],['de refilón, 30°',0,1,30],['de refilón, 60°',-.5,1,60]];
  for(const kmh of vels) for(const [n,y0,z0,ang] of casos.filter(c=>!process.argv[4]||c[0]===process.argv[4])){ N.reinicia([-6,0,.05,0],1); const c=[1500,1500,988,1500,988,2012,988,988,988,988,988,988,988,988,988,988]; const rc=()=>{ for(let q=0;q<16;q++) N.rc(q,c[q]); };
    for(let i=0;i<700;i++){ const s=N.estado(),t=i/500; if(t>.25) c[4]=2012; if(t>.5) c[2]=988+1024*Math.max(.05,Math.min(.8,.24+(1.2-s[2])*.25-s[5]*.14)); rc(); N.paso(16); }
    const h=N.M.HEAPF32,v=kmh/3.6,a=(ang||0)*Math.PI/180,inc=Math.min(60,kmh*.8)*Math.PI/180; const d=.7; const cy=Math.cos(a/2),sy=Math.sin(a/2),cp=Math.cos(inc/2),sp=Math.sin(inc/2);
    h.set([-d*Math.cos(a),y0-d*Math.sin(a),z0,v*Math.cos(a),v*Math.sin(a),0,0,0,0,cy*cp,-sy*sp,cy*sp,sy*cp],o); c[1]=1500+512*Math.min(1,inc*57.3/60);
    let toca=0,e0=0,gm=0,x1=-9,pasa=false,gan=0,sale=0,malo=false,ang1=0,tel=0,vf=0; for(let i=0;i<1500;i++){ const t=i/1000; if(toca&&t-toca>.12){ c[1]=1500; c[2]=1350; } rc(); const ea=E(N.estado()); N.paso(8); const z=N.estado(); if(!Number.isFinite(z[0]+z[3]+z[10]+z[13])){ malo=true; break; } if(!toca&&z[70]>.05){ toca=t; e0=ea; } if(toca){ gm=Math.max(gm,z[70]); x1=Math.max(x1,z[0]); if(z[70]>.05) tel=t-toca; if(z[0]>.8) pasa=true; gan=Math.max(gan,t-toca<.25?E(z)-e0:0); sale=Math.min(sale,t-toca<.5?z[3]:0); vf=Math.hypot(z[3],z[4]); if(t-toca>.6) break; } }
    console.log(`${k} ${kmh} km/h ${n}: ${toca?`${gm.toFixed(0)} g, el centro pasa ${(x1*100).toFixed(0)} cm del plano, contacto ${(tel*1000).toFixed(0)} ms, vuelve a ${(-sale*3.6).toFixed(0)} km/h, energía ganada ${gan.toFixed(2)} de ${e0.toFixed(0)} J${pasa?' ATRAVIESA':''}`:'sin tocar'}${malo?' NO FINITO':''}`); }
  process.exit(0);
})();
