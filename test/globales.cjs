// nombres globales repetidos entre los guiones de la página
const fs=require('fs'),S=__dirname+'/../app/src/',G=/GUIONES='([^']+)'/.exec(fs.readFileSync(S+'../build.py','utf8'))[1].split(' '),V={}; let m=0;
for(const g of G){ const t=fs.readFileSync(S+g+'.js','utf8'); for(const x of t.matchAll(/^(const|let|class|function|async function|var) +([\s\S]*?)$/gm)){ const n=x[1].endsWith('function')||x[1]==='class'?[x[2].match(/^\w+/)[0]]:[x[2].match(/^[\w$]+/)&&x[2].match(/^[\w$]+/)[0]]; for(const k of n) if(k){ if(V[k]&&!(V[k][1]==='var'&&x[1]==='var')){ m++; console.log('repetido',k,V[k],g); } V[k]=[g,x[1]]; } } }
console.log(G.length,'guiones,',Object.keys(V).length,'nombres,',m,'repetidos');
