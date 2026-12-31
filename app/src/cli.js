// Lee un «diff all», un «dump all» o unas cuantas órdenes sueltas de cualquier Betaflight desde la 4.2 y lo deja como lo entiende el del simulador: se queda con lo que cambia el vuelo o el OSD,
// pone los nombres de ahora, escribe lo que su versión traía de serie y ya no (un «diff» no lo dice) y quita lo que es de cada placa. Tablas sacadas del código de las 4.2.11, 4.3.2, 4.4.3, 4.5.2, 2025.12.2 y 2026.6.2
'use strict';
const CLI_VUELO=/^(?:[pidfs]_(?:roll|pitch|yaw)|d_max_\w+|(?:roll|pitch|yaw)_(?:rc_rate|expo|srate|rate_limit)|rates_type|quickrates_rc_expo|thr_(?:mid|expo|hover)|throttle_(?:limit|boost)_?\w*|rc_smoothing\w*|gyro_(?:lpf|notch)\w+|dyn_notch_\w+|rpm_filter_\w+|dterm_\w+|simplified_\w+|iterm_\w+|anti_gravity_\w+|feedforward_\w+|tpa_\w+|thrust_linear|vbat_sag_compensation|pidsum_limit\w*|yaw_lowpass_hz|acc_limit\w*|crash_\w+|dyn_idle_\w+|motor_idle|motor_output_limit|rpm_limit\w*|mixer_type|airmode_\w+|pid_process_denom|pid_at_min_throttle|use_integrated_yaw|integrated_yaw_relax|yaw_spin_\w+|angle_\w+|horizon_\w+|level_race_mode|acro_trainer_\w+|launch_\w+|ez_landing_\w+|spa_\w+|fpv_mix_degrees|small_angle|crashflip_\w+|runaway_\w+|(?:yaw_)?deadband|dshot_bidir)$/;
const CLI_OSD=/^(?!osd_(?:displayport_device|canvas_\w+|core_temp_\w+|nvario_pos)$)(?:osd_\w+|vtx_(?:band|channel|power|freq)|craft_name|pilot_name|vbat_(?:min|warning|full|max)_cell_voltage|bat_capacity)$/;
// de los drones de serie, lo que es del aparato: con esto y lo que trae Betaflight de fábrica se vuela en la copia para compañeros
const CLI_APARATO=/^(?:dshot_bidir|motor_pwm_protocol|motor_poles|yaw_motors_reversed|align_board_\w+|pid_process_denom|displayport_\w+|force_battery_cell_count)$/;
const CLI_NOMBRES={name:'craft_name',display_name:'pilot_name',osd_display_name_pos:'osd_pilot_name_pos',dshot_idle_value:'motor_idle',simplified_dmax_gain:'simplified_d_max_gain',angle_level_strength:'angle_p_gain',level_limit:'angle_limit',
  gyro_lowpass_type:'gyro_lpf1_type',gyro_lowpass_hz:'gyro_lpf1_static_hz',gyro_lowpass2_type:'gyro_lpf2_type',gyro_lowpass2_hz:'gyro_lpf2_static_hz',dyn_lpf_gyro_min_hz:'gyro_lpf1_dyn_min_hz',dyn_lpf_gyro_max_hz:'gyro_lpf1_dyn_max_hz',
  dterm_lowpass_type:'dterm_lpf1_type',dterm_lowpass_hz:'dterm_lpf1_static_hz',dterm_lowpass2_type:'dterm_lpf2_type',dterm_lowpass2_hz:'dterm_lpf2_static_hz',dyn_lpf_dterm_min_hz:'dterm_lpf1_dyn_min_hz',dyn_lpf_dterm_max_hz:'dterm_lpf1_dyn_max_hz',dyn_lpf_dterm_curve_expo:'dterm_lpf1_dyn_expo',
  d_min_boost_gain:'d_max_gain',d_min_advance:'d_max_advance',idle_min_rpm:'dyn_idle_min_rpm',idle_p:'dyn_idle_p_gain',idle_max_increase:'dyn_idle_max_increase',ff_interpolate_sp:'feedforward_averaging',ff_max_rate_limit:'feedforward_max_rate_limit',ff_smooth_factor:'feedforward_smooth_factor',ff_boost:'feedforward_boost',
  gyro_rpm_notch_harmonics:'rpm_filter_harmonics',gyro_rpm_notch_q:'rpm_filter_q',gyro_rpm_notch_min:'rpm_filter_min_hz',rpm_notch_lpf:'rpm_filter_lpf_hz'};
