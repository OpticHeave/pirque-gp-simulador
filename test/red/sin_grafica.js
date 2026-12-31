// el simulador entero sin tarjeta gráfica: Betaflight, física, carrera, sala y menús de verdad; lo único que no hace es dibujar. Para poder tener varios a la vez en un ordenador cualquiera
if(!navigator.gpu) Object.defineProperty(navigator,'gpu',{value:{}});
for(const k of Object.getOwnPropertyNames(Motor3D.prototype)) if(k!=='constructor'&&Object.getOwnPropertyDescriptor(Motor3D.prototype,k).value) Motor3D.prototype[k]=()=>null;
Object.assign(Motor3D.prototype,{async init(cv,pk,op){ Object.assign(this,{cv,pk,op,err:[],arb:[],grupos:[],dv:[],gpu:[0,0,0],B:GPUB,ts:false,ligero:0,vp:[1,1,0,0],estacion:'invierno',IW:0,IH:0}); },tam(w,h){ this.IW=w; this.IH=h; },_buf:()=>({destroy(){}}),async cielo(){},async hornea(p){ if(p) p(1); },cuadro(st){ this.st=st; this.vp=[this.cv.width*.7,this.cv.height,this.cv.width*.15,0]; }});
var GPUB=window.GPUBufferUsage||{VERTEX:32,INDEX:16}; Juego.prototype.tantea=async()=>{};
