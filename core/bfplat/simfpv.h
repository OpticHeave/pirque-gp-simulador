/* Interfaz entre Betaflight y el modelo físico. GPL v3. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
void     bf_boot(void);                               // arranca el firmware con la EEPROM que haya en memoria
void     bf_tick(void);                               // avanza 125 us y ejecuta el planificador real
uint64_t bf_time_us(void);
void     bf_set_gyro(float p, float q, float r);      // rad/s, ejes cuerpo FLU (x delante, y izquierda, z arriba)
void     bf_set_acc(float ax, float ay, float az);    // fuerza específica m/s2, ejes cuerpo FLU
int      bf_motor_value(int i);                       // último valor DShot (0..2047)
int      bf_motor_frame_count(void);
void     bf_set_erpm(int i, float erpm, bool valid);  // telemetría DShot bidireccional
void     bf_set_battery(float volts, float amps);
void     bf_rx_channels(const uint16_t *us, int n);   // trama CRSF (988..2012 us)
void     bf_rx_link(int lq, int rssi_dbm, int snr, int rfmode, int txpower_mw);
int      bf_cli_exec(const char *s, int n);           // ejecuta texto en la CLI; devuelve longitud de la salida
const char *bf_cli_output(void);
bool     bf_cli_active(void);
int      bf_setting_get(const char *name, char *dst, int max);
bool     bf_setting_set(const char *cmd);             // "p_roll = 45"
bool     bf_reboot_requested(void);
uint8_t *bf_eeprom(void);
int      bf_eeprom_size(void);
bool     bf_armed(void);
uint32_t bf_arming_flags(void);
bool     bf_beeper(void);
int      bf_pole_count(void);
float    bf_angle(int axis);                          // grados*10 del estimador
int      bf_uart_tx_read(int uart, uint8_t *dst, int max);
int      bf_osd_dims(int *cols, int *rows);
const uint16_t *bf_osd_screen(void);                  // [filas][cols] carácter | atributo<<8
int      bf_osd_frame(void);
float    bf_debug_value(int id);
#ifdef __cplusplus
}
#endif
