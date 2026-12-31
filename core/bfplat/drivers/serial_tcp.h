/* SIMFPV: puertos serie virtuales (sustituye a serial_tcp.h de SITL). GPL v3. */
#pragma once
#include "io/serial.h"
#include "drivers/serial.h"
serialPort_t *serTcpOpen(serialPortIdentifier_e id, serialReceiveCallbackPtr rxCallback, void *rxCallbackData, uint32_t baudRate, portMode_e mode, portOptions_e options);
