#pragma once

#include <stdint.h>

#include "espnow_protocol.h"
#include "thresholds.h"
#include "ultrasonic_sensor.h"

#if defined(TBS_ALERT_PROBE) && TBS_ALERT_PROBE

void alertProbeInit();
void alertProbeOnRead(uint8_t wireSlot, const SensorReading &reading);
void alertProbeOnOut(uint8_t wireSlot, float outCm, bool hasOut);
void alertProbeOnBuzzer(uint8_t state); // 0=OFF, 1=BEEP, 2=CONT
void alertProbeOnTx(const espnow_sensor_msg_t &msg);
int64_t alertProbeNowUs();
void alertProbeOnLoop(int64_t startUs);

#else

inline void alertProbeInit() {}
inline void alertProbeOnRead(uint8_t, const SensorReading &) {}
inline void alertProbeOnOut(uint8_t, float, bool) {}
inline void alertProbeOnBuzzer(uint8_t) {}
inline void alertProbeOnTx(const espnow_sensor_msg_t &) {}
inline int64_t alertProbeNowUs() { return 0; }
inline void alertProbeOnLoop(int64_t) {}

#endif
