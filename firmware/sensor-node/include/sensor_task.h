#pragma once

#include <stdint.h>
#include "thresholds.h"

extern const uint8_t SENSOR_ESPNOW_SLOT[SENSOR_COUNT];
void sensorTask(void *pvParameters);
