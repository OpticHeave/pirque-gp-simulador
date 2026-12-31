// Perfiles de imagen. «hdzero»: ajustado a un DVR de la HDZero Nano 90 V2 (277 fotogramas): curva de tono, nivel medio de la exposición, negros, velo,
// caída de luz hacia los bordes y rapidez de la exposición; «limpia»: sin procesado de cámara
//   curva [a,b,c,d,e]: y=x(ax+b)/(x(cx+d)+e)   obj: nivel medio que busca la exposición   vel: parte del camino que recorre en cada fotograma
'use strict';
var ISP={
  hdzero:{vw:960,vh:720,maxmov:90,nmov:40,curva:[2.3,.03,2.22,.59,.14],gan:1,sat:1.25,rojos:.55,velado:.2,ca:.0016,nitidez:.42,blando:.55,velo:.045,vin:.62,circ:1.02,circk:.85,obj:.43,vel:.2,tope:6,con:.948,neg:[.006,.006,.008],ruido:.014},
  limpia:{vw:1440,vh:1080,maxmov:90,nmov:40,curva:[2.51,.03,2.43,.59,.14],gan:1,sat:1.18,velado:.015,ca:0,nitidez:.12,blando:0,velo:.03,vin:.4,circ:1.2,circk:0,obj:.43,vel:.08,tope:6,con:1,neg:[0,0,0],ruido:0}
};
if(typeof module!=='undefined') module.exports={ISP};
