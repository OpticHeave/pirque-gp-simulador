// Curvas de rates de Betaflight (fc/rc.c): grados por segundo según el recorrido de la palanca, -1..1
'use strict';
const TIPOS_TASA=['BETAFLIGHT','RACEFLIGHT','KISS','ACTUAL','QUICK'];
function tasa(tipo,rc,sr,ex,x){
  const a=Math.abs(x); ex/=100;
  switch(tipo){
    case 'BETAFLIGHT':{ let r=rc/100; if(r>2) r+=14.54*(r-2); const y=ex?x*a**3*ex+x*(1-ex):x; let w=200*r*y; if(sr) w*=1/Math.max(.01,Math.min(1,1-a*sr/100)); return w; }
    case 'RACEFLIGHT':{ let w=(1+.01*(ex*100)*(x*x-1))*x*10*rc; return w*(1+a*sr*.01); }
    case 'KISS':{ const s=1/Math.max(.01,Math.min(1,1-a*sr/100)),y=(x**3*ex+x*(1-ex))*rc/1000; return 2000*s*y; }
    case 'QUICK':{ let r=rc*2,m=Math.max(sr*10,r); const y=x*a**3*ex+x*(1-ex),c=(m/r-1)/(m/r); return x*r/Math.max(.01,Math.min(1,1-a*c))*(ex?Math.abs(y/x||1):1); }
    default:{ const e=a*(x**5*ex+x*(1-ex)),c=rc*10,m=Math.max(0,sr*10-c); return x*c+m*e; } } // ACTUAL
}
// cómo enseña cada tipo el Configurador: nombre de las tres casillas, lo que vale una unidad de las de la CLI y hasta dónde llega; y los valores que pone al elegirlo
const CASILLAS={BETAFLIGHT:[['RC Rate',.01,255],['Super Rate',.01,100],['RC Expo',.01,100]],RACEFLIGHT:[['Rate',10,200],['Acro+',1,255],['Expo',1,100]],KISS:[['RC Rate',.01,255],['Rate',.01,99],['RC Curve',.01,100]],
  ACTUAL:[['Center Sensitivity',10,200],['Max Rate',10,200],['Expo',.01,100]],QUICK:[['RC Rate',.01,255],['Max Rate',10,200],['Expo',.01,100]]},TASAS_SERIE={BETAFLIGHT:[100,70,0],RACEFLIGHT:[37,80,50],KISS:[100,70,0],ACTUAL:[7,67,0],QUICK:[100,67,0]};
const TOPE_TASA=1998;
// palanca que da una velocidad de giro (inversa por bisección)
function palanca(f,w){ const s=w<0?-1:1; w=Math.abs(w); let a=0,b=1; if(f(1)<=w) return s; for(let i=0;i<22;i++){ const m=(a+b)/2; if(f(m)<w) a=m; else b=m; } return s*(a+b)/2; }
if(typeof module!=='undefined') module.exports={tasa,palanca,TIPOS_TASA,TOPE_TASA,CASILLAS,TASAS_SERIE};
