#pragma once

#include <stdint.h>

#include "thresholds.h"
#include "ultrasonic_sensor.h"

#if defined(TBS_FIELD_LOG) && TBS_FIELD_LOG

void fieldLogBeginCycle();
void fieldLogRecordSkipped(uint8_t wireSlot, sensor_health_t health);
void fieldLogRecordSample(uint8_t wireSlot,
                          const SensorReading &reading,
                          float outCm,
                          bool hasOut,
                          sensor_health_t health,
                          uint8_t holdFlag);
void fieldLogEmit(uint32_t nowMs);

#else

inline void fieldLogBeginCycle() {}
inline void fieldLogRecordSkipped(uint8_t, sensor_health_t) {}
inline void fieldLogRecordSample(uint8_t,
                                 const SensorReading &,
                                 float,
                                 bool,
                                 sensor_health_t,
                                 uint8_t) {}
inline void fieldLogEmit(uint32_t) {}

#endif
