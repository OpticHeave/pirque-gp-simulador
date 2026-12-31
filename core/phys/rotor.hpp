// Pala: elemento de pala integrado en radio y azimut. Se usa para generar, al cargar, una tabla de cuatro cuadrantes
// (ángulo de entrada axial, relación de avance, velocidad) que el simulador interpola a 8 kHz. GPL v3.
#pragma once
#include <cmath>
#include <cstring>
#include <algorithm>

namespace fpv {
constexpr float PI = 3.14159265358979f;
constexpr int NCH = 8;                    // puntos de la distribución de cuerda

struct PropGeom {
    float D = 0.13f;                      // diámetro, m
    float pitch = 0.075f;                 // paso geométrico real, m
    int   Nb = 3;
    float hub = 0.13f;                    // radio de cubo / R
    float chordR[NCH] = {0.092f,0.154f,0.308f,0.493f,0.694f,0.848f,0.941f,0.99f};
    float chordC[NCH] = {0.1157f,0.1619f,0.2097f,0.2066f,0.1789f,0.145f,0.1049f,0.0493f}; // cuerda / R
    float cs = 1.0f;                      // factor de cuerda
    // perfil
    float a0 = -0.035f, cla = 5.0f, clmax = 1.35f, cd0 = 0.030f, k = 0.05f, mdd = 0.62f, rex = 0.05f;
    float flex = 0.0f;                    // torsión elástica en punta: rad por (100 m/s)^2 de velocidad de punta
    float kap = 1.13f;                    // pérdidas de inducción
    float mass = 0.0045f, J = 4.2e-6f;    // masa e inercia de la pala completa
};

inline float interp(const float *x, const float *y, int n, float v)
{
    if (v <= x[0]) return y[0];
    for (int i = 1; i < n; i++) if (v <= x[i]) return y[i-1] + (y[i]-y[i-1])*(v-x[i-1])/(x[i]-x[i-1]);
    return y[n-1];
}

// polar en 360°: lineal con pérdida suave hacia placa plana; al > 90° entra por el borde de salida
inline void polar(const PropGeom &p, float al, float Re, float M, float &cl, float &cd)
{
    float rev = 1.0f, a = al;
    if (a > PI*0.5f)  { a = PI - a; a = -a; rev = 0.75f; }
    else if (a < -PI*0.5f) { a = -PI - a; a = -a; rev = 0.75f; }
    // en flujo invertido el perfil curvado trabaja al revés
    const float ar = (rev < 1.0f) ? -a : a;
    const float a0 = (rev < 1.0f) ? -p.a0*0.5f : p.a0;
    const float beta = std::sqrt(std::max(1.0f - std::min(M,0.82f)*std::min(M,0.82f), 0.2f));
    const float re = std::max(Re, 1500.0f)/60000.0f;
    const float cla = p.cla*rev*std::pow(std::clamp(re,0.05f,4.0f), p.rex)/beta;
    const float clmax = p.clmax*rev*std::clamp(std::pow(re,0.10f),0.70f,1.15f)*(1.0f - 0.35f*std::clamp((M-0.45f)/0.4f,0.0f,1.0f));
    const float x = ar - a0;
    const float ast = clmax/cla;
    const float w = 1.0f/(1.0f + std::exp((std::fabs(x) - ast*1.08f)/0.04f));
    const float s = std::sin(x), c = std::cos(x);
    const float cll = clmax*std::tanh(cla*s*c/clmax*1.02f);
    const float clp = 2.0f*0.62f*s*c*1.0f + 0.25f*(x>0?1.0f:-1.0f)*c*c;      // placa plana con algo de succión
    cl = w*cll + (1.0f-w)*clp;
    const float cd0 = p.cd0*std::clamp(std::pow(re,-0.35f),0.7f,3.0f);
    const float cdm = M > p.mdd ? 12.0f*(M-p.mdd)*(M-p.mdd) : 0.0f;
    const float cdl = cd0 + p.k*(cl-0.25f)*(cl-0.25f) + cdm;
    const float cdp = cd0 + 1.75f*s*s;
    cd = w*cdl + (1.0f-w)*std::max(cdp, cdl);
    if (rev < 1.0f) cl = -cl;
}

struct RotorLoads { float T, Q, H, Mr; };   // empuje, par resistente, fuerza en el plano (contra el avance), momento de balanceo

// Om rad/s (negativo = giro invertido), Vax: aire que atraviesa el disco en contra del empuje (+ = subiendo o succión), Vin: avance en el plano
inline RotorLoads bemt(const PropGeom &p, float rho, float Om, float Vax, float Vin, int nr = 14, int npsi = 24)
{
    const float R = p.D*0.5f;
    RotorLoads L{0,0,0,0};
    const float dir = Om >= 0 ? 1.0f : -1.0f;
    const float oa = std::fabs(Om);
    const float vt = oa*R;
    const float qv = vt*vt*1e-4f, dflex = -p.flex*qv/std::sqrt(1.0f + qv*qv*0.16f);   // satura: la fuerza centrífuga endereza la pala
    if (Vin < 0.02f*std::max(vt,1.0f)) npsi = 1;
    for (int i = 0; i < nr; i++) {
        const float e0 = (float)i/nr, e1 = (float)(i+1)/nr;
        const float x0 = p.hub + (1-p.hub)*std::pow(e0,0.9f), x1 = p.hub + (1-p.hub)*std::pow(e1,0.9f);
        const float x = 0.5f*(x0+x1), dr = (x1-x0)*R, r = x*R;
        const float c = interp(p.chordR,p.chordC,NCH,x)*R*p.cs;
        const float beta = std::atan(p.pitch/(2*PI*r)) + dflex*x*x*dir;
        for (int j = 0; j < npsi; j++) {
            const float psi = (j+0.5f)*2*PI/npsi, sp = npsi==1 ? 0.0f : std::sin(psi);
            const float UT = oa*r + Vin*sp, UP = Vax;        // marco de la pala, girando en sentido "oa"
            const float W2 = UT*UT + UP*UP + 1e-6f, W = std::sqrt(W2);
            // giro invertido: la pala avanza con el borde de salida -> paso visto por el aire = pi - beta... se usa el perfil invertido
            float al, cl, cd;
            const float phi = std::atan2(UP, UT);
            const float Re = W*c/1.51e-5f, M = W/343.0f;
            if (dir > 0) { al = beta - phi; }
            else         { al = -beta - phi; }                // empuja al revés y con el borde de salida por delante
            if (al > PI) al -= 2*PI; else if (al < -PI) al += 2*PI;
            if (dir > 0) polar(p, al, Re, M, cl, cd);
            else {
                float a2 = al > 0 ? al - PI : al + PI;        // entra por el borde de salida
                polar(p, a2, Re, M, cl, cd); cl = -cl*1.0f;
                // polar() devuelve cl respecto a la cuerda invertida; para |al| pequeño basta con perfil simétrico penalizado
                float cl2, cd2; PropGeom q = p; q.a0 = 0; q.clmax = p.clmax*0.75f; q.cla = p.cla*0.8f; q.cd0 = p.cd0*1.6f;
                polar(q, al, Re, M, cl2, cd2); cl = cl2; cd = cd2;
            }
            const float sph = std::max(std::fabs(UP)/W, 0.02f);
            const float f = p.Nb*0.5f*(1-x)/(x*sph);
            const float F = f > 8 ? 1.0f : 2/PI*std::acos(std::min(std::exp(-f),1.0f));
            cl *= F;
            const float q = 0.5f*rho*W2*c*dr*p.Nb/npsi;
            const float cph = UT/W, sph2 = UP/W;
            const float dT = q*(cl*cph - cd*sph2), dF = q*(cl*sph2 + cd*cph);
            L.T += dT; L.Q += dF*r; L.H += dF*sp; L.Mr += dT*r*sp;
        }
    }
    L.Q *= dir;
    return L;
}

// Tabla de cuatro cuadrantes. a = atan2(Vax, Om R) en (-pi, pi]; d = atan2(Vin, hypot(Om R, Vax)) en [0, pi/2]; U = módulo total
struct RotorTable {
    static constexpr int NA = 120, ND = 14, NU = 7;
    float Umax = 260.0f;
    float t[NU][ND][NA+1][4];
    float R, A, rho;
    static float dOf(int i) { const float u = (float)i/(ND-1); return u*u*0.35f*PI*0.5f + u*0.65f*PI*0.5f; }
    static float iOfD(float d) { const float y = d/(PI*0.5f); return (-0.65f + std::sqrt(0.4225f + 4*0.35f*y))/(0.7f)*(ND-1); }
    static float uOf(int i) { static const float u[NU] = {8,30,60,95,135,185,250}; return u[i]; }
    // eje a deformado: más densidad alrededor de 0 (régimen normal)
    static float aOf(int i) { const float s = 2.0f*i/NA - 1.0f; return PI*(0.45f*s + 0.55f*s*s*s); }
    float invA[1025];
    void build(const PropGeom &p, float rho_)
    {
        R = p.D*0.5f; A = PI*R*R; rho = rho_;
        for (int k = 0; k <= 1024; k++) {                      // inversa de aOf por bisección
            const float a = -PI + 2*PI*k/1024; float lo = -1, hi = 1;
            for (int it = 0; it < 30; it++) { const float m = 0.5f*(lo+hi); if (PI*(0.45f*m + 0.55f*m*m*m) < a) lo = m; else hi = m; }
            invA[k] = (0.5f*(lo+hi) + 1)*0.5f*NA;
        }
        for (int iu = 0; iu < NU; iu++) for (int id = 0; id < ND; id++) for (int ia = 0; ia <= NA; ia++) {
            const float U = uOf(iu), d = dOf(id), a = aOf(ia);
            const float Vin = U*std::sin(d), m = U*std::cos(d), Vax = m*std::sin(a), vt = m*std::cos(a);
            RotorLoads L = bemt(p, rho, vt/R, Vax, Vin, 12, 20);
            const float q = 0.5f*rho*U*U*A;
            t[iu][id][ia][0] = L.T/q; t[iu][id][ia][1] = L.Q/(q*R); t[iu][id][ia][2] = L.H/q; t[iu][id][ia][3] = L.Mr/(q*R);
        }
    }
    RotorLoads eval(float rho_, float Om, float Vax, float Vin) const
    {
        const float vt = Om*R, m2 = vt*vt + Vax*Vax, U2 = m2 + Vin*Vin + 1e-4f, U = std::sqrt(U2);
        float fa; { const float a = std::atan2(Vax, vt); const float k = (a+PI)*(1024.0f/(2*PI)); int i = (int)k; i = std::clamp(i,0,1023); fa = invA[i] + (invA[i+1]-invA[i])*(k-i); }
        const float fd = std::clamp(iOfD(std::atan2(Vin, std::sqrt(m2))),0.0f,(float)(ND-1)-1e-3f);
        int iu = 0; while (iu < NU-2 && U > uOf(iu+1)) iu++;
        const float wu = std::clamp((U-uOf(iu))/(uOf(iu+1)-uOf(iu)),0.0f,1.0f);
        const int ia = std::clamp((int)fa,0,NA-1), id = (int)fd; const float wa = fa-ia, wd = fd-id;
        float r[4];
        for (int k = 0; k < 4; k++) {
            auto g = [&](int u){ const float *p00=&t[u][id][ia][k], *p10=&t[u][id+1][ia][k];
                const float x0 = p00[0]+(p00[4]-p00[0])*wa, x1 = p10[0]+(p10[4]-p10[0])*wa; return x0+(x1-x0)*wd; };
            const float g0 = g(iu), g1 = g(iu+1); r[k] = g0+(g1-g0)*wu;
        }
        const float q = 0.5f*rho_*U2*A;
        return { r[0]*q, r[1]*q*R, r[2]*q, r[3]*q*R };
    }
};
// equilibrio estático o de avance con teoría de cantidad de movimiento
inline RotorLoads steady(const PropGeom &p, float rho, float Om, float Vc, float Vin, float *viOut = nullptr)
{
    const float A = PI*p.D*p.D*0.25f; float lo = -10, hi = 90; RotorLoads L{};
    for (int i = 0; i < 40; i++) {
        const float vi = 0.5f*(lo+hi); L = bemt(p, rho, Om, Vc+vi, Vin, 14, 24);
        const float Tm = 2*rho*A*vi/p.kap*std::sqrt(Vin*Vin + (Vc+vi)*(Vc+vi));
        if (L.T > Tm) lo = vi; else hi = vi;
    }
    if (viOut) *viOut = 0.5f*(lo+hi);
    return L;
}
} // namespace fpv
