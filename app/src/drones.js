// Drones y palas de delaCasa: masas, inercias, motores y aerodinámica ajustados a ensayos de banco (ver notes/ y aero/)
'use strict';
// Una sola polar para todas las palas, ajustada a la vez con ensayos de banco y con los vuelos reales de MCK (notes/NOTAS.md, 26-12); de cada pala cambian el paso efectivo, la cuerda y lo que cede: de su banco (MCK, HQ 3×3×3 y 3052) o, si no lo hay, de las demás de su marca
const AERO={p_a0:-.0051,p_cla:6.644,p_clmax:3.012,p_cd0:.0337,p_k:.1655,p_rex:.1361,p_kap:1.1359},PULG=.0254;
const PALAS={
  yuki5129:{n:'Gemfan Yuki 5129',d:'5,1″ × 2,9 × 3 · 4,5 g',ex:'Paso corto: sube de vueltas antes, responde rápido y agarra en curva.',p:{...AERO,p_d:.1297,p_pitch:2.77*PULG,p_cs:1.081,p_flex:0,p_mass:.0045}},
  mck51466:{n:'Gemfan MCK 51466 V2',d:'5,1″ × 3,6 × 3 · 4,2 g',ex:'Más paso: más empuje y más punta que la Yuki, y más consumo.',p:{...AERO,p_d:.1318,p_pitch:3.23*PULG,p_cs:1.075,p_flex:0,p_mass:.0042}},
  gf3020:{n:'Gemfan 3020',d:'3″ × 2,0 × 3 · 1,3 g',ex:'La más ligera: respuesta inmediata, poca punta.',p:{...AERO,p_d:.0765,p_pitch:1.82*PULG,p_cs:1.19,p_flex:0,p_mass:.0013}},
  hq333:{n:'HQProp T3×3×3',d:'3″ × 3,0 × 3 · 1,55 g',ex:'Más empuje y más punta, a cambio de consumo.',p:{...AERO,p_d:.0762,p_pitch:2.9*PULG,p_cs:1.48,p_flex:.05,p_mass:.00155}},
  gf3052:{n:'Gemfan Flash 3052',d:'3″ × 5,2 × 3 · 1,5 g',ex:'Paso muy largo: rinde a mucha velocidad y pierde agarre despacio.',p:{...AERO,p_d:.0762,p_pitch:3.9*PULG,p_cs:1.39,p_flex:.082,p_mass:.0015}},
  hq35253:{n:'HQProp T3,5×2,5×3',d:'3,5″ × 2,5 × 3 · 1,9 g',ex:'Equilibrada, suave de gas.',p:{...AERO,p_d:.0889,p_pitch:2.85*PULG,p_cs:1.38,p_flex:.015,p_mass:.0019}},
  gf3525:{n:'Gemfan 3525',d:'3,5″ × 2,5 × 3 · 1,9 g',ex:'Algo más corta de paso que la HQ de 2,5: gasta menos y tiene menos punta.',p:{...AERO,p_d:.0889,p_pitch:2.22*PULG,p_cs:1.41,p_flex:0,p_mass:.0019}},
  hq35353:{n:'HQProp T3,5×3,5×3',d:'3,5″ × 3,5 × 3 · 2,1 g',ex:'Más paso: más punta y más consumo.',p:{...AERO,p_d:.0889,p_pitch:3.48*PULG,p_cs:1.38,p_flex:.04,p_mass:.00212}}
};
const M1404={m_kv:4680,m_rm:.133,m_lc:2.0,m_isat:60,m_i0:.85,m_poles:12,m_jbell:2.4e-7,m_mass:.009,m_rth:3,m_imax:55,esc_loss:.178,esc_td:.8,esc_f:24},M1804={m_kv:3450,m_rm:.125,m_lc:6.5,m_isat:75,m_i0:.6,m_poles:14,m_jbell:6e-7,m_mass:.012,m_rth:2.4,m_imax:60,esc_loss:.178,esc_td:.8,esc_f:24},LIPO3={b_cells:3,b_mah:550,b_rcell:.012,b_rwire:.006,b_vfull:4.35,b_hv:1,b_heat:45,aux_w:6.5};
const DRONES={
  FOX:{n:'Foxiño',sub:'3″ · RCINPOWER GTS V3 1404 4680KV · 3S 550',cli:'FOX',palas:['gf3020','hq333','gf3052'],cam:52,off:[.017,0,.033],color:[.86,.10,.07],kl:.13,p:{...M1404,...LIPO3,mass:.147,ixx:128e-6,iyy:147e-6,izz:215e-6,arm_x:.0403,arm_y:.0403,rotor_z:.0195,cda_x:.0025,cda_y:.0031,cda_z:.0043,cp_z:.005,vib_f0:600,vib_g:.06,body_r:.019,body_top:.044,body_bot:.026,body_front:.033,body_back:.034}},
  STB5:{n:'STB5',sub:'5″ · Spark 2207 Pro 1950KV · 6S 1480',cli:'STB5',palas:['yuki5129','mck51466'],cam:53,off:[.042,0,.024],color:[.05,.62,.60],kl:.11,p:{mass:.495,ixx:997e-6,iyy:1126e-6,izz:1695e-6,arm_x:.06682,arm_y:.06682,rotor_z:.030,cda_x:.0052,cda_y:.0070,cda_z:.0104,cp_z:.004,m_kv:1950,m_rm:.056,m_lc:4.6,m_isat:200,m_i0:.9,m_poles:14,m_jbell:2.2e-6,m_mass:.0333,m_rth:.9,m_imax:130,esc_loss:.247,esc_td:.4,esc_f:36,b_cells:6,b_mah:1480,b_rcell:.0045,b_rwire:.0045,b_vfull:4.2,b_hv:0,aux_w:9,vib_f0:179,vib_g:.10,body_bot:.040}},
  TT:{n:'Tiny Trainer',sub:'3″ · RCINPOWER GTS V3 1404 4680KV · 3S 550',cli:'TT',palas:['gf3020','hq333','gf3052'],cam:40,off:[.041,0,.0165],color:[.96,.62,.05],kl:.13,p:{...M1404,...LIPO3,mass:.160,ixx:179e-6,iyy:175e-6,izz:317e-6,arm_x:.045,arm_y:.054,rotor_z:.016,cda_x:.0026,cda_y:.0032,cda_z:.0045,cp_z:.0035,vib_f0:330,vib_g:.06,body_r:.018,body_top:.033,body_bot:.024,body_front:.049,body_back:.045}},
  TTHD:{n:'Tiny Trainer HD',sub:'3,5″ · 1804 3450KV · 3S 550',cli:'TTHD',palas:['hq35253','gf3525','hq35353'],cam:40,off:[.052,0,.0125],color:[.20,.42,.92],kl:.16,p:{...M1804,...LIPO3,mass:.206,ixx:370e-6,iyy:373e-6,izz:696e-6,arm_x:.0575,arm_y:.0641,rotor_z:.015,cda_x:.0034,cda_y:.0042,cda_z:.0066,cp_z:.005,vib_f0:300,vib_g:.06,body_r:.020,body_top:.030,body_bot:.028,body_front:.055,body_back:.052}}
};
if(typeof module!=='undefined') module.exports={PALAS,DRONES};
