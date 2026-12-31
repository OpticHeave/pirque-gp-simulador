/*
 * SIMFPV: "placa" virtual para Betaflight. Sustituye al hardware (reloj, giróscopo, ESC DShot,
 * ADC, UART, EEPROM). El resto del firmware es el oficial 2026.6.2 sin tocar. GPL v3.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

#include "platform.h"

#include "build/build_config.h"
#include "build/debug.h"

#include "common/maths.h"
#include "common/crc.h"
#include "common/printf_serial.h"
#include "common/sensor_alignment.h"
#include "common/vector.h"

#include "cli/cli.h"

#include "config/config.h"
#include "config/config_eeprom.h"
#include "config/feature.h"

#include "drivers/accgyro/accgyro.h"
#include "drivers/accgyro/accgyro_virtual.h"
#include "drivers/adc.h"
#include "drivers/dma.h"
#include "drivers/dshot.h"
#include "drivers/dshot_command.h"
#include "drivers/exti.h"
#include "drivers/io.h"
#include "drivers/light_led.h"
#include "drivers/motor.h"
#include "drivers/motor_impl.h"
#include "drivers/pwm_output.h"
#include "drivers/pwm_output_impl.h"
#include "drivers/serial.h"
#include "drivers/serial_tcp.h"
#include "drivers/servo_impl.h"
#include "drivers/system.h"
#include "drivers/time.h"
#include "drivers/timer.h"
#include "drivers/usb_io.h"

#include "fc/init.h"
#include "fc/runtime_config.h"
#include "fc/tasks.h"
#include "fc/core.h"
#include "fc/rc.h"

#include "flight/imu.h"
#include "flight/pid.h"
#include "flight/mixer.h"

#include "io/serial.h"

#include "pg/motor.h"
#include "pg/rx.h"
#include "pg/adc.h"
#include "pg/vcd.h"
#include "drivers/osd.h"
#include "drivers/max7456.h"
#include "sensors/battery.h"

#include "rx/rx.h"

#include "scheduler/scheduler.h"

#include "sensors/acceleration.h"
#include "sensors/boardalignment.h"
#include "sensors/current.h"
#include "sensors/gyro.h"
#include "sensors/gyro_init.h"
#include "sensors/voltage.h"

#include "simfpv.h"

uint32_t SystemCoreClock = 480000000;

// ---------------------------------------------------------------- reloj virtual
static uint64_t simTimeUs = 1000;
static bool rebootPending = false;

uint64_t bf_time_us(void) { return simTimeUs; }
timeUs_t micros(void) { return (timeUs_t)simTimeUs; }
timeMs_t millis(void) { return (timeMs_t)(simTimeUs / 1000); }
timeUs_t microsISR(void) { return (timeUs_t)simTimeUs; }
uint32_t getCycleCounter(void) { return (uint32_t)simTimeUs; }
int32_t  clockCyclesToMicros(int32_t c) { return c; }
int32_t  clockCyclesTo10thMicros(int32_t c) { return c * 10; }
int32_t  clockCyclesTo100thMicros(int32_t c) { return c * 100; }
uint32_t clockMicrosToCycles(uint32_t us) { return us; }
void delayMicroseconds(timeUs_t us) { simTimeUs += us; }
void delay(timeMs_t ms) { simTimeUs += (uint64_t)ms * 1000; }

// ---------------------------------------------------------------- sistema
void systemInit(void) {}
void systemReset(void) { rebootPending = true; }
void systemResetToBootloader(bootloaderRequestType_e t) { UNUSED(t); rebootPending = true; }
void timerInit(void) {}
void failureMode(failureMode_e mode) { UNUSED(mode); }
void indicateFailure(failureMode_e mode, int repeatCount) { UNUSED(mode); UNUSED(repeatCount); }
void debugInit(void) {}
void unusedPinsInit(void) {}
void EXTIInit(void) {}
bool usbCableIsInserted(void) { return false; }
bool usbCableIsActive(void) { return false; }
char _estack; char _Min_Stack_Size;
float clockCyclesToMicrosf(int32_t c) { return c; }
#include "drivers/persistent.h"
static uint32_t persistentObj[PERSISTENT_OBJECT_COUNT];
void persistentObjectInit(void) {}
uint32_t persistentObjectRead(persistentObjectId_e id) { return persistentObj[id]; }
void persistentObjectWrite(persistentObjectId_e id, uint32_t value) { persistentObj[id] = value; }
dmaChannelDescriptor_t dmaDescriptors[1];
int dmaGetHandlerCount(void) { return 0; }

void IOInitGlobal(void) {}
void IOConfigGPIO(IO_t io, ioConfig_t cfg) { UNUSED(io); UNUSED(cfg); }
void IOHi(IO_t io) { UNUSED(io); }
void IOLo(IO_t io) { UNUSED(io); }
void IOToggle(IO_t io) { UNUSED(io); }
void IOWrite(IO_t io, bool hi) { UNUSED(io); UNUSED(hi); }
bool IORead(IO_t io) { UNUSED(io); return false; }
void IOInit(IO_t io, resourceOwner_e owner, uint8_t index) { UNUSED(io); UNUSED(owner); UNUSED(index); }
void IORelease(IO_t io) { UNUSED(io); }
IO_t IOGetByTag(ioTag_t tag) { UNUSED(tag); return NULL; }

// ---------------------------------------------------------------- zumbador
static bool beeperOn = false;
void beeperPwmInit(const ioTag_t tag, uint16_t frequency) { UNUSED(tag); UNUSED(frequency); }
void pwmWriteBeeper(bool on) { beeperOn = on; }
void pwmToggleBeeper(void) { beeperOn = !beeperOn; }
bool bf_beeper(void) { return beeperOn; }

// ---------------------------------------------------------------- ADC (batería y corriente)
static float adcVolts = 0, adcAmps = 0;
void adcInit(const adcConfig_t *config) { UNUSED(config); }
void bf_set_battery(float volts, float amps) { adcVolts = volts; adcAmps = amps; }
uint16_t adcGetValue(adcSource_e source)
{
    switch (source) {
    case ADC_BATTERY: {
        // inversa de voltageAdcToVoltage(), para que el OSD lea la tensión física
        const voltageSensorADCConfig_t *c = voltageSensorADCConfig(VOLTAGE_SENSOR_ADC_VBAT);
        const float mv100 = adcVolts * 100.0f;
        const float v = mv100 * c->vbatresdivmultiplier * (float)(0xFFF * c->vbatresdivval) / ((float)c->vbatscale * 3300.0f / 10.0f);
        return constrain(lrintf(v), 0, 4095);
    }
    case ADC_CURRENT: {
        // currentMeterADCToCentiamps: mV*10000/scale + offset (en 0,01 A)
        const currentSensorADCConfig_t *c = currentSensorADCConfig();
        const float centiamps = adcAmps * 100.0f;
        const float mv = c->scale ? (centiamps - c->offset) * c->scale / 1000.0f : 0.0f;
        return constrain(lrintf(mv * 4096.0f / 3300.0f), 0, 4095);
    }
    default:
        return 0;
    }
}

// ---------------------------------------------------------------- EEPROM en RAM
extern uint8_t eepromData[EEPROM_SIZE];
uint8_t *bf_eeprom(void) { return eepromData; }
int bf_eeprom_size(void) { return EEPROM_SIZE; }

// ---------------------------------------------------------------- giróscopo y acelerómetro
// matriz que lleva del marco del sensor al del dron según la alineación configurada (gyro_1_align + align_board)
static float alignM[3][3];
static float gyroResid[3];
static void computeAlignment(void)
{
    gyroDev_t *dev = virtualGyroDev;
    for (int i = 0; i < 3; i++) {
        vector3_t v = { .v = { 0, 0, 0 } };
        v.v[i] = 1000.0f;
        if (dev->gyroAlign == ALIGN_CUSTOM) {
            alignSensorViaMatrix(&v, &dev->rotationMatrix);
        } else {
            alignSensorViaRotation(&v, dev->gyroAlign);
        }
        for (int k = 0; k < 3; k++) alignM[k][i] = v.v[k] * 1e-3f;
    }
}
static void toSensor(const float in[3], float out[3]) // traspuesta
{
    for (int i = 0; i < 3; i++) out[i] = alignM[0][i] * in[0] + alignM[1][i] * in[1] + alignM[2][i] * in[2];
}
#define GYRO_LSB_PER_RAD (16.4f * 57.29577951f)
void bf_set_gyro(float p, float q, float r)
{
    if (!virtualGyroDev) return;
    // Betaflight: alabeo + a la derecha, cabeceo + morro abajo, guiñada + a la izquierda (vista desde arriba)
    // ejes FLU: +p derecha abajo; +q morro abajo; +r izquierda
    const float in[3] = { p * GYRO_LSB_PER_RAD, q * GYRO_LSB_PER_RAD, r * GYRO_LSB_PER_RAD };
    float s[3]; int16_t o[3];
    toSensor(in, s);
    for (int i = 0; i < 3; i++) {
        const float v = s[i] + gyroResid[i];
        o[i] = constrain(lrintf(v), -32767, 32767);
    }
    virtualGyroSet(virtualGyroDev, o[0], o[1], o[2]);
}
void bf_set_acc(float ax, float ay, float az)
{
    if (!virtualAccDev) return;
    const float k = 256.0f / 9.80665f;
    const float in[3] = { ax * k, ay * k, az * k };
    float s[3];
    toSensor(in, s);
    virtualAccSet(virtualAccDev, constrain(lrintf(s[0]), -32767, 32767), constrain(lrintf(s[1]), -32767, 32767), constrain(lrintf(s[2]), -32767, 32767));
}

// ---------------------------------------------------------------- motores: ESC DShot virtual
static uint16_t dshotValue[MAX_SUPPORTED_MOTORS];
static uint16_t dshotPending[MAX_SUPPORTED_MOTORS];
static uint32_t dshotFrames = 0;
static pwmOutputPort_t simMotors[MAX_SUPPORTED_MOTORS];
FAST_DATA_ZERO_INIT bool useDshotTelemetry = false;
FAST_DATA_ZERO_INIT dshotTelemetryCycleCounters_t dshotDMAHandlerCycleCounters;
static uint16_t simErpmRaw[MAX_SUPPORTED_MOTORS];

int bf_motor_value(int i) { return (i >= 0 && i < MAX_SUPPORTED_MOTORS) ? dshotValue[i] : 0; }
int bf_motor_frame_count(void) { return dshotFrames; }

static uint16_t encodeErpm(float erpm)
{
    // periodo eléctrico en us con mantisa de 9 bits y exponente de 3, como en DShot bidireccional
    if (erpm < 60.0f * 1e6f / 65408.0f) return 0x0fff;
    uint32_t period = lrintf(60.0f * 1e6f / erpm);
    if (period < 1) period = 1;
    uint32_t e = 0;
    while (period > 0x1ff) { period = (period + 1) >> 1; e++; }
    if (e > 7) return 0x0fff;
    return (uint16_t)((e << 9) | period);
}
void bf_set_erpm(int i, float erpm, bool valid)
{
    if (i < 0 || i >= MAX_SUPPORTED_MOTORS) return;
    simErpmRaw[i] = valid ? encodeErpm(erpm) : 0x0fff;
}

static bool simDshotEnable(void) { return true; }
static void simDshotNop(void) {}
static bool simDshotIsEnabled(unsigned index) { UNUSED(index); return true; }
static bool simDshotIdle(unsigned index) { return dshotPending[index] == 0; }
static void simDshotWriteInt(uint8_t index, uint16_t value)
{
    if (index >= dshotMotorCount) return;
    if (dshotCommandIsProcessing()) {
        value = dshotCommandGetCurrent(index);
    }
    dshotPending[index] = value;
}
static void simDshotWrite(uint8_t index, float value) { simDshotWriteInt(index, lrintf(value)); }
static bool simDshotDecode(void)
{
#ifdef USE_DSHOT_TELEMETRY
    if (!useDshotTelemetry) return true;
    for (int i = 0; i < dshotMotorCount; i++) dshotTelemetryState.motorState[i].rawValue = simErpmRaw[i];
    dshotTelemetryState.rawValueState = DSHOT_RAW_VALUE_STATE_NOT_PROCESSED;
#endif
    return true;
}
static void simDshotComplete(void)
{
    if (!dshotCommandQueueEmpty()) {
        if (!dshotCommandOutputIsEnabled(dshotMotorCount)) return;
    }
    for (int i = 0; i < dshotMotorCount; i++) dshotValue[i] = dshotPending[i];
    dshotFrames++;
}
static void simDshotRequestTelemetry(unsigned index) { UNUSED(index); }
static const motorVTable_t simDshotVTable = {
    .postInit = motorPostInitNull,
    .enable = simDshotEnable,
    .disable = simDshotNop,
    .isMotorEnabled = simDshotIsEnabled,
    .decodeTelemetry = simDshotDecode,
    .write = simDshotWrite,
    .writeInt = simDshotWriteInt,
    .updateComplete = simDshotComplete,
    .convertExternalToMotor = dshotConvertFromExternal,
    .convertMotorToExternal = dshotConvertToExternal,
    .shutdown = simDshotNop,
    .requestTelemetry = simDshotRequestTelemetry,
    .isMotorIdle = simDshotIdle,
};
bool dshotPwmDevInit(motorDevice_t *device, const motorDevConfig_t *config)
{
    device->vTable = &simDshotVTable;
    dshotMotorCount = device->count;
    useDshotTelemetry = config->useDshotTelemetry;
    for (int i = 0; i < dshotMotorCount; i++) { pwmMotors[i].enabled = true; simMotors[i].enabled = true; }
    return true;
}
bool motorPwmDevInit(motorDevice_t *device, const motorDevConfig_t *config, uint16_t idlePulse)
{
    // el simulador siempre usa DShot; si la configuración trae otro protocolo se trata igual
    UNUSED(idlePulse);
    return dshotPwmDevInit(device, config);
}
pwmOutputPort_t *pwmGetMotors(void) { return pwmMotors; }
bool isDshotBitbangActive(const motorDevConfig_t *c) { UNUSED(c); return false; }
void servoDevInit(const servoDevConfig_t *c) { UNUSED(c); }
void servoWrite(uint8_t index, float value) { UNUSED(index); UNUSED(value); }

// ---------------------------------------------------------------- puertos serie virtuales
#define VS_RX 2048
#define VS_TX 8192
#define VS_CAP 65536
typedef struct {
    serialPort_t port;
    uint8_t rx[VS_RX];
    uint8_t tx[4];
    uint8_t cap[VS_CAP];          // lo que envía el firmware, para la aplicación
    uint32_t capHead, capTail;
    bool open;
} vserial_t;
static vserial_t vports[SERIAL_PORT_COUNT];
static const struct serialPortVTable vsVTable;

static vserial_t *vsById(serialPortIdentifier_e id)
{
    const int k = findSerialPortIndexByIdentifier(id);
    return (k >= 0 && k < SERIAL_PORT_COUNT) ? &vports[k] : NULL;
}
serialPort_t *serTcpOpen(serialPortIdentifier_e id, serialReceiveCallbackPtr cb, void *cbData, uint32_t baud, portMode_e mode, portOptions_e options)
{
    vserial_t *s = vsById(id);
    if (!s) return NULL;
    memset(&s->port, 0, sizeof(s->port));
    s->open = true;
    s->port.vTable = &vsVTable;
    s->port.rxBufferSize = VS_RX; s->port.txBufferSize = sizeof(s->tx);
    s->port.rxBuffer = s->rx; s->port.txBuffer = s->tx;
    s->port.rxCallback = cb; s->port.rxCallbackData = cbData;
    s->port.mode = mode; s->port.baudRate = baud; s->port.options = options;
    return &s->port;
}
static uint32_t vsRxWaiting(const serialPort_t *p) { return (p->rxBufferHead + VS_RX - p->rxBufferTail) % VS_RX; }
static uint32_t vsTxFree(const serialPort_t *p) { UNUSED(p); return VS_TX; }
static bool vsTxEmpty(const serialPort_t *p) { UNUSED(p); return true; }
static uint8_t vsRead(serialPort_t *p) { const uint8_t c = p->rxBuffer[p->rxBufferTail]; p->rxBufferTail = (p->rxBufferTail + 1) % VS_RX; return c; }
static void osdFeed(uint8_t c);
static serialPort_t *mspVtxPort = NULL;
static void vsWrite(serialPort_t *p, uint8_t ch)
{
    vserial_t *s = (vserial_t *)p;
    s->cap[s->capHead] = ch;
    s->capHead = (s->capHead + 1) % VS_CAP;
    if (s->capHead == s->capTail) s->capTail = (s->capTail + 1) % VS_CAP;
    if (p == mspVtxPort) osdFeed(ch);
}
static void vsSetBaud(serialPort_t *p, uint32_t b) { p->baudRate = b; }
static void vsSetMode(serialPort_t *p, portMode_e m) { p->mode = m; }
static const struct serialPortVTable vsVTable = {
    .serialWrite = vsWrite, .serialTotalRxWaiting = vsRxWaiting, .serialTotalTxFree = vsTxFree, .serialRead = vsRead,
    .serialSetBaudRate = vsSetBaud, .isSerialTransmitBufferEmpty = vsTxEmpty, .setMode = vsSetMode,
};
static void vsPush(vserial_t *s, const uint8_t *d, int n)
{
    if (!s || !s->open) return;
    for (int i = 0; i < n; i++) {
        if (s->port.rxCallback) {
            s->port.rxCallback(d[i], s->port.rxCallbackData);
        } else {
            s->port.rxBuffer[s->port.rxBufferHead] = d[i];
            s->port.rxBufferHead = (s->port.rxBufferHead + 1) % VS_RX;
        }
    }
}
static int vsPull(vserial_t *s, uint8_t *dst, int max)
{
    int n = 0;
    while (s && n < max && s->capTail != s->capHead) { dst[n++] = s->cap[s->capTail]; s->capTail = (s->capTail + 1) % VS_CAP; }
    return n;
}
int bf_uart_tx_read(int uart, uint8_t *dst, int max) { return (uart >= 0 && uart < SERIAL_PORT_COUNT) ? vsPull(&vports[uart], dst, max) : 0; }

// CLI de la aplicación: puerto propio, no ocupa ninguno de los UART de la configuración
static vserial_t cliV;
static uint8_t cliOut[1 << 18];
static uint32_t cliOutN = 0;
static void cliWriteByte(serialPort_t *p, uint8_t ch) { UNUSED(p); if (cliOutN < sizeof(cliOut) - 1) cliOut[cliOutN++] = ch; }
static const struct serialPortVTable cliVTable = {
    .serialWrite = cliWriteByte, .serialTotalRxWaiting = vsRxWaiting, .serialTotalTxFree = vsTxFree, .serialRead = vsRead,
    .serialSetBaudRate = vsSetBaud, .isSerialTransmitBufferEmpty = vsTxEmpty, .setMode = vsSetMode,
};
int bf_cli_exec(const char *str, int n)
{
    cliOutN = 0;
    if (!cliMode) {
        memset(&cliV.port, 0, sizeof(cliV.port));
        cliV.open = true;
        cliV.port.vTable = &cliVTable;
        cliV.port.rxBuffer = cliV.rx; cliV.port.rxBufferSize = VS_RX;
        cliV.port.txBuffer = cliV.tx; cliV.port.txBufferSize = sizeof(cliV.tx);
        cliV.port.baudRate = 115200; cliV.port.mode = MODE_RXTX;
        cliEnter(&cliV.port, true);
    }
    for (int i = 0; i < n && !rebootPending; ) {
        const int k = MIN(n - i, 256);
        vsPush(&cliV, (const uint8_t *)str + i, k);
        i += k;
        cliProcess();
    }
    cliOut[cliOutN] = 0;
    return cliOutN;
}
const char *bf_cli_output(void) { return (const char *)cliOut; }
bool bf_cli_active(void) { return cliMode; }
int bf_setting_get(const char *name, char *dst, int max) { return cliGetSettingByName(name, dst, max); }
bool bf_setting_set(const char *cmd) { return cliSetSettingByName(cmd); }

// ---------------------------------------------------------------- receptor ELRS por CRSF
static void crsfSend(uint8_t type, const uint8_t *payload, int len)
{
    uint8_t f[64]; int n = 0;
    f[n++] = 0xC8; f[n++] = len + 2; f[n++] = type;
    memcpy(&f[n], payload, len); n += len;
    uint8_t crc = 0;
    for (int i = 2; i < n; i++) crc = crc8_dvb_s2(crc, f[i]);
    f[n++] = crc;
    const serialPortConfig_t *pc = findSerialPortConfig(FUNCTION_RX_SERIAL);
    if (!pc) return;
    vsPush(vsById(pc->identifier), f, n);
}
void bf_rx_channels(const uint16_t *us, int count)
{
    uint8_t p[22] = { 0 };
    uint32_t acc = 0; int bits = 0, o = 0;
    for (int i = 0; i < 16; i++) {
        const float u = (i < count) ? us[i] : 988.0f;
        // 988..2012 us <-> 172..1811
        uint32_t v = constrain(lrintf((u - 988.0f) * (1811.0f - 172.0f) / 1024.0f + 172.0f), 0, 2047);
        acc |= v << bits; bits += 11;
        while (bits >= 8) { p[o++] = acc & 0xff; acc >>= 8; bits -= 8; }
    }
    crsfSend(0x16, p, 22);
}
void bf_rx_link(int lq, int rssi_dbm, int snr, int rfmode, int txpower_mw)
{
    static const uint16_t pw[] = { 0, 10, 25, 100, 500, 1000, 2000, 250, 50 };
    int pi = 0; for (int i = 0; i < 9; i++) if (pw[i] == txpower_mw) pi = i;
    const uint8_t p[10] = { (uint8_t)(-rssi_dbm), (uint8_t)(-rssi_dbm + 3), (uint8_t)lq, (uint8_t)(int8_t)snr, 0, (uint8_t)rfmode, (uint8_t)pi, (uint8_t)(-rssi_dbm), (uint8_t)lq, (uint8_t)(int8_t)snr };
    crsfSend(0x14, p, 10);
}

// ---------------------------------------------------------------- OSD: decodifica MSP DisplayPort como el VTX HDZero
#define OSD_MAXC 60
#define OSD_MAXR 22
static uint16_t osdWork[OSD_MAXR * OSD_MAXC], osdShown[OSD_MAXR * OSD_MAXC];
static int osdCols = 50, osdRows = 18, osdFrames = 0;
static struct { int st; uint8_t len, cmd, ck, n; uint8_t buf[256]; } mspRx;
static void osdMessage(void)
{
    if (mspRx.cmd != 182 || mspRx.len < 1) return;    // MSP_DISPLAYPORT
    switch (mspRx.buf[0]) {
    case 2: memset(osdWork, 0, sizeof(osdWork)); break;                    // borrar
    case 3: {                                                              // escribir texto
        const int row = mspRx.buf[1], col = mspRx.buf[2], attr = mspRx.buf[3];
        for (int i = 4; i < mspRx.len; i++) {
            const int c = col + i - 4;
            if (row < OSD_MAXR && c < OSD_MAXC && mspRx.buf[i]) osdWork[row * OSD_MAXC + c] = mspRx.buf[i] | (attr << 8);
            else if (!mspRx.buf[i]) break;
        }
        break; }
    case 4: memcpy(osdShown, osdWork, sizeof(osdShown)); osdFrames++; break; // mostrar
    default: break;
    }
}
static void osdFeed(uint8_t c)
{
    switch (mspRx.st) {
    case 0: mspRx.st = (c == '$') ? 1 : 0; break;
    case 1: mspRx.st = (c == 'M') ? 2 : 0; break;
    case 2: mspRx.st = (c == '>' || c == '<') ? 3 : 0; break;
    case 3: mspRx.len = c; mspRx.ck = c; mspRx.st = 4; break;
    case 4: mspRx.cmd = c; mspRx.ck ^= c; mspRx.n = 0; mspRx.st = mspRx.len ? 5 : 6; break;
    case 5: mspRx.buf[mspRx.n++] = c; mspRx.ck ^= c; if (mspRx.n >= mspRx.len) mspRx.st = 6; break;
    case 6: if (c == mspRx.ck) osdMessage(); mspRx.st = 0; break;
    }
}
static void mspToFc(uint8_t cmd, const uint8_t *payload, int len)
{
    if (!mspVtxPort) return;
    uint8_t f[64]; int n = 0; uint8_t ck = 0;
    f[n++] = '$'; f[n++] = 'M'; f[n++] = '<'; f[n++] = len; f[n++] = cmd;
    ck = len ^ cmd;
    for (int i = 0; i < len; i++) { f[n++] = payload[i]; ck ^= payload[i]; }
    f[n++] = ck;
    vsPush((vserial_t *)mspVtxPort, f, n);
}
int bf_osd_dims(int *cols, int *rows) { *cols = osdCols; *rows = osdRows; return OSD_MAXC; }
const uint16_t *bf_osd_screen(void) { return osdShown; }
int bf_osd_frame(void) { return osdFrames; }

// ---------------------------------------------------------------- arranque y bucle
// Los "diff" no listan lo que la placa real trae por defecto: se garantiza receptor CRSF, OSD por MSP en HD y DShot bidireccional
static void simEnsurePorts(void)
{
    if (!findSerialPortConfig(FUNCTION_RX_SERIAL)) serialFindPortConfigurationMutable(SERIAL_PORT_UART9)->functionMask = FUNCTION_RX_SERIAL;
    if (!findSerialPortConfig(FUNCTION_VTX_MSP)) {
        serialPortConfig_t *c = serialFindPortConfigurationMutable(SERIAL_PORT_USART10);
        c->functionMask = FUNCTION_VTX_MSP | FUNCTION_MSP;
        c->msp_baudrateIndex = BAUD_115200;
    }
    rxConfigMutable()->serialrx_provider = SERIALRX_CRSF;
    if (motorConfig()->dev.motorProtocol < MOTOR_PROTOCOL_DSHOT150 || motorConfig()->dev.motorProtocol > MOTOR_PROTOCOL_PROSHOT1000) motorConfigMutable()->dev.motorProtocol = MOTOR_PROTOCOL_DSHOT600;
    vcdProfileMutable()->video_system = VIDEO_SYSTEM_HD;
    batteryConfigMutable()->voltageMeterSource = VOLTAGE_METER_ADC;
    batteryConfigMutable()->currentMeterSource = CURRENT_METER_ADC;
    // la calibración del acelerómetro del CLI es la del sensor de su placa real: aquí el sensor es perfecto
    memset(&accelerometerConfigMutable()->accZero, 0, sizeof(accelerometerConfigMutable()->accZero));
    accelerometerConfigMutable()->accZero.values.calibrationCompleted = 1;
    accelerometerConfigMutable()->accelerometerTrims.values.roll = 0; accelerometerConfigMutable()->accelerometerTrims.values.pitch = 0;
    featureDisableImmediate(FEATURE_ESC_SENSOR | FEATURE_RX_MSP | FEATURE_RX_SPI | FEATURE_GPS | FEATURE_LED_STRIP);
    featureEnableImmediate(FEATURE_RX_SERIAL | FEATURE_OSD);
}
void bf_boot(void)
{
    // mismo orden que main()/init() del firmware
    printfSerialInit();
    systemInit();
    initPhase1();
    simEnsurePorts();
    initPhase2();
    initPhase3();
    tasksInit();
    computeAlignment();
    // puerto MSP hacia el VTX (el que lleve VTX_MSP o DisplayPort)
    const serialPortConfig_t *pc = findSerialPortConfig(FUNCTION_VTX_MSP);
    vserial_t *s = pc ? vsById(pc->identifier) : NULL;
    mspVtxPort = (s && s->open) ? &s->port : NULL;
    const uint8_t canvas[2] = { 50, 18 };
    mspToFc(188, canvas, 2);                         // MSP_SET_OSD_CANVAS, como hace HDZero
}
void bf_tick(void)
{
    simTimeUs += 125;
    scheduler();      // giróscopo + filtros + PID + una tarea
    scheduler();      // y hueco para otra tarea de fondo
}
bool bf_reboot_requested(void) { return rebootPending; }
bool bf_armed(void) { return ARMING_FLAG(ARMED); }
uint32_t bf_arming_flags(void) { return getArmingDisableFlags(); }
int bf_pole_count(void) { return motorConfig()->motorPoleCount; }
float bf_angle(int axis) { return attitude.raw[axis]; }
float bf_debug_value(int id)
{
    if (id < 3) return gyro.gyroADCf[id];
    if (id < 6) return pidData[id - 3].P;
    if (id < 9) return pidData[id - 6].I;
    if (id < 12) return pidData[id - 9].D;
    if (id < 15) return pidData[id - 12].F;
    if (id < 18) return getSetpointRate(id - 15);
    if (id < 21) return pidData[id - 18].Sum;
    if (id == 21) return mixerGetThrottle();
    return 0;
}
