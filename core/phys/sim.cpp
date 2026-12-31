// Simulador FPV Pirque GP: dinámica del dron acoplada paso a paso (8 kHz) con Betaflight. GPL v3.
// Ejes: mundo x este, y norte, z arriba. Cuerpo FLU: x delante, y izquierda, z arriba.
#include "rotor.hpp"
#include "../bfplat/simfpv.h"
#include <cstdint>
#include <vector>

namespace fpv {
struct V3 { float x=0,y=0,z=0; };
static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline V3& operator+=(V3&a,V3 b){a.x+=b.x;a.y+=b.y;a.z+=b.z;return a;}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float len(V3 a){return std::sqrt(dot(a,a));}
struct Q4 { float w=1,x=0,y=0,z=0; };
static inline Q4 qmul(Q4 a,Q4 b){return{a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z,a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w};}
struct M3 { V3 cx,cy,cz; V3 mul(V3 v)const{return cx*v.x+cy*v.y+cz*v.z;} V3 tmul(V3 v)const{return{dot(cx,v),dot(cy,v),dot(cz,v)};} };
static inline M3 mat(Q4 q){ const float w=q.w,x=q.x,y=q.y,z=q.z; return{{1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y)},{2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x)},{2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)}}; }

// ------------------------------------------------------------------ parámetros con nombre (los lee la interfaz)
#define PARAMS \
 X(mass,0.495f) X(ixx,997e-6f) X(iyy,1126e-6f) X(izz,1695e-6f) \
 X(arm_x,0.06682f) X(arm_y,0.06682f) X(rotor_z,0.012f) X(cg_x,0.f) X(props_out,1.f) \
 X(cda_x,0.0052f) X(cda_y,0.0070f) X(cda_z,0.0104f) X(cp_x,0.f) X(cp_z,0.004f) X(blockage,0.955f) \
 X(m_kv,1950.f) X(m_rm,0.056f) X(m_lc,5.0f) X(m_isat,200.f) X(m_i0,0.9f) X(m_poles,14.f) X(m_jbell,1.9e-6f) X(m_mass,0.0333f) X(m_rth,0.9f) X(m_imax,130.f) X(m_chi,0.85f) X(esc_loss,0.26f) X(esc_td,0.4f) X(esc_f,48.f) \
 X(b_cells,6.f) X(b_mah,1480.f) X(b_rcell,0.0022f) X(b_rwire,0.0045f) X(b_vfull,4.20f) X(b_charge,1.f) X(b_hv,0.f) X(aux_w,9.f) \
 X(p_d,0.1297f) X(p_pitch,0.07366f) X(p_nb,3.f) X(p_cs,1.0f) X(p_a0,-0.0778f) X(p_cla,5.389f) X(p_clmax,1.576f) X(p_cd0,0.0273f) X(p_k,0.0545f) X(p_mdd,0.62f) X(p_rex,0.0f) X(p_flex,0.0f) X(p_kap,1.126f) X(p_hub,0.13f) X(p_mass,0.0045f) X(p_width,1.f) \
 X(vib_g,0.10f) X(vib_f0,179.f) X(vib_z,0.05f) X(gyro_noise,0.05f) X(gyro_aaf,258.f) \
 X(rho,1.13f) X(wind_x,0.f) X(wind_y,0.f) X(gust,0.f) X(propwash,1.f) X(vrs_loss,0.45f) X(damage,0.f) \
 X(body_r,0.026f) X(body_top,0.045f) X(body_bot,0.019f) X(body_front,0.050f) X(body_back,0.055f) \
 X(imu_hz,8000.f) X(ground_z,0.f) X(gravity,9.794f) X(rc_delay_ms,0.f) X(b_tamb,24.f) X(b_heat,233.f) X(tela,1.f) X(chorro_x,0.9f) X(chorro_y,1.8f) X(pw_amp,0.262f) X(pw_len,16.5f) X(pw_lado,1.37f) X(pw_mu,2.35f) X(pw_xa,-0.10f) X(pw_xb,0.77f) X(pw_base,0.017f)
enum Pid {
#define X(n,d) P_##n,
PARAMS
#undef X
P_COUNT };
static float P[P_COUNT] = {
#define X(n,d) d,
PARAMS
#undef X
};
static const char *PN[P_COUNT] = {
#define X(n,d) #n,
PARAMS
#undef X
};
#define PP(n) P[P_##n]

// ------------------------------------------------------------------ azar reproducible
static uint32_t rs = 0x9E3779B9u;
static inline uint32_t rnd(){ rs ^= rs<<13; rs ^= rs>>17; rs ^= rs<<5; return rs; }
static inline float uni(){ return (rnd()>>8)*(1.0f/16777216.0f); }
static inline float gauss(){ return (uni()+uni()+uni()+uni()+uni()+uni()-3.0f)*1.4142f; }

// ------------------------------------------------------------------ obstáculos
// tipo 0 cápsula (a,b,r) · 1 caja orientada (c, semiejes, giro z) · 2 follaje (elipsoide c, radios, densidad) · 3 panel de tela (como caja, blando) · 4 cilindro vertical (tronco)
// · 5 lona cerrada, cosida por los cuatro lados (r, cuánto sube por metro su borde de arriba). Las cajas y las telas llevan sus ejes (x normal, y a la izquierda, z hacia arriba dentro del plano): giro z y, si hace falta, inclinación
// soft: rigidez respecto a un muro (1). Por debajo de RIG el obstáculo cede. En una tela (tipo 3), soft son sus kg/m² y r dice hacia dónde queda el borde
// suelto: ±1, ±2 o ±3 para x, y o z de la caja (el otro canto es el que va cosido al poste, al travesaño o al mástil)
constexpr int NPT = 9+32;                                            // puntos del dron que tocan las telas: 9 del cuerpo y 8 del borde de cada hélice
struct Collider { int type, id; V3 a, b; float r; float yaw; float soft; float mu;
    V3 ex{1,0,0}, ey{0,1,0}, ez{0,0,1}; bool incl=false;
    V3 u{}; bool suelto=false;                                       // tubo: cuánto lo tiene apartado el dron; suelto, si ya se le ha escurrido
    uint64_t ult=0; int8_t lado[NPT]={}; bool tira[NPT]={}; };       // tela: último paso con el dron cerca, a qué lado de ella está cada punto y si la va empujando
constexpr float RIG = 0.6f;
static std::vector<Collider> cols;
constexpr float CELL = 4.0f; constexpr int GN = 128;                 // rejilla de 512 m
static std::vector<int> grid[GN*GN];
static void cAABB(const Collider &c, float &x0,float &y0,float &x1,float &y1)
{
    if (c.type==0||c.type==4){ x0=std::min(c.a.x,c.b.x)-c.r; x1=std::max(c.a.x,c.b.x)+c.r; y0=std::min(c.a.y,c.b.y)-c.r; y1=std::max(c.a.y,c.b.y)+c.r; }
    else if (c.incl) { const float ex=std::fabs(c.ex.x)*c.b.x+std::fabs(c.ey.x)*c.b.y+std::fabs(c.ez.x)*c.b.z, ey=std::fabs(c.ex.y)*c.b.x+std::fabs(c.ey.y)*c.b.y+std::fabs(c.ez.y)*c.b.z; x0=c.a.x-ex; x1=c.a.x+ex; y0=c.a.y-ey; y1=c.a.y+ey; }
    else { const float e = (c.type==2)?std::max(c.b.x,c.b.y):std::sqrt(c.b.x*c.b.x+c.b.y*c.b.y); x0=c.a.x-e; x1=c.a.x+e; y0=c.a.y-e; y1=c.a.y+e; }
}
static inline int gi(float v){ return std::clamp((int)std::floor(v/CELL)+GN/2,0,GN-1); }
static void buildGrid()
{
    for (auto &g : grid) g.clear();
    for (int i=0;i<(int)cols.size();i++){ float x0,y0,x1,y1; cAABB(cols[i],x0,y0,x1,y1); const float mg=cols[i].soft<RIG?1.0f:0.5f; x0-=mg;y0-=mg;x1+=mg;y1+=mg;
        for (int a=gi(x0);a<=gi(x1);a++) for (int b=gi(y0);b<=gi(y1);b++) grid[b*GN+a].push_back(i); }
}

// ------------------------------------------------------------------ estado
struct Motor { float om=0, i=0, duty=0, T=0, Q=0, vi=0, temp=25, phase=0, turb=0, turb2=0, tl[2]={0,0}, tl2[2]={0,0}, dmg=0; int dir=1, cmdRep=0, lastCmd=0; float strike=0; };
struct Wake { V3 p, v; float w=0, r=0, age=9; };
constexpr int NW = 96;
struct State {
    V3 pos, vel, w; Q4 q; Motor m[4];
    float soc=1, v1=0, v2=0, vb=25, ib=0, mah=0, tb=24, rk=1; double t=0; uint64_t tick=0;
    V3 gust, gustv, accB; float vbF=25;
    float gy[3][4]={}, ac[3][2]={}; float g1[3]={}, vibx[6]={};
    Wake wk[4][NW]; int wh=0; bool contact=false; float impulse=0; int hitId=-1; float hitV=0; V3 hitP;
    float maxI=0; bool held=true;
    float telaG=0; int telaId=-1, telaC=-1; float telaH=0, telaT=0, telaS=0, telaL=0; int tuboId=-1; V3 tuboU; float tuboZ=0; V3 emp; int empId=-1;   // lo que se ve y se oye de los golpes
} S;
static PropGeom geo; static RotorTable tab; static float Jtot=6e-6f, Rr=0.065f; static V3 mpos[4]; static int mspin[4];
static uint16_t rc[16]={1500,1500,988,1500,988,988,988,988,988,988,988,988,988,988,988,988};
static uint16_t rcq[64][16]; static int rcqh=0;
struct Pose { double t; V3 p; Q4 q; };
constexpr int NP = 256; static Pose hist[NP]; static int hh=0;       // 1 kHz
static float stateOut[96];

