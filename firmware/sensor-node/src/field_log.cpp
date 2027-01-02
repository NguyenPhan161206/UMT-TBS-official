#include "field_log.h"

#if defined(TBS_FIELD_LOG) && TBS_FIELD_LOG

#include <Arduino.h>
#include <math.h>
#include <stdio.h>

#include "espnow_protocol.h"
#include "shared_state.h"

namespace {

struct SlotSnapshot {
    float rawCm;
    bool hasRaw;
    char cls;
    float outCm;
    bool hasOut;
    uint8_t health;
    uint8_t hold;
};

SlotSnapshot s_slots[ESPNOW_SENSOR_SLOT_COUNT];

char classifyReading(const SensorReading &r)
{
    if (r.error == nullptr) {
        return 'V';
    }
    if (r.durationUs == 0) {
        if (r.error[0] == 'E') {
            return 'K'; // Echo bi giu HIGH
        }
        return 'N'; // NO_ECHO timeout
    }
    if (r.distanceCm < MIN_DISTANCE_CM) {
        return 'B'; // BELOW_MIN
    }
    if (r.distanceCm > MAX_DISTANCE_CM) {
        return 'O'; // OVER_MAX
    }
    return 'N';
}

void formatFloatOrNan(char *buf, size_t len, bool hasVal, float val)
{
    if (hasVal && isfinite(val)) {
        snprintf(buf, len, "%.1f", val);
    } else {
        snprintf(buf, len, "nan");
    }
}

uint8_t computeWorstZone()
{
    uint8_t worst = SENSOR_ZONE_SAFE;
    for (uint8_t s = 0; s < ESPNOW_SENSOR_SLOT_COUNT; ++s) {
        if (!s_slots[s].hasOut || !isfinite(s_slots[s].outCm) || s_slots[s].outCm <= 0.0f) {
            continue;
        }
        if (s_slots[s].health == SENSOR_HEALTH_DISCONNECTED ||
            s_slots[s].health == SENSOR_HEALTH_STALE) {
            continue;
        }
        if (s_slots[s].outCm <= (float)SENSOR_DANGER_CM) {
            return SENSOR_ZONE_DANGER;
        }
        if (s_slots[s].outCm <= (float)SENSOR_CAUTION_CM) {
            worst = SENSOR_ZONE_CAUTION;
        }
    }
    return worst;
}

} // namespace

void fieldLogBeginCycle()
{
    for (uint8_t s = 0; s < ESPNOW_SENSOR_SLOT_COUNT; ++s) {
        s_slots[s].rawCm = 0.0f;
        s_slots[s].hasRaw = false;
        s_slots[s].cls = 'S';
        s_slots[s].outCm = 0.0f;
        s_slots[s].hasOut = false;
        s_slots[s].health = (uint8_t)SENSOR_HEALTH_DISCONNECTED;
        s_slots[s].hold = 0;
    }
}

void fieldLogRecordSkipped(uint8_t wireSlot, sensor_health_t health)
{
    if (wireSlot >= ESPNOW_SENSOR_SLOT_COUNT) {
        return;
    }
    s_slots[wireSlot].hasRaw = false;
    s_slots[wireSlot].cls = 'S';
    s_slots[wireSlot].hasOut = false;
    s_slots[wireSlot].health = (uint8_t)health;
    s_slots[wireSlot].hold = 0;
}

void fieldLogRecordSample(uint8_t wireSlot,
                          const SensorReading &reading,
                          float outCm,
                          bool hasOut,
                          sensor_health_t health,
                          uint8_t holdFlag)
{
    if (wireSlot >= ESPNOW_SENSOR_SLOT_COUNT) {
        return;
    }
    s_slots[wireSlot].hasRaw = (reading.durationUs > 0);
    s_slots[wireSlot].rawCm = reading.distanceCm;
    s_slots[wireSlot].cls = classifyReading(reading);
    s_slots[wireSlot].hasOut = hasOut;
    s_slots[wireSlot].outCm = outCm;
    s_slots[wireSlot].health = (uint8_t)health;
    s_slots[wireSlot].hold = holdFlag;
}

void fieldLogEmit(uint32_t nowMs)
{
    char rawStr[6][12];
    char outStr[6][12];
    for (uint8_t s = 0; s < ESPNOW_SENSOR_SLOT_COUNT; ++s) {
        formatFloatOrNan(rawStr[s], sizeof(rawStr[s]), s_slots[s].hasRaw, s_slots[s].rawCm);
        formatFloatOrNan(outStr[s], sizeof(outStr[s]), s_slots[s].hasOut, s_slots[s].outCm);
    }

    uint8_t zone = computeWorstZone();
    // Chỉ là mức cảnh báo dự kiến, không phản ánh chân còi hay âm thanh thật.
    uint8_t buzExpected = sharedStateGetMute() ? 0 : zone;

    Serial.printf(
        "FT t=%lu raw=[%s,%s,%s,%s,%s,%s] cls=[%c,%c,%c,%c,%c,%c] "
        "out=[%s,%s,%s,%s,%s,%s] h=[%u,%u,%u,%u,%u,%u] zone=%u buz=%u "
        "hold=[%u,%u,%u,%u,%u,%u]\n",
        (unsigned long)nowMs,
        rawStr[0], rawStr[1], rawStr[2], rawStr[3], rawStr[4], rawStr[5],
        s_slots[0].cls, s_slots[1].cls, s_slots[2].cls,
        s_slots[3].cls, s_slots[4].cls, s_slots[5].cls,
        outStr[0], outStr[1], outStr[2], outStr[3], outStr[4], outStr[5],
        (unsigned)s_slots[0].health, (unsigned)s_slots[1].health,
        (unsigned)s_slots[2].health, (unsigned)s_slots[3].health,
        (unsigned)s_slots[4].health, (unsigned)s_slots[5].health,
        (unsigned)zone, (unsigned)buzExpected,
        (unsigned)s_slots[0].hold, (unsigned)s_slots[1].hold,
        (unsigned)s_slots[2].hold, (unsigned)s_slots[3].hold,
        (unsigned)s_slots[4].hold, (unsigned)s_slots[5].hold);
}

#endif