// ajustes de vuelo que ya no existen y que, tal como vienen casi siempre, no hacían nada: ni se usan ni se avisa
const CLI_IDOS=/^(?:rc_smoothing_(?:feedforward_cutoff|type|input_\w+|derivative_\w+|auto_smoothness|debug_axis)|abs_control_\w+|transient_throttle_limit|crashflip_expo|dyn_idle_start_increase|iterm_windup|dyn_notch_width_percent|anti_gravity_(?:mode|threshold)|ff_spike_limit|horizon_(?:transition|tilt_\w+)|(?:roll|pitch)_level_expo|dterm_rpm_notch_\w+|gyro_filter_debug_axis|crash_\w+)$/;
const EJES_CLI=['roll','pitch','yaw'];

function leeCLI(texto,o={}){
  const L=texto.replace(/\r\n?/g,'\n').split('\n').map(l=>l.trim()),P=[],R=[],Y=[]; let M=new Map(),feat=[],tabla=[],aux=[],v=null,otro=null,entero=false,sec=M,p=null,r=null,b=0,n=0,fuera=0;
  for(const l of L){
    const c=/^#?\s*(Betaflight|INAV|EmuFlight|Rotorflight|Cleanflight|BUTTERFLIGHT|QUICKSILVER)\s*\/.*?\s(\d+)\.(\d+)(?:\.(\d+))?/i.exec(l); if(c&&l[0]==='#'){ entero=true; if(/betaflight/i.test(c[1])) v=[+c[2],+c[3],+c[4]||0]; else otro=c[1]; continue; } if(!l||l[0]==='#') continue;
    const [k,...resto]=l.split(/\s+/),K=k.toLowerCase(); let m;
    if(K==='set'&&(m=/^set\s+(\w+)\s*=\s*(.*)$/i.exec(l))){ n++; sec.set(m[1].toLowerCase(),m[2].trim()); }
    else if(K==='profile'&&/^\d$/.test(resto[0])){ p=+resto[0]; sec=P[p]=P[p]||new Map(); n++; } else if(K==='rateprofile'&&/^\d$/.test(resto[0])){ r=+resto[0]; sec=R[r]=R[r]||new Map(); n++; } else if(K==='battery_profile'&&/^\d$/.test(resto[0])){ b=+resto[0]; sec=Y[b]=Y[b]||new Map(); }
    else if(K==='defaults'){ entero=true; sec=M=new Map(); P.length=R.length=Y.length=feat.length=tabla.length=aux.length=n=fuera=0; p=r=null; } else if(K==='batch') entero=true; else if(K==='feature'){ if(/^-?(?:AIRMODE|MOTOR_STOP|ANTI_GRAVITY)$/i.test(resto[0])) feat.push(l); else fuera++; } else if(K==='vtxtable') tabla.push(l); else if(K==='aux'||K==='adjrange') aux.push(l); else fuera++;
  }
  for(const [k,x] of Y[b]||[]) M.set(k,x);
  if(otro) return {mal:`Es una configuración de ${otro}, y el simulador lleva Betaflight.`}; if(!n&&!entero) return {mal:'Aquí no hay ningún ajuste de Betaflight. En el Configurador, pestaña CLI, escribe «diff all» y copia todo lo que salga.'};
  const tiene=x=>[M,...P,...R].some(s=>s&&s.has(x)); if(!v) v=tiene('gyro_lowpass_hz')||tiene('ff_boost')?[4,2,0]:tiene('d_min_roll')||tiene('d_min_pitch')||tiene('dshot_idle_value')||tiene('simplified_dmax_gain')?[4,5,0]:null;
  // unas órdenes sueltas valen para el perfil con el que se vuela, y hay ajustes que se traducen de varios en varios
  if(!entero) for(const [re,X] of [[/^(?:d(?:_min)?_(?:roll|pitch|yaw)|iterm_limit|pidsum_limit)$/,P],[/^(?:thr_(?:mid|expo|hover))$/,R]]) for(const [k,x] of [...M]) if(re.test(k)){ (X[0]=X[0]||new Map()).set(k,x); M.delete(k); }
  const antes=(a,b)=>!!v&&(v[0]<a||v[0]===a&&v[1]<b),v42=antes(4,3),v43=antes(4,4),v45=antes(2025,12),v25=antes(2026,6),tr=new Set(),num=(s,k,d)=>s.has(k)?+s.get(k):d;
  // el OSD de las gafas HDZero mide 50 × 18: el analógico (30 × 16) se reparte por la pantalla y el de 53 × 20 se arrima a los bordes
  const pos=[...M].filter(([k,x])=>/^osd_\w+_pos$/.test(k)&&+x>>11).map(([,x])=>+x),osX=b=>b&31|(b>>10&1)<<5,osY=b=>b>>5&31,mx=Math.max(0,...pos.map(osX)),my=Math.max(0,...pos.map(osY)),sd=pos.length&&mx<30&&my<16&&!/HD/i.test(M.get('vcd_video_system')||'');
  const sitio=b=>{ let X=osX(b),Y=osY(b); if(sd){ X+=X<10?0:X<20?10:20; Y+=Y<6?0:Y<10?1:2; } else { if(mx>49&&X>35) X-=3; if(my>17&&Y>8) Y-=my-17; } X=Math.min(49,X); Y=Math.min(17,Math.max(0,Y)); return b&~2047|X&31|Y<<5|(X>>5)<<10; };
  // un ajuste, con su nombre y su valor de ahora
  const uno=(s,k,x)=>{ if(k==='iterm_windup'&&!v45) return [k,x]; if(CLI_IDOS.test(k)||/^(?:d_min_(?:roll|pitch|yaw)|iterm_limit)$/.test(k)||v45&&/^d_(?:roll|pitch|yaw)$/.test(k)) return null; const q=CLI_NOMBRES[k]||k; if(q!==k) tr.add(k);
    if(k==='ff_interpolate_sp') x=(/(\d)$/.exec(x)||[])[1]?x.replace(/^\D*(\d)$/,'$1_POINT'):'OFF'; else if(k==='anti_gravity_gain'&&v43){ x=String(Math.max(0,Math.min(250,Math.round(v42?(+x-1000)*.032:+x*80/3500)))); tr.add(k); } else if(/^f_/.test(q)) x=String(Math.min(1000,+x)); else if(/^osd_\w+_pos$/.test(q)) x=String(sitio(+x));
    return CLI_VUELO.test(q)||CLI_OSD.test(q)?[q,x]:null; };
  const pon=(s,a,quita)=>{ for(const [k,x] of s){ if(quita&&quita.test(k)||sinOSD&&/^osd_\w+_pos$/.test(k)) continue; const q=uno(s,k,x); if(q) a.push(`set ${q[0]} = ${q[1]}`); else if(!CLI_IDOS.test(k)&&!/^(?:d(?:_min)?_(?:roll|pitch|yaw)|iterm_limit)$/.test(k)) fuera++; } };
  const A=[],pa=Math.min(3,p||0),ra=r===null?0:r,tpa=v43&&R[ra]?[...R[ra]].filter(([k])=>/^tpa_/.test(k)):[],sinOSD=!pos.length;
  if(entero) A.push('defaults nosave',...(sinOSD?o.osd||[]:[])); else A.push(...(o.base||[])); A.push(...feat.filter(f=>!(o.sinAux&&/-AIRMODE/i.test(f))),...tabla); if(!o.sinAux) A.push(...aux);
  if(entero&&!M.has('dshot_bidir')) A.push('set dshot_bidir = ON');   // casi todas las placas lo traen puesto de fábrica y entonces el «diff» no lo dice
  if(v42) A.push(...['gyro_lpf1_static_hz = 200','gyro_lpf1_dyn_min_hz = 200','gyro_lpf2_static_hz = 250','dyn_notch_q = 120','dyn_notch_min_hz = 150','simplified_gyro_filter = OFF',`dyn_notch_count = ${num(M,'dyn_notch_width_percent',8)?2:1}`].map(x=>'set '+x)); else if(v43) A.push('set dyn_notch_min_hz = 150');
  pon(M,A);
  for(let i=0;i<4;i++){ const s=P[i]; if(!s&&!(v25&&entero)) continue; const S=s||new Map(); A.push('profile '+i);
    if(v25&&entero) A.push('set d_max_gain = 37','set d_max_advance = 20'); if(v45&&entero) A.push('set launch_control_mode = NORMAL','set feedforward_yaw_hold_gain = 0',...(v42?[]:['set feedforward_averaging = OFF','set feedforward_smooth_factor = 25']));
    if(v42&&entero){ A.push(...['simplified_pids_mode = OFF','simplified_dterm_filter = OFF','feedforward_smooth_factor = 37','feedforward_max_rate_limit = 100','yaw_lowpass_hz = 0','dterm_lpf1_static_hz = 150','dterm_lpf1_dyn_min_hz = 70','dterm_lpf1_dyn_max_hz = 170','dterm_lpf2_static_hz = 150','p_roll = 42','i_roll = 85','f_roll = 90','p_pitch = 46','i_pitch = 90','f_pitch = 95','p_yaw = 45','i_yaw = 90','f_yaw = 90'].map(x=>'set '+x)); }
    // hasta la 4.5, D era la máxima y D mín. la de siempre; desde la 2025.12, D es la de siempre y D máx. la máxima
    if(v45&&(entero||EJES_CLI.some(e=>S.has('d_'+e)||S.has('d_min_'+e)))) EJES_CLI.forEach((e,k)=>{ const D=num(S,'d_'+e,v42?[35,38,0][k]:[40,46,0][k]),m=num(S,'d_min_'+e,v42?[23,25,0][k]:[30,34,0][k]),x=m>0&&m<D; A.push(`set d_${e} = ${x?m:D}`,`set d_max_${e} = ${D}`); if(S.has('d_min_'+e)) tr.add('d_min_'+e); });
    if(v45&&(S.has('iterm_limit')||S.has('pidsum_limit'))) A.push(`set iterm_windup = ${Math.max(20,Math.min(100,Math.round(100*num(S,'iterm_limit',400)/num(S,'pidsum_limit',500))))}`);
    pon(S,A); for(const [k,x] of tpa) A.push(`set ${k} = ${x}`); }
  // las 4.0 a 4.2 tenían seis perfiles de rates y ahora hay cuatro: si se volaba con el quinto o el sexto, pasa al cuarto
  for(let i=0;i<4;i++){ const s=ra>3&&i===3?R[ra]:R[i]; if(!s&&!(v42&&entero)) continue; const S=s||new Map(); A.push('rateprofile '+i); if(v42&&entero){ A.push('set rates_type = BETAFLIGHT'); for(const e of EJES_CLI) A.push(`set ${e}_rc_rate = 100`,`set ${e}_srate = 70`,`set ${e}_expo = 0`); }
    pon(S,A,v43?/^tpa_/:null); if(v45&&S.has('thr_mid')){ A.push(`set thr_hover = ${S.get('thr_mid')}`); } }   // la curva de gas de antes pasaba por (medio, medio)
  A.push(...(o.fijas||[]),'profile '+pa,'rateprofile '+Math.min(3,ra));
  return {cli:A.join('\n')+'\n',v:v?v.join('.'):null,entero,perfil:pa,rates:Math.min(3,ra),tr:[...tr],fuera};
}
// lo que se queda del «diff» de un dron de serie cuando se vuela con lo que Betaflight trae de fábrica: motores, batería, canal de vídeo y dónde va cada dato del OSD
function deFabrica(texto){ const A=['defaults nosave'],B=[]; for(const l of texto.replace(/\r\n?/g,'\n').split('\n').map(l=>l.trim())){ const m=/^set\s+(\w+)\s*=/.exec(l); if(/^vtxtable\b/.test(l)||/^feature\s+(?:OSD|TELEMETRY)$/.test(l)) A.push(l); else if(m&&CLI_APARATO.test(m[1])||m&&CLI_OSD.test(m[1])) if(!B.includes(l)) B.push(l); } return A.concat(B,['profile 0','rateprofile 0']).join('\n')+'\n'; }
// lo que depende de los motores y la batería del simulador (p, sus parámetros) y no de la placa de donde venga la configuración
const cliFijas=(texto,p)=>[...texto.split(/\r?\n/).filter(l=>/^set displayport_/.test(l)),'set yaw_motors_reversed = ON',`set motor_poles = ${p.m_poles}`,`set force_battery_cell_count = ${p.b_cells}`,...(p.b_hv?['set vbat_max_cell_voltage = 440']:[])];
// la configuración de un dron de serie, lista para este Betaflight: la del Tiny Trainer HD es de una 4.5.2
const cliDeDron=(texto,p)=>/Betaflight .* 2026\.6\./.test(texto)?texto:leeCLI(texto,{fijas:cliFijas(texto,p)}).cli;
if(typeof module!=='undefined') module.exports={leeCLI,deFabrica,cliFijas,cliDeDron,CLI_VUELO,CLI_OSD};
