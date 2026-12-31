// ¿Vuela igual una versión que otra mientras no se toca nada? Mismas palancas en los dos núcleos y se comparan los estados bit a bit.
//   node test/identico.cjs CARPETA_DEL_OTRO_NUCLEO [segundos=12]
const fs=require('fs'),path=require('path'),S=path.join(__dirname,'..')+'/',otro=path.resolve(process.argv[2]),seg=+process.argv[3]||12,{Nucleo}=require(S+'app/src/nucleo.js'),{DRONES,PALAS}=require(S+'app/src/drones.js');
(async()=>{
  const carga=async d=>Nucleo.crea(require(d+'/sim.js'),fs.readFileSync(d+'/sim.wasm')),A=await carga(path.resolve(S+'core/build_wasm')),B=await carga(otro); let mal=0,n=0;
  for(const k in DRONES) for(const pala of DRONES[k].palas) for(const viento of [0,6]){ const D=DRONES[k],o={p:{...D.p,...PALAS[pala].p,rho:1.138,damage:1,gust:viento?1:0,wind_x:viento,wind_y:viento/3},cli:require(S+'app/src/cli.js').cliDeDron(fs.readFileSync(S+'assets/cli/'+D.cli+'.txt','latin1'),D.p),cols:[],sale:[0,0,.05,0]};
    for(const N of [A,B]){ await N.prepara(o); N.reinicia([0,0,.05,0],1); N.M._sim_seed(5); } let r=7; const az=()=>(r=(r*16807)%2147483647)/2147483647,c=new Float32Array(16).fill(988); c[0]=c[1]=c[3]=1500; c[5]=2012; let dif=-1,obj=[1500,1500,1300,1500],zm=0;
    for(let i=0;i<seg*1000&&dif<0;i++){ const t=i/1000; if(t>.25) c[4]=2012; if(t>.5){ if(i%150===0) obj=[1500+(az()-.5)*700,1500+(az()-.5)*700,1250+az()*600,1500+(az()-.5)*500]; const q=t<1.6?[1500,1500,1650,1500]:obj; for(let j=0;j<4;j++) c[j]+=(q[j]-c[j])*.03; }
      for(const N of [A,B]){ for(let q=0;q<16;q++) N.rc(q,c[q]); N.paso(8); } const a=A.estado(),b=B.estado(); zm=Math.max(zm,a[2]); for(let j=0;j<61;j++) if(!Object.is(a[j],b[j])){ dif=t; break; } }
    n++; if(dif>=0) mal++; console.log(`${k} ${pala} viento ${viento}: ${dif<0?'idéntico':'cambia a los '+dif.toFixed(3)+' s'} (sube hasta ${zm.toFixed(0)} m)`); }
  console.log(mal?`${mal} de ${n} cambian`:`las ${n} combinaciones, idénticas`); process.exit(mal?1:0);
})();