// curva de tensión en vacío por celda (LiPo; la LiHV se escala hasta su tensión de carga)
static float ocv(float s)
{
    static const float x[]={0,0.03f,0.08f,0.15f,0.3f,0.45f,0.6f,0.75f,0.88f,0.96f,1.0f};
    static const float yL[]={3.20f,3.48f,3.64f,3.71f,3.77f,3.82f,3.87f,3.98f,4.09f,4.15f,4.19f};
    static const float yH[]={3.20f,3.48f,3.62f,3.70f,3.78f,3.85f,3.93f,4.05f,4.19f,4.29f,4.34f};
    return interp(x, PP(b_hv)>0.5f?yH:yL, 11, std::clamp(s,0.0f,1.0f)) + (PP(b_hv)>0.5f?0.0f:PP(b_vfull)-4.20f);
}
// resistencia de la celda frente a la de 24 °C (Arrhenius)
static float friaR(float tc){ return std::exp(2000.f*(1.f/(273.15f+tc)-1.f/297.15f)); }
static void propInertia(PropGeom &g)
{
    // buje: 22 % de la masa; el resto, según cuerda^2 y espesor relativo de 12 % en raíz a 6 % en punta
    float a=0,b=0; const float R=g.D/2;
    for (int i=0;i<60;i++){ const float x=g.hub+(1-g.hub)*(i+0.5f)/60; const float c=interp(g.chordR,g.chordC,NCH,x), th=0.12f-0.06f*x; const float dm=c*c*th; a+=dm; b+=dm*x*x*R*R; }
    g.J = 0.78f*g.mass*b/a + 0.22f*g.mass*0.0035f*0.0035f;
}

// corriente media del motor para un ciclo dado. Tiempo muerto del puente: resta tensión solo si la corriente no cambia de signo dentro
// de cada ciclo de PWM; con poca carga el rizado cruza el cero y la pérdida desaparece: de ahí la respuesta más blanda a poco gas.
static float escCurrent(float Vb, float duty, float e0, float R, float cur, int n)
{
    const float vd = Vb*PP(esc_td)*PP(esc_f)*1e-3f*std::min(1.0f,(1-duty)*20.0f), ir = Vb*duty*(1-duty)/(4*PP(m_lc)*PP(esc_f)*1e-3f);
    for (int k=0;k<n;k++) { const float w=0.12f*ir+0.12f*std::fabs(cur)+0.05f, a=std::tanh((cur-ir)/w), b=std::tanh((cur+ir)/w);
        const float g=e0-R*cur-0.5f*vd*(a+b), dg=-R-0.5f*vd*((1-a*a)+(1-b*b))/w; cur-=std::clamp(g/dg,-20.0f,20.0f); }
    return cur;
}
// par electromagnético. La tensión que resta la conmutación no se pierde: esa energía llega al eje (menos un 15 % de pérdidas parásitas), y por
// eso a mucha corriente el motor da más par que KV × corriente. Así cuadran a la vez empuje, rpm y potencia de los ensayos de banco.
static inline float emTorque(float cur, float omE)
{
    const float Kt=60.0f/(2*PI*PP(m_kv)), Kc=0.95493f*PP(m_lc)*1e-6f*PP(m_poles)*0.5f, s=std::max(omE,0.0f);
    return Kt*cur/std::sqrt(1+(cur/PP(m_isat))*(cur/PP(m_isat))) + PP(m_chi)*Kc*cur*cur*s/(s+400.0f);
}
static float contact(const V3 &pb, const V3 &pw, const V3 &n, float pen, float k, float c, float mu, const M3 &R, V3 &F, V3 &M, float &impactMax, int id, const V3 &vo={})
{
    if (pen <= 0) return 0;
    const V3 rw = pw - S.pos; const V3 ww = R.mul(S.w);
    const V3 v = S.vel + cross(ww, rw) - vo; const float vn = dot(v,n);
    float fn = k*pen - c*vn*std::min(pen*400.0f,1.0f); if (fn < 0) fn = 0;
    const V3 vt = v - n*vn; const float vtl = len(vt);
    V3 f = n*fn; if (vtl > 1e-4f) f += vt*(-mu*fn/std::max(vtl,0.05f));
    F += f; M += R.tmul(cross(rw,f)); S.contact = true;
    if (-vn > impactMax) { impactMax = -vn; S.hitId = id; S.hitP = pw; }
    return fn;
}
// punto más cercano del obstáculo a p, normal hacia fuera y distancia con signo
static bool closest(const Collider &c, const V3 &p, V3 &q, V3 &n, float &d)
{
    if (c.type==0||c.type==4){ const V3 ab=c.b-c.a; const float t=std::clamp(dot(p-c.a,ab)/std::max(dot(ab,ab),1e-9f),0.0f,1.0f); const V3 s=c.a+ab*t; V3 e=p-s; if(c.type==4) e.z=0; const float l=len(e); if(l<1e-6f) return false; n=e*(1/l); d=l-c.r; q=s+n*c.r; return true; }
    if (c.type==1||c.type==3){ const V3 r=p-c.a; V3 l{dot(r,c.ex),dot(r,c.ey),dot(r,c.ez)};
        V3 k{std::clamp(l.x,-c.b.x,c.b.x),std::clamp(l.y,-c.b.y,c.b.y),std::clamp(l.z,-c.b.z,c.b.z)}; V3 e=l-k; float dl=len(e); V3 nl;
        if (dl>1e-6f){ nl=e*(1/dl); d=dl; }
        else { const float dx=c.b.x-std::fabs(l.x), dy=c.b.y-std::fabs(l.y), dz=c.b.z-std::fabs(l.z);
            if(dx<dy&&dx<dz){nl={l.x>0?1.f:-1.f,0,0};d=-dx;k.x=l.x>0?c.b.x:-c.b.x;} else if(dy<dz){nl={0,l.y>0?1.f:-1.f,0};d=-dy;k.y=l.y>0?c.b.y:-c.b.y;} else {nl={0,0,l.z>0?1.f:-1.f};d=-dz;k.z=l.z>0?c.b.z:-c.b.z;} }
        n=c.ex*nl.x+c.ey*nl.y+c.ez*nl.z; q=c.ex*k.x+c.ey*k.y+c.ez*k.z+c.a; return true; }
    return false;
}
static inline float comp(const V3 &v,int k){ return k==0?v.x:k==1?v.y:v.z; }
static inline V3 aLocal(const Collider &c, const V3 &p){ const V3 r=p-c.a; return {dot(r,c.ex),dot(r,c.ey),dot(r,c.ez)}; }
static inline V3 ejeCaja(const Collider &c, int k, float sg){ return (k==0?c.ex:k==1?c.ey:c.ez)*sg; }
// ¿por qué cara entra en la caja el segmento que va del centro del dron (o) al punto p? -1 si no la toca
static int caraEntrada(const Collider &c, const V3 &o, const V3 &p, float &sg)
{
    float tm=0; int k=-1; float t1=1; for (int j=0;j<3;j++){ const float a=comp(o,j), d=comp(p,j)-a, b=comp(c.b,j); if (std::fabs(d)<1e-9f){ if (std::fabs(a)>b) return -1; continue; }
        float e=(-b-a)/d, s=(b-a)/d; if (e>s) std::swap(e,s); if (e>tm){ tm=e; k=j; } t1=std::min(t1,s); }
    if (k<0||tm>t1||tm>1) return -1; sg=comp(o,k)>0?1.0f:-1.0f; return k;
}
// distancia con signo del punto p a la caja vista desde o: si el brazo ha entrado, se mide desde la cara de entrada aunque la pared sea más fina que lo que se ha hundido
static bool cercaCaja(const Collider &c, const V3 &o, const V3 &p, V3 &q, V3 &n, float &d)
{
    const V3 lp=aLocal(c,p); float sg; const int k=caraEntrada(c,aLocal(c,o),lp,sg); if (k<0) return closest(c,p,q,n,d);
    n=ejeCaja(c,k,sg); d=comp(lp,k)*sg-comp(c.b,k); q=p-n*d; return true;
}
// puntos más cercanos entre los segmentos p0-p1 y q0-q1
static void segSeg(const V3 &p0, const V3 &p1, const V3 &q0, const V3 &q1, V3 &P, V3 &Q, float &s)
{
    const V3 u=p1-p0, v=q1-q0, w=p0-q0; const float a=dot(u,u), b=dot(u,v), c=dot(v,v), d=dot(u,w), e=dot(v,w), D=a*c-b*b; float t;
    s = D>1e-10f ? std::clamp((b*e-c*d)/D,0.0f,1.0f) : 0.5f; t = c>1e-10f ? (b*s+e)/c : 0; if (t<0){ t=0; s=std::clamp(-d/std::max(a,1e-10f),0.0f,1.0f); } else if (t>1){ t=1; s=std::clamp((b-d)/std::max(a,1e-10f),0.0f,1.0f); }
    P=p0+u*s; Q=q0+v*t;
}
static float biq(float x, float *z, float fc, float dt)               // paso bajo de segundo orden (Butterworth), forma de estado
{
    const float w=2*PI*fc; // integración semiimplícita con submuestreo suficiente (fc<<fs)
    const float a=w*dt; const float d=1+1.4142f*a+a*a; const float v=(z[1]+a*w*(x-z[0]))/d; z[1]=v; z[0]+=v*dt; return z[0];
}

