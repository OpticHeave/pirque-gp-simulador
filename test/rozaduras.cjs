// Rozaduras y choques contra telas, tubos y banderas. El piloto automático lleva el dron recto a la velocidad pedida, se le pone delante una puerta
// o una bandera colocada al centímetro y, como una persona, tarda un cuarto de segundo en reaccionar: mientras, las palancas siguen como estaban. Se mide
// lo que hace el golpe en ese cuarto de segundo y, después, si el piloto recupera la línea.
//   node test/rozaduras.cjs DRON [km/h=45] [escala=1] [filtro]      NUCLEO=carpeta y PISTA=archivo comparan con otra versión
const fs=require('fs'),path=require('path'),S=path.join(__dirname,'..')+'/',G=globalThis,vm=require('vm'),NU=path.resolve(S,process.env.NUCLEO||'core/build_wasm');
const createSim=require(NU+'/sim.js'),{Nucleo}=require(S+'app/src/nucleo.js'); Object.assign(G,require(S+'app/src/drones.js'),require(S+'app/src/tasas.js')); vm.runInThisContext('var module;');
const mete=(t,f)=>vm.runInThisContext(t.replace(/^'use strict';/m,''),{filename:f}),lee=f=>fs.readFileSync(path.resolve(S+'app/src',f),'utf8'); mete(lee('malla.js'),'malla'); mete(lee('render.js').split('var Motor3D')[0],'render'); mete(lee('estructuras.js'),'estructuras'); mete(lee(process.env.PISTA||'pista.js'),'pista'); mete(lee('piloto.js'),'piloto');
(async()=>{
  const k=process.argv[2]||'STB5',V=+(process.argv[3]||45)/3.6,esc=+(process.argv[4]||1),fil=process.argv[5]||'',D=DRONES[k],R=PALAS[D.palas[0]].p.p_d/2,semi=D.p.arm_y+R,Piloto=vm.runInThisContext('Piloto');   // semi: del centro a la punta de la pala
  const N=await Nucleo.crea(createSim,fs.readFileSync(NU+'/sim.wasm'));
  const T={id:'x',puertas:[{k:'p',x:0,y:0,z:0,yaw:0,w:1.6,h:2.56,s:0}],objetos:[{k:'bandera',x:0,y:30,z:0,yaw:Math.PI/2,h:2.85,s:0}]},P=vm.runInThisContext('construyePista')(T,{escala:esc}),g=P.puertas[0],C=P.col,pr=C.filter(c=>c[1]===100),bd=C.filter(c=>c[1]===60);
  const man=pr.find(c=>c[0]===3&&c[7]>c[6]&&c[3]>0),tra=pr.find(c=>c[0]===3&&c[6]>c[7]),pos=pr.find(c=>c[0]===0&&Math.abs(c[2]-c[5])<.01&&Math.abs(c[3]-c[6])<.01&&c[3]>0),ban=bd.find(c=>c[0]===3),mas=bd.find(c=>c[0]===0);
  const borde=man[3]-man[6],alto=tra[4]-tra[7],zm=+process.env.ALTURA||Math.min(1.1,alto*.6),f=(x,n=6,d=1)=>x.toFixed(d).padStart(n);
  // cada caso: punto de la puerta (y, z) o de la bandera por el que pasaría el centro del dron
  const B=(y,z)=>['b',y,z],A=(y,z)=>['p',y,z],by=ban[3]+ban[5]; const casos=[['no toca',A(0,zm)],['manga: 1 cm de pala',A(borde-semi+.01,zm)],['manga: 3 cm de pala',A(borde-semi+.03,zm)],['manga: media pala',A(borde-semi+R,zm)],['manga: hasta el motor',A(borde-D.p.arm_y,zm)],['manga: medio dron',A(borde,zm)],['manga: dron entero',A(borde+semi,zm)],
    ['poste: con la pala',A(pos[3]-semi+.02,zm)],['poste: con el brazo',A(pos[3]-D.p.arm_y,zm)],['poste: de frente',A(pos[3],zm)],
    ['faldón: roza por arriba',A(0,alto-D.p.arm_x*.75)],['faldón: medio dron',A(0,alto+.02)],['faldón: de lleno',A(0,tra[4]+tra[7]*.3)],['tubo de arriba',A(0,g.h-.02)],
    ['bandera: el borde',B(by+semi-.04,ban[4])],['bandera: media tela',B(ban[3]+ban[5]*.2,ban[4])],['mástil: con el brazo',B(mas[3]-D.p.arm_y,ban[4]*.45)],['mástil: de frente',B(mas[3],ban[4]*.45)]].filter((c,i)=>!i||c[0].includes(fil));
  // HONDO=1,3,6.5… (cm): en vez de esos casos, un barrido de cuánto se mete el dron en la manga, en el faldón y en la bandera. ALTURA (m): por dónde le da a la manga
  if(process.env.HONDO){ casos.length=1; const inc=Math.min(.6,V/12.5*.27*(D.p.mass<.3?1.2:1)),zt=(D.p.arm_x+R)*Math.sin(inc)+.03; for(const e of process.env.HONDO.split(',').map(x=>x/100)) for(const c of [['manga',A(borde-semi+e,zm)],['faldón',A(0,alto-zt+e)],['bandera',B(by+semi-e,ban[4])]]) if(c[0].includes(fil)) casos.push([c[0]+' '+(e*100).toFixed(1)+' cm',c[1]]); }
  await N.prepara({p:{...D.p,...PALAS[D.palas[0]].p,rho:1.138,damage:1,gust:0,wind_x:0,wind_y:0},cli:require(S+'app/src/cli.js').cliDeDron(fs.readFileSync(S+'assets/cli/'+D.cli+'.txt','latin1'),D.p),cols:[],sale:[0,0,.05,0]}); const M=N.M; N.reinicia([0,0,.05,0],1); M._sim_seed(5);
  // recta: sube, acelera durante 2,6 s y sigue a velocidad constante
  const z0=3,ta=Math.max(1.6,V/7),xa=V*ta/2,L={salida:{entra:0,T:[1.2,ta],p:[[0,0,.05],[0,0,z0]],v:[[0,0,0],[0,0,0]],a:[[0,0,0],[0,0,0]]},T:[6,6],p:[[xa,0,z0],[xa+6*V,0,z0]],v:[[V,0,0],[V,0,0]],a:[[0,0,0],[0,0,0]]};
  const J={N,D,salida:[0,0,.05,0],parametros:()=>({...D.p,...PALAS[D.palas[0]].p})},pil=new Piloto(J,L); const PASO=8,HZ=8000/PASO;
  const corre=(dur,mira,a=1e9,b=1e9)=>{ const Q=[]; let quieto=null; for(let i=0;i<dur*HZ;i++){ const t=N.t,s=N.estado(); let c=pil.canales(s,t); if(i>=a&&i<b){ c=quieto||(quieto=c.slice()); c[0]=c[1]=c[3]=1500; } for(let q=0;q<16;q++) N.rc(q,c[q]); N.paso(PASO); const e=N.estado(); Q.push(Array.from(e.subarray(0,61))); if(mira) mira(e); } return Q; };
  corre(1.2+ta+1.6); const foto=M.HEAPU8.slice(),jp={tau:pil.tau,int:pil.int,ie:pil.ie.slice(),t0:pil.t0,ta:pil.ta,c:pil.c.slice()},vuelve=()=>{ M.HEAPU8.set(foto); Object.assign(pil,{tau:jp.tau,int:jp.int,ie:jp.ie.slice(),t0:jp.t0,ta:jp.ta}); pil.c.set(jp.c); };
  vuelve(); let lib=corre(2.4); const v0=lib[100][3],i0=lib.findIndex(s=>s[0]>lib[0][0]+Math.max(2,V*.15)),p0=lib[i0],ia=i0-Math.round((D.p.arm_x+R)/V*HZ)-2,ib=ia+Math.round(.25*HZ); vuelve(); lib=corre(2.4,null,ia,ib); const ang=(a,b)=>2*Math.acos(Math.min(1,Math.abs(a[6]*b[6]+a[7]*b[7]+a[8]*b[8]+a[9]*b[9])))*180/Math.PI;
  console.log(`${k} a ${(v0*3.6).toFixed(0)} km/h, inclinado ${(Math.asin(2*(p0[6]*p0[8]+p0[7]*p0[9]))*57.3).toFixed(0)}°; puerta de ${(2*g.w).toFixed(2)} × ${g.h.toFixed(2)} con paso de ${(2*borde).toFixed(2)} × ${alto.toFixed(2)} m`);
  console.log('caso                      avisa  pierde  desvío    pico  girado  cabeceo/alabeo/guiñada  rpm mín  ¿pasa? (m/s, m/s, cm, g, °, °/s)');
  for(const [n,[q,y,z]] of casos){ const cc=(q==='b'?bd:pr).map(c=>{ const e=c.slice(),o=[p0[0],p0[1]-y,p0[2]-z]; for(let j=0;j<3;j++){ e[2+j]+=o[j]; if(c[0]===0) e[5+j]+=o[j]; } return e; });
    vuelve(); if(n!=='no toca') for(const c of cc) M._sim_col_add(...c.slice(0,12),c[12]||0); M._sim_cols_build(); let gol=0,g70=0; const H=corre(2.4,e=>{ gol=Math.max(gol,e[34]); g70=Math.max(g70,e[70]||0); },ia,ib); let pico=0,gi=[0,0,0],rpm=9,an=0;
    const i1=ib; for(let i=0;i<i1;i++){ const s=H[i],r=lib[i]; pico=Math.max(pico,Math.hypot(s[39]-r[39],s[40]-r[40],s[41]-r[41])/9.81); an=Math.max(an,ang(s,r)); for(let j=0;j<3;j++) gi[j]=Math.max(gi[j],Math.abs(s[10+j]-r[10+j])*57.3); for(let j=0;j<4;j++) rpm=Math.min(rpm,Math.abs(s[13+j])/Math.abs(r[13+j])); }
    const e=H[i1-1],r=lib[i1-1],vm0=Math.min(...H.slice(i0-20,i1).map(s=>s[3])),fin=H[H.length-1],z1=Math.min(...H.map(s=>s[2])),pasa=e[0]>p0[0]+.3; const lej=Math.hypot(fin[1]-lib[H.length-1][1],fin[2]-lib[H.length-1][2]),bien=pasa&&fin[42]&&lej<1.2&&Math.hypot(fin[10],fin[11],fin[12])<6;
    console.log(n.padEnd(24),f(gol),f(v0-vm0),f(Math.hypot(e[1]-r[1],e[2]-r[2])*100),f(pico,7),f(an,7,0),(gi[1].toFixed(0)+' / '+gi[0].toFixed(0)+' / '+gi[2].toFixed(0)).padStart(23),(rpm*100).toFixed(0).padStart(6)+' %   ',(pasa?'pasa':'NO PASA')+(bien?', sigue la trazada':z1<.12?', al suelo':fin[42]?', a '+lej.toFixed(1)+' m':', desarmado')); }
  process.exit(0);
})();
