/*
 * SIMFPV: plataforma "virtual" de Betaflight para el simulador (GPL v3, como Betaflight).
 * Reloj, giróscopo, acelerómetro, ESC DShot, ADC y puertos serie simulados; un solo hilo.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "common/utils.h"
#include "drivers/serial_uart_types.h"

#define TARGET_BOARD_IDENTIFIER "SIMF"

#define ENABLE_SIMULATOR_MULTITHREAD 0
#define ENABLE_GAZEBO_BRIDGE 0

#define SYSTEM_HSE_MHZ 0
#define DEFAULT_CPU_OVERCLOCK 0
#define DMA_RAM
#define DMA_RW_AXI
#define DMA_RAM_R
#define DMA_RAM_W
#define DMA_RAM_RW
#define DMA_DATA_ZERO_INIT
#define DMA_DATA
#define STATIC_DMA_DATA_AUTO

// configuración en memoria (la guarda la aplicación)
#define CONFIG_IN_RAM
#define EEPROM_SIZE     32768

#define U_ID_0 0x53494d46
#define U_ID_1 0x50565f47
#define U_ID_2 0x44454c41

#undef TASK_GYROPID_DESIRED_PERIOD
#define TASK_GYROPID_DESIRED_PERIOD     125
#undef SCHEDULER_DELAY_LIMIT
#define SCHEDULER_DELAY_LIMIT           1
#define TASK_EXEC_TIME_CLAMP_US         100

#define USE_VIRTUAL_LED
#define USE_ACC
#define USE_VIRTUAL_ACC
#define USE_GYRO
#define USE_VIRTUAL_GYRO
#define VIRTUAL_GYRO_SAMPLE_RATE_HZ 8000

#define USE_ADC
#define DEFAULT_VOLTAGE_METER_SOURCE VOLTAGE_METER_ADC   // si no, el CLI anula vbat_sag_compensation al guardar
#define DEFAULT_CURRENT_METER_SOURCE CURRENT_METER_ADC
#define USE_BEEPER
#define USABLE_TIMER_CHANNEL_COUNT 0

#define USE_UART1
#define USE_UART2
#define USE_UART3
#define USE_UART4
#define USE_UART5
#define USE_UART6
#define USE_UART7
#define USE_UART8
#define USE_UART9
#define USE_UART10

#define DEFAULT_FEATURES        (FEATURE_OSD | FEATURE_TELEMETRY)
#define DEFAULT_RX_FEATURE      FEATURE_RX_SERIAL
#define SERIALRX_PROVIDER       SERIALRX_CRSF

#ifndef USE_PWM_OUTPUT
#define USE_PWM_OUTPUT
#endif

#define USE_BLACKBOX
#define USE_DYN_IDLE
#define USE_DYN_NOTCH_FILTER
#define USE_RPM_FILTER

#undef USE_STACK_CHECK
#undef USE_DASHBOARD
#undef USE_VCP
#undef USE_RX_PPM
#undef USE_RX_PWM
#undef USE_LED_STRIP
#undef USE_RESOURCE_MGMT
#undef USE_CAMERA_CONTROL
#undef USE_SERIAL_4WAY_BLHELI_BOOTLOADER
#undef USE_SERIAL_4WAY_SK_BOOTLOADER
#undef USE_MAX7456
#undef USE_VTX_RTC6705
#undef USE_DSHOT_BITBANG
#undef USE_DSHOT_DMAR
#undef USE_MAG
#undef USE_BARO
#undef USE_GPS
#undef USE_RANGEFINDER
#undef USE_SERVOS_HW
#undef USE_I2C
#undef USE_SPI
#undef USE_RTC_TIME_HW
#undef USE_SPEKTRUM_BIND
#undef USE_SPEKTRUM_BIND_PLUG
#undef USE_ESC_SENSOR
#undef USE_ESC_SENSOR_INFO
#undef USE_ESC_SENSOR_TELEMETRY
#undef USE_GYRO_REGISTER_DUMP
#undef USE_SERIAL_PASSTHROUGH

#define TARGET_FLASH_SIZE 2048
#define DEFIO_NO_PORTS
#define FLASH_PAGE_SIZE (0x400)

extern uint32_t SystemCoreClock;

typedef enum { Mode_TEST = 0x0, Mode_Out_PP = 0x10 } GPIO_Mode;
typedef enum {RESET = 0, SET = !RESET} FlagStatus, ITStatus;
typedef enum {DISABLE = 0, ENABLE = !DISABLE} FunctionalState;
typedef enum {TEST_IRQ = 0 } IRQn_Type;
typedef struct { void* test; } DMA_TypeDef;
typedef struct { void* test; } DMA_Channel_TypeDef;
typedef struct { void* test; } DMA_InitTypeDef;

uint8_t DMA_GetFlagStatus(void *);
void DMA_Cmd(DMA_Channel_TypeDef*, FunctionalState );
void DMA_ClearFlag(uint32_t);

struct spiResource_s;
struct quadSpiResource_s;
struct octoSpiResource_s;
struct i2cResource_s;

#define USART1 ((usartResource_t *)0x0001)
#define USART2 ((usartResource_t *)0x0002)
#define USART3 ((usartResource_t *)0x0003)
#define UART4 ((usartResource_t *)0x0004)
#define UART5 ((usartResource_t *)0x0005)
#define USART6 ((usartResource_t *)0x0006)
#define UART7 ((usartResource_t *)0x0007)
#define UART8 ((usartResource_t *)0x0008)
#define UART9 ((usartResource_t *)0x0009)
#define USART10 ((usartResource_t *)0x000A)