struct Pt { V3 p; float r; }; struct Seg { V3 a, b; float r; };
// obstáculo en el sitio al que lo ha llevado el dron
static Collider corrido(const Collider &c){ Collider d=c; if (c.type==0) { d.a+=c.u; d.b+=c.u; } return d; }
// Postes, travesaños, mástiles y conos: se doblan. Oponen la fuerza que hace falta para ponerlos en marcha más la del muelle que son (un poste de PVC de 2 m,
// unos 600 N/m cuando los codos dejan de tener juego; un mástil, como una caña clavada, cede más cuanto más arriba le den) y devuelven poca. u es donde queda la superficie, siempre fuera del dron:
// así no se atraviesan por deprisa que se llegue
static void tubo(Collider &c, const M3 &R, const Pt *pts, const Seg *segs, float dt, V3 &Fc, V3 &M, float &imp)
{
    if (S.tick-c.ult>2) { c.u={}; c.suelto=false; } c.ult=S.tick; c.u=c.u*(1-dt/0.05f); const float md=PP(mass);
    const auto mete=[&](float mx, V3 &Pm, V3 &nm) { for (int k=0;k<8;k++) { V3 A,Q; float s, rr; if (k<4) { segSeg(S.pos+R.mul(segs[k].a),S.pos+R.mul(segs[k].b),c.a+c.u,c.b+c.u,A,Q,s); rr=segs[k].r; } else { A=S.pos+R.mul(pts[k-4].p); V3 B; segSeg(A,A+V3{0,0,1e-5f},c.a+c.u,c.b+c.u,B,Q,s); rr=pts[k-4].r; }
            const V3 e=A-Q; const float l=len(e), pe=c.r+rr-l; if (pe>mx&&l>1e-6f){ mx=pe; Pm=Q+e*(c.r/l); nm=e*(1/l); } } return mx; };                  // lo que se mete en el tubo la parte del dron que más se mete
    V3 P,n; if (c.suelto) { c.u={}; if (mete(-1.0f,P,n)>-0.01f) return; c.suelto=false; }   // se escurrió y ha vuelto a su sitio: no cuenta hasta que el dron lo deja libre
    float pen=0;
    for (int it=0;it<2;it++) { V3 Pm,nm; const float mx=mete(0,Pm,nm); if (mx<=0) break; c.u+=nm*(-mx); P=Pm; n=nm; pen=mx; }
    if (pen<=0) { if (dot(c.u,c.u)<1e-10f) c.u={}; return; }
    const bool mastil=c.soft<0.08f; const float z=std::max(0.35f,P.z-std::min(c.a.z,c.b.z)), K=mastil?std::min(1400.0f*c.soft/(z*z*z),1200.0f):2000.0f*c.soft, x=std::max(0.0f,-dot(c.u,n));
    const V3 rw=P-S.pos, v=S.vel+cross(R.mul(S.w),rw); const float vn=dot(v,n), ida=std::clamp(0.5f-vn/0.8f,0.0f,1.0f);                       // al volver empuja menos: la tela, los codos y el suelo se quedan la energía
    const float fn=contact({},P,n,1.0f,(27.0f*c.soft*9.8f*md*std::min(1.0f,x/0.012f)+K*x*std::min(1.0f,mastil?1.0f:x/0.2f))*(0.12f+0.88f*ida),0,c.mu,R,Fc,M,imp,c.id);
    S.tuboId=c.id; S.tuboU=c.u; S.tuboZ=P.z; S.emp+=n*(-fn*dt); S.empId=c.id; if (len(c.u)>(mastil?std::min(0.5f*z,0.55f):c.soft<0.2f?0.30f:0.9f)) c.suelto=true;   // se dobla tanto que el dron se escurre
}
// Telas: hojas cosidas por un canto (la manga al poste, el faldón al travesaño, la bandera al mástil) y sueltas por el otro. El dron las aparta como una
// cortina: le cuesta acelerar la tela y el aire que se mueve con ella y, cuando la hoja ya no da de sí para seguirlo, se le escurre por el borde y pasa. Rozar
// el borde mueve unos gramos; meterse junto al poste arrastra la hoja entera y la enreda en las palas
static void tela(Collider &c, int ic, const M3 &R, const Pt *pts, float dt, V3 &Fc, V3 &M)
{
    if (c.r==0) return; const int fk=std::abs((int)std::lround(c.r))-1, nk=c.b.x<c.b.y?0:1, tk=3-fk-nk; const float fs=c.r>0?1.0f:-1.0f, L=2*comp(c.b,fk), Tm=comp(c.b,tk), md=PP(mass);
    const float al=std::hypot(PP(arm_x),PP(arm_y))+Rr+0.06f; const V3 lo=aLocal(c,S.pos); if (std::fabs(comp(lo,nk))>al+L||std::fabs(comp(lo,fk))>L/2+al||std::fabs(comp(lo,tk))>Tm+al) { if (S.telaC==ic) S.telaC=-1; return; }
    if (S.tick-c.ult>2) { std::memset(c.lado,0,sizeof(c.lado)); std::memset(c.tira,0,sizeof(c.tira)); } c.ult=S.tick;
    const V3 nw=ejeCaja(c,nk,1), fw=ejeCaja(c,fk,fs), tw=ejeCaja(c,tk,1); struct En { V3 p; float w,e,s,h,g; int m; } E[NPT]; int ne=0; float em=0, t0=1e9f, t1=-1e9f, Wt=0, We=0, cub[4]={}, hm=0;
    const auto mira=[&](int j,const V3 &p,float r,float w,int m) {
        const V3 l=p-c.a; const float ln=dot(l,nw), s=L/2+dot(l,fw), t=dot(l,tw), g=ln>0?1.0f:-1.0f; const bool frente=s<L+r&&s>0.0f&&std::fabs(t)<Tm+r;
        if (!c.lado[j]) c.lado[j]=(int8_t)g;
        if (!c.tira[j]) { if (frente&&c.lado[j]*ln<r) c.tira[j]=true; else { c.lado[j]=(int8_t)g; return; } }
        const float sg=c.lado[j], h=r-sg*ln, eb=tk==2&&!c.incl?t+Tm:1e9f, e=std::clamp(std::min(L-s,eb),0.0f,L), sc=L-e;                              // también se puede salir por debajo
        if (h<=0) { c.tira[j]=false; return; } if (!frente||h>std::sqrt(std::max(0.0f,L*L-sc*sc))+r+0.03f) { c.tira[j]=false; c.lado[j]=(int8_t)g; return; }
        E[ne++]={p,w*(e+0.03f),e,sc,h,sg,m}; em=std::max(em,e); t0=std::min(t0,t); t1=std::max(t1,t); hm=std::max(hm,h); if (m>=0) cub[m]=std::max(cub[m],std::min(1.0f,e/(1.5f*Rr))); };
    for (int j=0;j<9;j++) mira(j,S.pos+R.mul(pts[j].p),pts[j].r,1.0f,-1);
    static const float CS[8]={1,0.70711f,0,-0.70711f,-1,-0.70711f,0,0.70711f};
    for (int i=0;i<4;i++) { const V3 o=S.pos+R.mul(mpos[i]); V3 d=fw*-1.0f+R.cz*dot(fw,R.cz); const float dl=len(d); if (dl<0.05f) d=R.cx; else d=d*(1/dl); const V3 q=cross(R.cz,d);   // el primer punto del borde es el que más se mete
        for (int k=0;k<8;k++) mira(9+8*i+k,o+(d*CS[k]+q*CS[(k+6)&7])*Rr,0.004f,0.35f,i); }
    if (!ne) { if (S.telaC==ic) S.telaC=-1; return; }
    for (int i=0;i<ne;i++) { Wt+=E[i].w; We+=E[i].w*(E[i].m>=0?0.6f:1.0f); }
    // masa por unidad de camino y resistencia del aire: las dos crecen con el cuadrado de la velocidad. La malla de la puerta es de PVC, casi no estira y va cosida
    // al tubo y al cabezal: un roce la aparta, pero en cuanto el dron se mete más de 4 cm tira de la costura y, a partir de 14, frena 1,8 veces más
    const float A=std::min((em+0.02f)*(t1-t0+0.05f+0.8f*em),2*L*Tm), H=std::sqrt(std::max(0.0f,em*(2*L-em)))+0.05f, rho=PP(rho), kt=PP(tela)*std::min(1.0f,std::sqrt(md/0.45f))*(fk==0?0.65f:1.0f), C=kt*A*((c.soft+0.9f*rho*(em+0.02f))/H+0.6f*rho)*(1+1.5f*em*em/(L*L))*(1+(fk==0?0.5f:0.8f)*std::clamp((em-0.04f)/0.10f,0.0f,1.0f)), Fl=kt*A*4.0f, Fs=c.soft*A*9.8f/L;   // un dron pequeño, además, arruga menos tela; la bandera, suelta por arriba y por abajo, arrastra menos que una manga
    const V3 ww=R.mul(S.w); float Ft=0;
    for (int i=0;i<ne;i++) { const En &e=E[i]; const float a=1/std::sqrt((e.s+0.04f)*(e.s+0.04f)+e.h*e.h); const V3 d=nw*(e.g*(e.s+0.04f)*a)+fw*(e.h*a), rw=e.p-S.pos, v=S.vel+cross(ww,rw); const float vn=std::max(0.0f,-dot(v,d));
        const float fn=e.w/Wt*(We/Wt)*std::min(1.0f,e.h/0.02f)*((C*vn+Fl)*vn+Fs*e.h); const V3 vt=v+d*vn; const float vl=len(vt); V3 f=d*fn; if (vl>1e-3f) f+=vt*(-c.mu*fn/std::max(vl,0.5f)); Fc+=f; M+=R.tmul(cross(rw,f)); Ft+=fn; S.emp+=f*(-dt); }
    // palas: la tela las frena según el trozo de disco que coge
    for (int i=0;i<4;i++) if (cub[i]>0) { Motor &m=S.m[i]; const float Qs=PP(tela)*4.5e4f*Jtot*cub[i]*std::sqrt(cub[i]); m.strike+=Qs; if (std::fabs(m.om)>50) { const V3 tg=cross(R.cz*(float)mspin[i],fw*-1.0f); const float tl=len(tg); if (tl>0.05f) { const V3 fk2=tg*(-Qs/(0.85f*Rr)/tl); Fc+=fk2; M+=R.tmul(cross(R.mul(mpos[i]),fk2)); } } }
    S.contact=true; S.empId=c.id; const float G=Ft/(md*9.8f); if (G>S.telaG) { S.telaG=G; S.telaId=c.id; }
    if (S.telaC<0||S.telaC==ic||hm>S.telaH) { S.telaC=ic; S.telaH=hm; S.telaT=0.5f*(t0+t1); S.telaS=L-em; S.telaL=E[0].g; }
}
#ifdef REF_TELA
#include "../../test/real/telas/red.hpp"                                 // tela de referencia para calibrar esta (test/real/telas)
#endif
// De qué lado venía un punto que llega a esta lona desde otra del mismo plano: si aquella ya lo sujetaba, el mismo. Sin esto, en la bolsa de una lona se
// pasaba por detrás del poste a la de al lado, que lo tomaba por alguien que venía del otro lado
static int8_t vecina(const Collider &c, int j, const V3 &nw, float g)
{
    for (int k : grid[gi(S.pos.y)*GN+gi(S.pos.x)]) { const Collider &d=cols[k]; if (d.type!=5||&d==&c||!d.tira[j]||S.tick-d.ult>2) continue; const float co=dot(ejeCaja(d,d.b.x<d.b.y?0:1,1),nw);
        if (std::fabs(co)>0.999f&&std::fabs(dot(d.a-c.a,nw))<0.03f) return (int8_t)(co>0?d.lado[j]:-d.lado[j]); }
    return (int8_t)g;
}
// Lona cerrada: no hay canto suelto por el que pasar. Se abomba con lo que se mete el dron, lo frena y lo devuelve con poca fuerza: casi toda la energía se queda
// en la tela y en los tubos, que ceden. Guarda kt·(80h²+400h³+1120h⁵)/a, con h lo que se hunde y a lo que da de sí, menos cuanto más cerca de un tubo; de ahí salen el
// empuje hacia fuera y el que lo lleva hacia el centro del paño
static void lona(Collider &c, int ic, const M3 &R, const Pt *pts, V3 &Fc, V3 &M)
{
    const int nk=c.b.x<c.b.y?0:1, fk=1-nk; const float L=comp(c.b,fk), Tm=c.b.z, k1=c.r, k2=1/std::sqrt(1+k1*k1), md=PP(mass), al=std::hypot(PP(arm_x),PP(arm_y))+Rr+0.06f; const V3 lo=aLocal(c,S.pos);
    if (std::fabs(comp(lo,nk))>al+1.2f||std::fabs(comp(lo,fk))>L+al||std::fabs(lo.z)>Tm+std::fabs(k1)*L+al) return;
    if (S.tick-c.ult>2) { std::memset(c.lado,0,sizeof(c.lado)); std::memset(c.tira,0,sizeof(c.tira)); } c.ult=S.tick;
    const V3 nw=ejeCaja(c,nk,1), fw=ejeCaja(c,fk,1); struct En { V3 p; float h,w,g; int m; } E[NPT]; int ne=0; float hm=0, Wt=0, cub[4]={}, borde=1e9f; V3 dc{};
    const auto mira=[&](int j,const V3 &p,float r,float w,int m) {
        const V3 l=p-c.a; const float ln=dot(l,nw), s=dot(l,fw), t=dot(l,c.ez), g=ln>0?1.0f:-1.0f, d1=L-std::fabs(s), d2=(Tm+k1*s-t)*k2, d3=Tm+t, db=std::min(d1,std::min(d2,d3)); const bool dentro=db>-std::max(0.6f*r,0.020f);   // el margen llega al eje del tubo
        if (!c.tira[j]&&(!c.lado[j]||!dentro)) c.lado[j]=vecina(c,j,nw,g);
        const float h=r-c.lado[j]*ln; if (!dentro) { c.tira[j]=false; c.lado[j]=vecina(c,j,nw,g); return; }
        if (h<=0) { c.tira[j]=false; c.lado[j]=(int8_t)g; return; } c.tira[j]=true;
        E[ne++]={p,h,w*h,(float)c.lado[j],m}; Wt+=w*h; hm=std::max(hm,h); if (db<borde) { borde=db; dc=d1<=db?fw*(s>0?-1.0f:1.0f):d2<=db?fw*(k1*k2)-c.ez*k2:c.ez; } if (m>=0) cub[m]=std::max(cub[m],std::min(1.0f,h/(0.8f*Rr))); };
    for (int j=0;j<9;j++) mira(j,S.pos+R.mul(pts[j].p),pts[j].r,1.0f,-1);
    static const float CS[8]={1,0.70711f,0,-0.70711f,-1,-0.70711f,0,0.70711f};
    for (int i=0;i<4;i++) { const V3 o=S.pos+R.mul(mpos[i]); for (int k=0;k<8;k++) mira(9+8*i+k,o+(R.cx*CS[k]+R.cy*CS[(k+6)&7])*Rr,0.004f,0.25f,i); }
    if (!ne||Wt<=0) return;
    // muelle de la tela tensa: blanda mientras da de sí la holgura y dura después, porque la malla no estira. Con el dron de 5 pulgadas, unos 36, 77 y 160 g a
    // 30, 50 y 80 km/h (la malla de muelles de test/real/telas da 35, 83 y 194)
    const float kt=std::min(1.0f,std::sqrt(md/0.45f)), a=0.35f+1.3f*std::clamp(borde,0.0f,0.5f), h3=hm*hm*hm, Fm=kt*hm*(160.0f+1200.0f*hm+5600.0f*h3)/a, Fl=borde<0.5f?kt*hm*hm*(80.0f+400.0f*hm+1120.0f*h3)*1.3f/(a*a):0.0f; float Ft=0; const V3 ww=R.mul(S.w);
    const auto pierde=[](float v){ return 0.07f+0.93f*std::clamp(0.5f-v/0.8f,0.0f,1.0f); };                                                                  // al hundirse la carga entera; al volver, un 7 %
    for (int i=0;i<ne;i++) { const En &e=E[i]; const V3 d=nw*e.g, rw=e.p-S.pos, v=S.vel+cross(ww,rw); const float vn=dot(v,d), fn=Fm*e.w/Wt*pierde(vn)+md*9.8f*0.10f*std::max(0.0f,-vn)*e.w/Wt;
        const V3 vt=v-d*vn; const float vl=len(vt); V3 f=d*fn+dc*(Fl*e.w/Wt*pierde(dot(v,dc))); if (vl>1e-3f) f+=vt*(-c.mu*fn/std::max(vl,0.5f)); Fc+=f; M+=R.tmul(cross(rw,f)); Ft+=fn; S.emp+=f*(-125e-6f); }
    for (int i=0;i<4;i++) if (cub[i]>0) S.m[i].strike+=PP(tela)*2.2e4f*Jtot*cub[i];                                                            // la pala roza la tela y se frena
    static uint64_t tk=0; static float gt=0; if (tk!=S.tick) { tk=S.tick; gt=0; } gt+=Ft/(md*9.8f);                                             // dos lonas a la vez, junto al poste: suman
    S.contact=true; S.empId=c.id; if (gt>S.telaG) { S.telaG=gt; S.telaId=c.id; } if (S.telaC==ic) S.telaC=-1;
}
// ganchos de las pruebas con vuelos reales (test/real): salida de motor impuesta y cargas de cada paso. En la aplicación no existen
#ifdef PRUEBA
static float prU[4]={-1,-1,-1,-1}, prL[48]; constexpr int NPR=40;
static inline int MANDO(int i){ return prU[i]>=0 ? (prU[i]<=0?0:48+(int)std::lround(prU[i]*1999.0f)) : bf_motor_value(i); }
#else
static inline int MANDO(int i){ return bf_motor_value(i); }
#endif
static void step()
{
    constexpr float dt = 125e-6f; const M3 R = mat(S.q); const float rho = PP(rho);
    // ---- viento con ráfagas (Dryden simplificado de baja altura)
    const float h = std::max(S.pos.z, 0.3f); const float prof = std::clamp(std::log(h/0.05f+1.0f)/std::log(10.0f/0.05f),0.2f,1.3f);
    if ((S.tick&7)==0) { const float U = std::hypot(PP(wind_x),PP(wind_y))*prof, sg = PP(gust)*0.22f*U + PP(gust)*0.05f, L = 12.0f+h*3; const float a = std::clamp((len(S.vel)+U+0.5f)/L*0.001f,0.0f,0.2f);
        S.gust.x += (gauss()*sg*std::sqrt(2/std::max(a,1e-6f)) - S.gust.x)*a; S.gust.y += (gauss()*sg*std::sqrt(2/std::max(a,1e-6f)) - S.gust.y)*a; S.gust.z += (gauss()*sg*0.6f*std::sqrt(2/std::max(a,1e-6f)) - S.gust.z)*a; }
    const V3 wind = V3{PP(wind_x)*prof,PP(wind_y)*prof,0} + S.gust;
    const V3 va = R.tmul(S.vel - wind);                                // velocidad respecto al aire, ejes cuerpo

    V3 F{}, M{}; float Ib = PP(aux_w)/std::max(S.vb,5.0f); V3 Hrot{};
    const float Ke = 60.0f/(2*PI*PP(m_kv)), Kt = Ke; const float A = PI*Rr*Rr; float Wm = 0;      // Wm: velocidad media del chorro que dejan las palas
    // ---- estela propia: partículas emitidas por cada rotor (lo que se nota como "propwash")
    static float wkAx[4], wkIn[4][2], wkSig[4];
    if ((S.tick&7)==0) {
        const float dtw = 0.001f;
        for (int i=0;i<4;i++) for (auto &p : S.wk[i]) if (p.age<0.7f){ p.age+=dtw; p.p += (p.v+wind)*dtw; const float dec=std::exp(-dtw*(2.2f+3.0f*std::max(0.0f,p.age-0.15f))); p.v = p.v*dec; p.r += 0.55f*len(p.v)*0.12f*dtw + 0.02f*dtw; if (p.p.z<0.05f){ p.p.z=0.05f; p.v.z=0; p.v=p.v*0.97f; } }
        if ((S.tick&63)==0) { const int k=S.wh; S.wh=(S.wh+1)%NW;     // cada 8 ms
            for (int i=0;i<4;i++){ Wake &p=S.wk[i][k]; const float vi=std::max(S.m[i].vi,0.0f); p.p=S.pos+R.mul(mpos[i]); p.v=R.cz*(-2.0f*vi*0.85f); p.r=Rr*0.80f; p.age=0; } }
        for (int j=0;j<4;j++){ const V3 pr=S.pos+R.mul(mpos[j]); V3 w{}; float sig=0; float nsum=0;
            for (int i=0;i<4;i++) for (auto &p : S.wk[i]) if (p.age>0.012f && p.age<0.7f){ const V3 e=pr-p.p; const float d2=dot(e,e), rr=p.r+0.6f*Rr; if (d2<4*rr*rr){ const float g=std::exp(-d2/(rr*rr)); const float a=std::min(1.0f,(p.age-0.012f)*60.0f); w += p.v*(g*a); sig += g*a*len(p.v); nsum += g*a; } }
            const float nn = std::max(1.0f, nsum); w = w*(PP(propwash)/nn); sig = sig/nn*PP(propwash);
            const V3 wb = R.tmul(w); wkAx[j] = -wb.z; wkIn[j][0]=wb.x; wkIn[j][1]=wb.y; wkSig[j]=sig*0.33f; }
    }
#ifdef PRUEBA
    for (int k=23;k<NPR;k++) prL[k]=0;
#endif
    // ---- motores, palas
    for (int i=0;i<4;i++) {
        Motor &m = S.m[i]; const int v = MANDO(i);
        // ESC: orden DShot
        if (v>0 && v<48) { if (v==m.lastCmd) m.cmdRep++; else { m.lastCmd=v; m.cmdRep=1; }
            if (m.cmdRep>=6 && std::fabs(m.om)<400) { if (v==20||v==7) m.dir=1; else if (v==21||v==8) m.dir=-1; } }
        else m.lastCmd=0;
        const float duty = v<48 ? 0.0f : (v-47)*(1.0f/2000.0f);
        m.duty = duty;
        const float omE = m.om*m.dir;                                  // velocidad en el sentido mandado
        const float Rh = PP(m_rm)*(1+0.0039f*(m.temp-25)), Reff = Rh + 0.95493f*PP(m_lc)*1e-6f*std::fabs(m.om)*PP(m_poles)*0.5f;
        float cur = 0;
        if (duty>0) {
            cur = escCurrent(S.vbF, duty, duty*S.vbF - Ke*omE, Reff, m.i, 3);
            const float il = PP(m_imax)*(omE<150?0.25f+0.75f*std::max(omE,0.0f)/150:1.0f); cur = std::clamp(cur,-il*0.6f,il); }
        m.i = cur;
        const float Qem = emTorque(cur, omE);
        const float I0 = PP(m_i0)*(0.45f+0.55f*std::fabs(m.om)*Ke/10.0f); const float Qf = Kt*I0*std::tanh(m.om*0.05f);
        // aire en el rotor
        const V3 vr = va + cross(S.w, mpos[i]);
        const float Vc = vr.z + wkAx[i]; float vx = vr.x - wkIn[i][0], vy = vr.y - wkIn[i][1], Vin = std::sqrt(vx*vx+vy*vy);
        // turbulencia: anillo de vórtices en descenso y estela propia
        const float vh = std::sqrt(std::fabs(m.T)/(2*rho*A)+1e-6f), xd = -Vc/std::max(vh,1.5f);
        const float vrs = (xd>0.35f&&xd<2.1f) ? std::sin(PI*(xd-0.35f)/1.75f)*std::exp(-(Vin*Vin)/(0.8f*vh*vh+0.5f)) : 0.0f;
        // propwash: aire revuelto en el rotor al bajar sobre la estela propia. Crece con la bajada (la mitad a 0,35 veces la inducida en estacionario, vh; entero hacia 0,8) y la velocidad de lado se lo lleva
        // (a 2,35 vh queda la mitad). Con un fondo pequeño siempre. Amplitud, tamaño de los remolinos y reparto, ajustados a los vuelos reales de MCK (notes/NOTAS.md, 26-12)
        const float s1 = std::clamp((xd-PP(pw_xa))/(PP(pw_xb)-PP(pw_xa)),0.0f,1.0f), mu = Vin/(PP(pw_mu)*std::max(vh,1.5f));
        const float sgv = vh*(PP(pw_base) + PP(pw_amp)*s1*s1*(3-2*s1)*std::clamp((1.9f-xd)/0.8f,0.0f,1.0f)/(1+mu*mu));
        const float sg = std::sqrt(sgv*sgv + wkSig[i]*wkSig[i])*PP(propwash);
        const float bw = 2*PI*std::clamp((std::fabs(Vc)+vh)/(PP(pw_len)*Rr)*0.5f,4.0f,70.0f), nz = sg*std::sqrt(2/(bw*dt)), a1 = bw*dt, a2 = std::min(1.0f,2*bw*dt);
        m.turb += (gauss()*nz - m.turb)*a1; m.turb2 += (m.turb-m.turb2)*a2;
        for (int k=0;k<2;k++) { m.tl[k] += (gauss()*nz*PP(pw_lado) - m.tl[k])*a1; m.tl2[k] += (m.tl[k]-m.tl2[k])*a2; }
        const float Vax = Vc + m.vi + m.turb2; vx += m.tl2[0]; vy += m.tl2[1]; Vin = std::sqrt(vx*vx+vy*vy);
        RotorLoads L = tab.eval(rho, m.om, Vax, Vin);
        float T=L.T*(1-PP(vrs_loss)*vrs), Q=L.Q, H=L.H, Mr=L.Mr;      // en el anillo de vórtices también cae el empuje medio
        // efecto suelo
        const float hz = std::max((S.pos + R.mul(mpos[i])).z - PP(ground_z), 0.35f*Rr);
        if (R.cz.z>0.3f && hz<4*Rr) { const float g = Rr/(4*hz); T *= std::min(1.0f/(1.0f-g*g*1.25f*R.cz.z),1.45f); }
        if (m.dmg>0) { T*=1-m.dmg; Q*=1-0.4f*m.dmg; }
        // inducida con inercia de aire (Pitt-Peters uniforme)
        const float Vt = std::sqrt(Vin*Vin+(Vc+m.vi)*(Vc+m.vi)+0.04f);
        m.vi += (T - 2*rho*A*m.vi/PP(p_kap)*Vt)/(rho*A*Rr*0.849f)*dt; m.vi = std::clamp(m.vi,-25.0f,45.0f);
        m.T=T; m.Q=Q;
        const float Qs = m.strike*std::tanh(m.om*0.02f), dom = (Qem*m.dir - Qf - Q - Qs)/Jtot; m.strike=0;
        m.om += dom*dt; if (duty==0 && std::fabs(m.om)<3) m.om=0;
        m.phase += m.om*dt; if (m.phase>2*PI) m.phase-=2*PI; else if (m.phase<0) m.phase+=2*PI;
        // calor en el cobre
        const float Cth = 0.23f*PP(m_mass)*390.0f; m.temp += (cur*cur*Rh - (m.temp-25)/(PP(m_rth)*(1.0f/(0.35f+0.05f*std::sqrt(std::fabs(m.om))))*1.6f))/Cth*dt;
        // consumo
        if (duty>0) Ib += cur>0 ? duty*cur/(1-PP(esc_loss)*(1-duty)) : 0.75f*duty*cur;
        // fuerzas sobre el dron
        const float iv = Vin>0.05f?1/Vin:0; const V3 f{-H*vx*iv,-H*vy*iv,T*PP(blockage)}; F+=f; M+=cross(mpos[i],f); Wm+=0.25f*std::fabs(Vc+2*m.vi);
#ifdef PRUEBA
        const float Wj=Vc+2*m.vi; prL[23]+=0.125f*rho*vr.x*std::fabs(Wj); prL[24]+=0.125f*rho*vr.y*std::fabs(Wj); const float kt=T/std::max(std::fabs(m.om)*Rr,20.0f); prL[25]+=kt*vx; prL[26]+=kt*vy; prL[27]+=0.5f*rho*A*Wj*std::fabs(Wj); prL[31]+=T; prL[32]+=-H*vx*iv; prL[33]+=-H*vy*iv; prL[34]+=0.125f*rho*vr.x*std::fabs(m.vi); prL[35]+=0.125f*rho*vr.y*std::fabs(m.vi);
#endif
        M.z += -mspin[i]*(Jtot*dom + Q + Qs);                           // reacción del estátor: solo el par del motor, también al golpear
        M.x += -mspin[i]*0.35f*Mr*vx*iv; M.y += -mspin[i]*0.35f*Mr*vy*iv;
        Hrot.z += mspin[i]*Jtot*m.om;
    }
    M = M - cross(S.w, Hrot);
    // ---- resistencia del cuerpo
    // De frente y de lado, los brazos, las placas y la batería van metidos en el chorro de las palas y se comportan como un plano con poca incidencia:
    // la resistencia crece con (velocidad de lado) × (velocidad del chorro). Contrastado con vuelos reales de 5" (ver notes/)
    { const float ah = PP(cda_x)*std::fabs(va.x)+PP(cda_y)*std::fabs(va.y), k = -0.5f*rho; const V3 fd{k*va.x*std::hypot(PP(chorro_x)*PP(cda_x)*Wm,ah),k*va.y*std::hypot(PP(chorro_y)*PP(cda_y)*Wm,ah),k*va.z*(ah+PP(cda_z)*std::fabs(va.z))};
      F+=fd; M+=cross(V3{PP(cp_x),0,PP(cp_z)},fd);
      M.x -= 2.5e-5f*S.w.x*PP(mass)/0.5f; M.y -= 2.5e-5f*S.w.y*PP(mass)/0.5f; M.z -= 3e-5f*S.w.z*PP(mass)/0.5f; }
    V3 Fw = R.mul(F);
#ifdef PRUEBA
    { prL[0]=F.x; prL[1]=F.y; prL[2]=F.z; prL[3]=M.x; prL[4]=M.y; prL[5]=M.z; for (int i=0;i<4;i++){ prL[6+i]=S.m[i].om; prL[10+i]=S.m[i].T; prL[14+i]=S.m[i].vi; prL[18+i]=S.m[i].i; } prL[22]=Ib; prL[28]=0.5f*rho*va.x*std::fabs(va.x); prL[29]=0.5f*rho*va.y*std::fabs(va.y); prL[30]=0.5f*rho*va.z*std::fabs(va.z); }
#endif
    // ---- choques
    S.contact=false; float imp=0; V3 Fc{}; {
        const float kk = PP(mass)*7e5f, cc = 2*0.35f*std::sqrt(kk*PP(mass)*0.45f);
        const float rr = 0.013f*(PP(arm_x)/0.066f*0.5f+0.5f);
        const float gz = PP(ground_z);
        const float bx=PP(body_front), bk=PP(body_back), br=PP(body_r);
        const Pt pts[9]={{{mpos[0].x,mpos[0].y,-0.006f},rr},{{mpos[1].x,mpos[1].y,-0.006f},rr},{{mpos[2].x,mpos[2].y,-0.006f},rr},{{mpos[3].x,mpos[3].y,-0.006f},rr},
            {{bx-br*0.6f,0,PP(body_top)*0.55f},br*0.62f},{{-bk+br*0.6f,0,PP(body_top)*0.45f},br*0.62f},{{0,0,PP(body_top)-br*0.6f},br*0.6f},{{0.030f,0,-PP(body_bot)+0.014f},0.014f},{{-0.030f,0,-PP(body_bot)+0.014f},0.014f}};
        const float ra=0.007f*(PP(arm_x)/0.066f*0.5f+0.5f); const Seg segs[4]={{pts[0].p,pts[3].p,ra},{pts[1].p,pts[2].p,ra},{pts[5].p,pts[4].p,br*0.62f},{{0,0,-PP(body_bot)+0.014f},pts[6].p,br*0.6f}};   // brazos y cuerpo
        const float reach = PP(arm_x)*1.5f+Rr+0.05f;
        if (S.pos.z-gz < reach+0.02f) for (auto &q : pts) { const V3 pw=S.pos+R.mul(q.p); const float pen=gz+q.r-pw.z; if (pen>0) contact(q.p,V3{pw.x,pw.y,gz},V3{0,0,1},pen,PP(mass)*2.5e4f*(1+pen/0.005f),PP(mass)*(170.0f+3.5e4f*std::min(pen,0.02f)),0.75f,R,Fc,M,imp,-1); }   // césped y tierra: el primer centímetro se hunde
        if (S.pos.z-gz < reach+0.02f) for (int i=0;i<4;i++) {          // palas contra el césped
            const V3 c=S.pos+R.mul(mpos[i]); const float tz=Rr*std::sqrt(std::max(0.0f,1-R.cz.z*R.cz.z)); const float pen=gz+0.004f-(c.z-tz);
            if (pen>0) { const V3 dn = tz>1e-4f ? (V3{R.cz.x*R.cz.z,R.cz.y*R.cz.z,R.cz.z*R.cz.z-1.0f})*(1/std::max(std::sqrt(1-R.cz.z*R.cz.z),1e-3f)) : V3{0,0,0}; const V3 tip=c+dn*Rr; const float p2=std::min(pen,0.02f);
                contact(mpos[i],V3{tip.x,tip.y,gz},V3{0,0,1},p2,kk*0.03f,cc*0.2f,0.5f,R,Fc,M,imp,-1); const float qs=(0.25f*Rr*kk*0.03f*p2 + 2e-5f*std::fabs(S.m[i].om))*0.6f; S.m[i].strike += qs;
                if (std::fabs(S.m[i].om)>50) { const V3 tg=cross(R.cz*(float)mspin[i],tip-c); const V3 fk=tg*(-qs/Rr/std::max(len(tg),1e-4f)); Fc+=fk; M+=R.tmul(cross(c-S.pos,fk)); } } }
        const auto &cell = grid[gi(S.pos.y)*GN+gi(S.pos.x)];
        for (int ci : cell) { const Collider &c = cols[ci];
            if (c.type==2) { const V3 e=S.pos-c.a; const float u=(e.x/c.b.x)*(e.x/c.b.x)+(e.y/c.b.y)*(e.y/c.b.y)+(e.z/c.b.z)*(e.z/c.b.z);
                if (u<1) { const float dens=c.r*std::min(1.0f,(1-u)*3.0f); const float V=len(S.vel); Fc += S.vel*(-0.5f*rho*0.030f*dens*V - 0.12f*dens*PP(mass)/0.5f); if (V>0.5f) M += V3{gauss(),gauss(),gauss()}*(0.02f*dens*std::min(V,15.0f)*PP(mass)/0.5f*0.6f);
                    for (auto &mm : S.m) mm.strike += 0.004f*dens*uni()*(Rr/0.065f)*(Rr/0.065f); S.hitId=c.id; if (dens>0.05f) S.contact=true; if (dens*V*0.15f>imp) imp=std::min(dens*V*0.15f,2.0f); }
                continue; }
#ifdef REF_TELA
            if (c.type==3||c.type==5) { telaRef(cols[ci],ci,R,pts,segs,dt,Fc,M); continue; }
#endif
            if (c.type==3) { tela(cols[ci],ci,R,pts,dt,Fc,M); continue; }
            if (c.type==5) { lona(cols[ci],ci,R,pts,Fc,M); continue; }
            V3 q,n; float d; if (!closest(c,S.pos,q,n,d) || d>reach+len(c.u)) continue;
            if (c.type==0&&c.soft<RIG) { tubo(cols[ci],R,pts,segs,dt,Fc,M,imp); if (c.suelto) continue; }
            const bool caja=c.type==1, duro=c.soft>=RIG; const float ks=0.6f*kk*c.soft, cs=cc*std::sqrt(0.6f*c.soft)*1.3f;
            if (duro&&caja) for (auto &p : pts) { const V3 pw=S.pos+R.mul(p.p); if (cercaCaja(c,S.pos,pw,q,n,d) && d<p.r) contact(p.p,q,n,p.r-d,ks,cs,c.mu,R,Fc,M,imp,c.id); }
            else if (duro) { for (int k=0;k<4;k++) { const V3 pw=S.pos+R.mul(pts[k].p); if (closest(c,pw,q,n,d) && d<pts[k].r) contact(pts[k].p,q,n,pts[k].r-d,ks,cs,c.mu,R,Fc,M,imp,c.id); }
                for (auto &g : segs) { V3 Pp,Q; float s; segSeg(S.pos+R.mul(g.a),S.pos+R.mul(g.b),c.a,c.b,Pp,Q,s); const V3 e=Pp-Q; const float l=len(e), pen=c.r+g.r-l; if (pen>0&&l>1e-6f) contact(g.a,Q+e*(c.r/l),e*(1/l),pen,ks,cs,c.mu,R,Fc,M,imp,c.id); } }
            const Collider cd=corrido(c);                              // las palas dan contra el obstáculo donde está ahora
            for (int i=0;i<4;i++) { const V3 cw=S.pos+R.mul(mpos[i]); if (!(caja?cercaCaja(cd,S.pos,cw,q,n,d):closest(cd,cw,q,n,d)) || d>Rr) continue; const V3 l=R.tmul(q-cw); const float rh=std::hypot(l.x,l.y);
                if (rh<Rr && std::fabs(l.z)<0.010f) { V3 nn=n; if (rh>1e-4f && d>0) nn=R.mul(V3{-l.x/rh,-l.y/rh,0}); const float pen=std::min(Rr-rh,0.03f), spin=S.m[i].om, kp=duro?kk*0.05f*std::min(c.soft,1.0f):9.8f*PP(mass)*20.0f*c.soft/0.02f;   // contra un tubo que cede, la pala da golpecitos y se frena
                    const float vb=dot(S.vel+cross(R.mul(S.w),q-S.pos),nn), hb=duro?1.0f:(0.05f+0.95f*std::clamp(0.5f-vb/0.8f,0.0f,1.0f))*(0.15f+0.85f*std::min(1.0f,std::fabs(spin)/600.0f))*std::min(1.0f,(0.010f-std::fabs(l.z))/0.004f);   // al salir devuelve poco, y parada apenas empuja
                    contact(mpos[i],q,nn,duro?pen:std::min(pen,0.02f),kp*hb,duro?cs*0.2f:0.0f,0.25f,R,Fc,M,imp,c.id); const float Qs=duro?0.35f*rh*kp*pen:Jtot*6e5f*c.soft*std::min(1.0f,pen/0.02f); S.m[i].strike+=Qs;
                    const V3 tg=cross(R.cz*(float)mspin[i],q-cw); const float tl=len(tg); if (tl>1e-4f && std::fabs(spin)>50) { const V3 fk=tg*(-(duro?0.35f*kp*pen:Qs/(0.85f*Rr))/tl); Fc+=fk; M+=R.tmul(cross(cw-S.pos,fk)); }
                    if (PP(damage)>0.5f && std::fabs(spin)>600) S.m[i].dmg=std::min(0.9f,S.m[i].dmg+c.soft*dt*pen*2500.0f); } } }
    }
    if (imp>S.hitV) S.hitV=imp;
    Fw += Fc;
    // ---- batería: tensión en vacío, resistencia (a 24 °C; sube con el frío) y dos ramas RC. La corriente la calienta
    { if ((S.tick&255)==0) S.rk=friaR(S.tb);
      const float n=PP(b_cells), Rc=PP(b_rcell)*n*S.rk, R0=Rc*0.62f+PP(b_rwire), R1=Rc*0.22f, R2=Rc*0.55f; const float I=std::max(Ib,-20.0f); S.ib += (I-S.ib)*0.3f;
      S.soc -= S.ib*dt/(PP(b_mah)*3.6f); if (S.soc<0) S.soc=0; S.mah += S.ib*dt/3.6f; S.v1 += (S.ib*R1-S.v1)*dt/0.12f; S.v2 += (S.ib*R2-S.v2)*dt/14.0f;
      const float vo=ocv(S.soc)*n; S.vb = std::max(vo - S.ib*R0 - S.v1 - S.v2, 0.6f*n); S.tb += ((vo-S.vb-S.ib*PP(b_rwire))*S.ib-(S.tb-PP(b_tamb))*PP(b_heat)/400.f)*dt/PP(b_heat); S.vbF += (S.vb-S.vbF)*0.35f; if (S.ib>S.maxI) S.maxI=S.ib; }
    // ---- integración
    const V3 g{0,0,-PP(gravity)}; const V3 acc = Fw*(1/PP(mass)) + g;
    const V3 I{PP(ixx),PP(iyy),PP(izz)};
    const V3 Iw{I.x*S.w.x,I.y*S.w.y,I.z*S.w.z}; const V3 tq = M - cross(S.w,Iw);
    const V3 al{tq.x/I.x,tq.y/I.y,tq.z/I.z};
    S.vel += acc*dt; S.pos += S.vel*dt; S.w += al*dt;
    { const float wl=len(S.w); if (wl>80) S.w=S.w*(80/wl); const float vl=len(S.vel); if (vl>120) S.vel=S.vel*(120/vl); }
    { const V3 d=S.w*(0.5f*dt); Q4 dq{1-0.5f*dot(d,d),d.x,d.y,d.z}; Q4 q=qmul(S.q,dq); const float n=1/std::sqrt(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z); S.q={q.w*n,q.x*n,q.y*n,q.z*n}; }
    S.accB = R.tmul(acc - g);
    // ---- sensores: giróscopo con vibración de hélices, resonancia del frame, ruido y antialias del ICM
    float vx=0,vy=0,vz=0;
    for (int i=0;i<4;i++){ const Motor &m=S.m[i]; const float f=m.om*0.15915f, a=PP(vib_g)*(f*0.01f)*(f*0.01f)*(1+12*m.dmg); const float s1=std::sin(m.phase+i*1.3f), c1=std::cos(m.phase+i*1.3f), s3=std::sin(3*m.phase+i);
        vx += a*(s1*(0.8f+0.13f*i)+0.35f*s3); vy += a*(c1*(0.8f+0.11f*(3-i))+0.30f*s3); vz += a*0.35f*(s1+0.4f*c1); }
    { const float w0=2*PI*PP(vib_f0), z=PP(vib_z); const float in[3]={vx,vy,vz}; float out[3];       // resonador de 2º orden (primer modo del frame)
      for (int k=0;k<3;k++){ float &x=S.vibx[k], &v=S.vibx[k+3]; const float a0=w0*w0*(in[k]-x)-2*z*w0*v; v+=a0*dt; x+=v*dt; out[k]=x; }
      const float D2R=0.0174533f, nz=PP(gyro_noise)*D2R*6.3f; const float gyr[3]={S.w.x+out[0]*D2R+gauss()*nz,S.w.y+out[1]*D2R+gauss()*nz,S.w.z+out[2]*D2R+gauss()*nz};
      float o[3]; for (int k=0;k<3;k++) o[k]=biq(gyr[k],S.gy[k],PP(gyro_aaf),dt); bf_set_gyro(o[0],o[1],o[2]);
      if ((S.tick&3)==0){ const float a3[3]={S.accB.x+out[1]*0.12f,S.accB.y+out[0]*0.12f,S.accB.z+out[2]*0.25f}; float b[3]; for (int k=0;k<3;k++) b[k]=biq(a3[k]+gauss()*0.15f,S.ac[k],180.0f,dt*4); bf_set_acc(b[0],b[1],b[2]); } }
    for (int i=0;i<4;i++) bf_set_erpm(i,std::fabs(S.m[i].om)*9.5493f*PP(m_poles)*0.5f,std::fabs(S.m[i].om)>12);
    if ((S.tick&15)==0) bf_set_battery(S.vb,S.ib);
    S.t += 125e-6; S.tick++;
    if ((S.tick&7)==0) { hist[hh]={S.t,S.pos,S.q}; hh=(hh+1)%NP; }
}
} // namespace fpv
using namespace fpv;
static bool usaTabla=false;
extern "C" {
int sim_param_count(){ return P_COUNT; }
const char *sim_param_name(int i){ return (i>=0&&i<P_COUNT)?PN[i]:""; }
void sim_param_set(int i,float v){ if(i>=0&&i<P_COUNT) P[i]=v; }
float sim_param_get(int i){ return (i>=0&&i<P_COUNT)?P[i]:0; }
// recalcula lo derivado: tabla de la pala, inercias, geometría
void sim_build()
{
    geo=PropGeom{}; geo.D=PP(p_d); geo.pitch=PP(p_pitch); geo.Nb=(int)PP(p_nb); geo.cs=PP(p_cs); geo.a0=PP(p_a0); geo.cla=PP(p_cla); geo.clmax=PP(p_clmax); geo.cd0=PP(p_cd0); geo.k=PP(p_k); geo.mdd=PP(p_mdd); geo.rex=PP(p_rex); geo.flex=PP(p_flex); geo.kap=PP(p_kap); geo.hub=PP(p_hub); geo.mass=PP(p_mass);
    propInertia(geo); Rr=geo.D/2; if(!usaTabla) tab.build(geo,1.19f); Jtot=geo.J+PP(m_jbell);
    const float ax=PP(arm_x), ay=PP(arm_y), z=PP(rotor_z), cx=PP(cg_x);
    mpos[0]={-ax-cx,-ay,z}; mpos[1]={ax-cx,-ay,z}; mpos[2]={-ax-cx,ay,z}; mpos[3]={ax-cx,ay,z};       // BF: 1 atrás dcha, 2 delante dcha, 3 atrás izda, 4 delante izda
    const int s = PP(props_out)>0.5f ? 1 : -1;                                                          // +1 = antihorario visto desde arriba
    mspin[0]=s; mspin[1]=-s; mspin[2]=-s; mspin[3]=s;
}
float sim_prop_inertia(){ return geo.J; }
void sim_seed(uint32_t s){ rs = s?s:1; }
void sim_place(float x,float y,float z,float yaw,float pitch)
{
    S = State{}; S.pos={x,y,z}; const float cy=std::cos(yaw/2), sy=std::sin(yaw/2), cp=std::cos(pitch/2), sp=std::sin(pitch/2);
    S.q=qmul(Q4{cy,0,0,sy},Q4{cp,0,sp,0}); S.soc=PP(b_charge); S.vb=S.vbF=ocv(S.soc)*PP(b_cells); S.tb=PP(b_tamb); S.rk=friaR(S.tb); for (auto &h:hist) h={0,S.pos,S.q}; hh=0;
}
// recoloca sin tocar batería ni reloj (volver a la salida)
void sim_move(float x,float y,float z,float yaw,float pitch)
{
    const float soc=S.soc,mah=S.mah,tb=S.tb; const double t=S.t; const uint64_t tk=S.tick; int d[4]; for(int i=0;i<4;i++) d[i]=S.m[i].dir; sim_place(x,y,z,yaw,pitch); S.soc=soc; S.mah=mah; S.tb=tb; S.rk=friaR(tb); S.t=t; S.tick=tk; S.vb=S.vbF=ocv(soc)*PP(b_cells); for(int i=0;i<4;i++) S.m[i].dir=d[i]; for (auto &h:hist) h={t,S.pos,S.q};
}
// carga de la batería sin tocar la polarización (batería que no se gasta)
void sim_soc(float soc){ S.soc=soc; S.mah=(1-soc)*PP(b_mah); }
// tabla de la pala ya calculada: puntero y tamaño, para reutilizarla entre instancias
void *sim_tab(){ return &tab; }
int sim_tab_size(){ return (int)sizeof(tab); }
// como sim_build pero con la tabla ya copiada
void sim_build_with_tab(){ usaTabla=true; sim_build(); usaTabla=false; }
void sim_battery(float soc){ S.soc=soc; S.mah=(1-soc)*PP(b_mah); S.v1=S.v2=0; }
void sim_boot(){ bf_boot(); }
void sim_cols_clear(){ cols.clear(); }
void sim_col_add(int type,int id,float ax,float ay,float az,float bx,float by,float bz,float r,float yaw,float soft,float mu,float inc)
{
    Collider c{type,id,{ax,ay,az},{bx,by,bz},r,yaw,soft,mu}; const float cy=std::cos(yaw), sy=std::sin(yaw), ci=std::cos(inc), si=std::sin(inc); c.incl=inc!=0; c.ex={cy*ci,sy*ci,si}; c.ey={-sy,cy,0}; c.ez={-cy*si,-sy*si,ci}; cols.push_back(c);
}
void sim_cols_build(){ buildGrid(); }
void sim_rc(int i,float us){ if(i>=0&&i<16) rc[i]=(uint16_t)std::clamp(us,880.0f,2115.0f); }
// avanza n pasos de 125 us con la emisora tal como esté; ELRS a 500 Hz
void sim_step(int n)
{
    for (int k=0;k<n;k++) {
        step();
        if ((S.tick&15)==0) { std::memcpy(rcq[rcqh],rc,sizeof(rc)); const int dl=std::clamp((int)(PP(rc_delay_ms)*0.5f),0,60); uint16_t *c=rcq[(rcqh+64-dl)&63]; rcqh=(rcqh+1)&63;
            uint16_t q[16]; for (int i=0;i<16;i++) q[i]= i<4 ? (uint16_t)std::lround(988+std::round((c[i]-988)*1023.0f/1024.0f)*1024.0f/1023.0f) : c[i]; bf_rx_channels(q,16); }
        if (S.tick%800==0) { const float d=len(S.pos); const int rssi=-(int)std::clamp(32+20*std::log10(std::max(d,1.0f)/3.0f),30.0f,95.0f); bf_rx_link(100,rssi,11,14,100); }
        bf_tick();
    }
}
float *sim_state()
{
    float *o=stateOut; int k=0; auto put=[&](float v){ o[k++]=v; };
    put(S.pos.x);put(S.pos.y);put(S.pos.z);put(S.vel.x);put(S.vel.y);put(S.vel.z);put(S.q.x);put(S.q.y);put(S.q.z);put(S.q.w);put(S.w.x);put(S.w.y);put(S.w.z);          // 0..12
    for (int i=0;i<4;i++) put(S.m[i].om*9.5493f); for (int i=0;i<4;i++) put(S.m[i].T); for (int i=0;i<4;i++) put(S.m[i].i); for (int i=0;i<4;i++) put(S.m[i].duty);        // 13..28
    put(S.vb);put(S.ib);put(S.soc);put(S.mah);put((float)S.contact);put(S.hitV);put((float)S.hitId);put(S.hitP.x);put(S.hitP.y);put(S.hitP.z);S.hitV=0;                    // 29..38
    put(S.accB.x);put(S.accB.y);put(S.accB.z);put(bf_armed()?1:0);put((float)bf_arming_flags());put(bf_beeper()?1:0);                                                       // 39..44
    for (int i=0;i<4;i++) put(S.m[i].phase); for (int i=0;i<4;i++) put(S.m[i].temp); for (int i=0;i<4;i++) put(S.m[i].vi); for (int i=0;i<4;i++) put(S.m[i].dmg); put(S.maxI); for(int i=0;i<4;i++) put(S.m[i].dir); for(int i=0;i<4;i++) put(S.m[i].turb2);  // 45..69
    put(S.telaG);put((float)S.telaId);put((float)S.telaC);put(S.telaH);put(S.telaT);put(S.telaS);put(S.telaL);S.telaG=0;                                                       // 70..76 tela: fuerza en pesos del dron, y cómo la lleva
    put((float)S.tuboId);put(S.tuboU.x);put(S.tuboU.y);put(S.tuboU.z);put(S.tuboZ);put(S.emp.x);put(S.emp.y);put(S.emp.z);put((float)S.empId);S.tuboId=-1;S.emp={};           // 77..85 tubo apartado e impulso que se ha llevado la puerta
    return o;
}
double sim_time(){ return S.t; }
// posturas interpoladas para la obturación rodante: n instantes (s) -> 7 floats cada uno (p, q xyzw)
static float poseOut[7*64];
float *sim_poses(double t0,double dtp,int n)
{
    for (int k=0;k<n&&k<64;k++) { const double t=t0+k*dtp; int i1=(hh+NP-1)%NP, i0=i1; for (int j=0;j<NP-1;j++){ i0=(i1+NP-1)%NP; if (hist[i0].t<=t || hist[i0].t>=hist[i1].t) break; i1=i0; }
        const Pose &a=hist[i0], &b=hist[i1]; float u=b.t>a.t?(float)((t-a.t)/(b.t-a.t)):1.0f; u=std::clamp(u,0.0f,1.0f); const V3 p=a.p+(b.p-a.p)*u; Q4 qb=b.q; if (a.q.w*qb.w+a.q.x*qb.x+a.q.y*qb.y+a.q.z*qb.z<0) qb={-qb.w,-qb.x,-qb.y,-qb.z};
        Q4 q{a.q.w+(qb.w-a.q.w)*u,a.q.x+(qb.x-a.q.x)*u,a.q.y+(qb.y-a.q.y)*u,a.q.z+(qb.z-a.q.z)*u}; const float n1=1/std::sqrt(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z); float *o=poseOut+7*k; o[0]=p.x;o[1]=p.y;o[2]=p.z;o[3]=q.x*n1;o[4]=q.y*n1;o[5]=q.z*n1;o[6]=q.w*n1; }
    return poseOut;
}
// ensayo de banco virtual: tensión y ciclo fijos -> rpm, empuje (N), par, corriente de batería
float *sim_bench(float V,float duty,float Vc,float Vin)
{
    static float o[6]; const float Ke=60/(2*PI*PP(m_kv)); float lo=50,hi=9000; float i=0,Ib=0; RotorLoads L{}; float vi=0;
    for (int it=0;it<44;it++){ const float om=0.5f*(lo+hi); float Rh=PP(m_rm); i=5; for(int j=0;j<12;j++){ Rh=PP(m_rm)*(1+0.0039f*std::min(PP(m_rth)*PP(m_rm)*i*i,130.0f)); const float R=Rh+0.95493f*PP(m_lc)*1e-6f*om*PP(m_poles)/2; i=0.5f*i+0.5f*escCurrent(V,duty,duty*V-Ke*om,R,i,3); }
        const float Q=emTorque(i,om)-Ke*PP(m_i0)*(0.45f+0.55f*om*Ke/10); L=steady(geo,PP(rho),om,Vc,Vin,&vi); if (Q>L.Q) lo=om; else hi=om; o[0]=om*9.5493f; }
    Ib=duty*i/(1-PP(esc_loss)*(1-duty)); o[1]=L.T;o[2]=L.Q;o[3]=Ib;o[4]=i;o[5]=vi; return o;
}
#ifdef PRUEBA
// movimiento impuesto. k: n filas de 18 (pos 3, vel 3, q xyzw, w 3, mando 4, tensión) cada `sub` pasos; o: n filas de NPR con la media de las cargas de esos pasos
void pr_impuesto(int n,int sub,const double *k,float *o,int mandos)
{
    for (int a=0;a<n-1;a++) { const double *p=k+18*a, *q=p+18; double ac[NPR]={}; 
        for (int j=0;j<sub;j++) { const double u=(j+0.5)/sub; auto L=[&](int c){ return (float)(p[c]+(q[c]-p[c])*u); };
            S.pos={L(0),L(1),L(2)}; S.vel={L(3),L(4),L(5)}; Q4 z{L(9),L(6),L(7),L(8)}; const float m=1/std::sqrt(z.w*z.w+z.x*z.x+z.y*z.y+z.z*z.z); S.q={z.w*m,z.x*m,z.y*m,z.z*m}; S.w={L(10),L(11),L(12)};
            if (mandos) for (int i=0;i<4;i++) prU[i]=std::max(0.0f,L(13+i)); else for (float &x:prU) x=-1;
            if (q[17]>1) S.vb=S.vbF=L(17); step(); for (int c=0;c<NPR;c++) ac[c]+=prL[c]; if (!mandos) bf_tick(); }
        for (int c=0;c<NPR;c++) o[NPR*a+c]=(float)(ac[c]/sub); }
    for (float &x:prU) x=-1;
}
// lazo cerrado: la traslación y la tensión se imponen (k, como en pr_impuesto) y el dron gira libre con el Betaflight del simulador, que sigue el giro real por las palancas
// (rates lineales de rmax rad/s a tope); kq corrige despacio la actitud y el gas busca la media de los mandos reales. o: n filas de 24 (w 3, mandos 4, om 4, empujes 4, error de actitud 3, palancas 2, q xyzw)
void pr_lazo(int n,int sub,const double *k,float *o,float kq,int ade,float rmax)
{
    float gi=0; for (float &x:prU) x=-1;
    for (int a=0;a<n-1;a++) { const double *p=k+18*a, *q=p+18; double ac[24]={}; const double *ra=k+18*std::min(a+ade,n-1);
        for (int j=0;j<sub;j++) { const double u=(j+0.5)/sub; auto L=[&](int c){ return (float)(p[c]+(q[c]-p[c])*u); };
            S.pos={L(0),L(1),L(2)}; S.vel={L(3),L(4),L(5)}; if (q[17]>1) S.vb=S.vbF=L(17);
            const Q4 c{S.q.w,-S.q.x,-S.q.y,-S.q.z}; Q4 e=qmul(c,Q4{(float)ra[9],(float)ra[6],(float)ra[7],(float)ra[8]}); if (e.w<0) e={-e.w,-e.x,-e.y,-e.z}; const V3 er{2*e.x,2*e.y,2*e.z};
            const float ur=0.25f*(L(13)+L(14)+L(15)+L(16)), us=0.25f*(S.m[0].duty+S.m[1].duty+S.m[2].duty+S.m[3].duty); gi=std::clamp(gi+(ur-us)*125e-6f/0.06f,-0.3f,0.3f);
            if ((S.tick&15)==0) { const float w[3]={(float)ra[10]+kq*er.x,(float)ra[11]+kq*er.y,(float)ra[12]+kq*er.z}; const float v[4]={w[0]/rmax,w[1]/rmax,std::clamp(ur+gi,0.0f,1.0f)*2-1,-w[2]/rmax}; for (int i=0;i<4;i++) rc[i]=(uint16_t)std::lround(1500+500*std::clamp(v[i],-1.0f,1.0f)); bf_rx_channels(rc,16); }
            step(); bf_tick(); const float y[24]={S.w.x,S.w.y,S.w.z,S.m[0].duty,S.m[1].duty,S.m[2].duty,S.m[3].duty,S.m[0].om,S.m[1].om,S.m[2].om,S.m[3].om,S.m[0].T,S.m[1].T,S.m[2].T,S.m[3].T,er.x,er.y,er.z,(float)rc[0],(float)rc[2],S.q.x,S.q.y,S.q.z,S.q.w}; for (int c2=0;c2<24;c2++) ac[c2]=c2<20?ac[c2]+y[c2]:y[c2]*(double)sub; }
        for (int c=0;c<24;c++) o[24*a+c]=(float)(ac[c]/sub); }
}
// vuelo libre con las palancas reales: k, n filas de 22 (las 18 de siempre y las 4 palancas en us: alabeo, cabeceo, gas, guiñada, ya pasadas por los rates a rmax lineal salvo el gas). Las primeras `pre` filas van impuestas; luego vuela solo.
// o: n filas de 17 (pos 3, vel 3, q xyzw, w 3, mandos 4)
void pr_libre(int n,int sub,const double *k,float *o,int pre,int tens)
{
    for (float &x:prU) x=-1;
    for (int a=0;a<n-1;a++) { const double *p=k+22*a, *q=p+22; double ac[17]={};
        for (int j=0;j<sub;j++) { const double u=(j+0.5)/sub; auto L=[&](int c){ return (float)(p[c]+(q[c]-p[c])*u); };
            if (a<pre) { S.pos={L(0),L(1),L(2)}; S.vel={L(3),L(4),L(5)}; Q4 z{L(9),L(6),L(7),L(8)}; const float m=1/std::sqrt(z.w*z.w+z.x*z.x+z.y*z.y+z.z*z.z); S.q={z.w*m,z.x*m,z.y*m,z.z*m}; S.w={L(10),L(11),L(12)}; for (int i=0;i<4;i++) prU[i]=std::max(0.0f,L(13+i)); }
            else for (float &x:prU) x=-1;
            if (tens&&q[17]>1) S.vb=S.vbF=L(17);
            if ((S.tick&15)==0) { for (int i=0;i<4;i++) rc[i]=(uint16_t)std::lround(std::clamp(L(18+i),988.0f,2012.0f)); bf_rx_channels(rc,16); }
            step(); bf_tick(); const float y[17]={S.pos.x,S.pos.y,S.pos.z,S.vel.x,S.vel.y,S.vel.z,S.q.x,S.q.y,S.q.z,S.q.w,S.w.x,S.w.y,S.w.z,S.m[0].duty,S.m[1].duty,S.m[2].duty,S.m[3].duty}; for (int c=0;c<17;c++) ac[c]=y[c]; }
        for (int c=0;c<17;c++) o[17*a+c]=(float)ac[c]; }
    for (float &x:prU) x=-1;
}
void pr_estado(const double *p){ S.pos={(float)p[0],(float)p[1],(float)p[2]}; S.vel={(float)p[3],(float)p[4],(float)p[5]}; S.q={(float)p[9],(float)p[6],(float)p[7],(float)p[8]}; S.w={(float)p[10],(float)p[11],(float)p[12]}; }
void pr_mando(int i,float u){ prU[i&3]=u; }
void pr_om(int i,float om){ S.m[i&3].om=om; }
#endif
}
