#include "alert_probe.h"

#if defined(TBS_ALERT_PROBE) && TBS_ALERT_PROBE

#include <Arduino.h>
#include <math.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>

namespace {

enum class EvKind : uint8_t { RD, OUT, BUZ, TX, LOOP };

struct ProbeEvent {
    EvKind kind;
    uint8_t slot;
    uint8_t val8;
    char cls;
    uint16_t seq;
    int64_t tUs;
    float distCm;
};

QueueHandle_t s_queue = nullptr;
int8_t s_prevRawZone[ESPNOW_SENSOR_SLOT_COUNT] = {-1, -1, -1, -1, -1, -1};
int8_t s_prevOutZone[ESPNOW_SENSOR_SLOT_COUNT] = {-1, -1, -1, -1, -1, -1};
int8_t s_prevBuzState = -1;
int8_t s_prevTxZone = -1;

char classifyRaw(const SensorReading &r)
{
    if (r.error == nullptr) return 'V';
    if (r.durationUs == 0) return (r.error[0] == 'E') ? 'K' : 'N';
    if (r.distanceCm < MIN_DISTANCE_CM) return 'B';
    if (r.distanceCm > MAX_DISTANCE_CM) return 'O';
    return 'N';
}

int8_t zoneFromDist(bool valid, float cm)
{
    if (!valid || !isfinite(cm) || cm <= 0.0f) return 3; // invalid
    if (cm <= (float)SENSOR_DANGER_CM) return (int8_t)SENSOR_ZONE_DANGER;
    if (cm <= (float)SENSOR_CAUTION_CM) return (int8_t)SENSOR_ZONE_CAUTION;
    return (int8_t)SENSOR_ZONE_SAFE;
}

uint8_t msgWorstZone(const espnow_sensor_msg_t &msg)
{
    uint8_t worst = SENSOR_ZONE_SAFE;
    for (uint8_t s = 0; s < ESPNOW_SENSOR_SLOT_COUNT; ++s) {
        if (!msg.valid[s] || msg.distance_cm[s] <= 0.0f) continue;
        if (msg.health[s] == SENSOR_HEALTH_DISCONNECTED || msg.health[s] == SENSOR_HEALTH_STALE) {
            continue;
        }
        if (msg.distance_cm[s] <= (float)SENSOR_DANGER_CM) return SENSOR_ZONE_DANGER;
        if (msg.distance_cm[s] <= (float)SENSOR_CAUTION_CM) worst = SENSOR_ZONE_CAUTION;
    }
    return worst;
}

void pushEvent(const ProbeEvent &ev)
{
    if (s_queue != nullptr) {
        xQueueSend(s_queue, &ev, 0);
    }
}

void printerTask(void *pvParameters)
{
    (void)pvParameters;
    ProbeEvent ev;
    for (;;) {
        if (xQueueReceive(s_queue, &ev, portMAX_DELAY) != pdTRUE) {
            continue;
        }
        switch (ev.kind) {
        case EvKind::RD:
            if (isfinite(ev.distCm)) {
                Serial.printf("AL RD s=%u t=%lld cls=%c raw=%.1f\n",
                              (unsigned)ev.slot, (long long)ev.tUs, ev.cls, ev.distCm);
            } else {
                Serial.printf("AL RD s=%u t=%lld cls=%c raw=nan\n",
                              (unsigned)ev.slot, (long long)ev.tUs, ev.cls);
            }
            break;
        case EvKind::OUT:
            if (isfinite(ev.distCm)) {
                Serial.printf("AL OUT s=%u t=%lld zone=%u d=%.1f\n",
                              (unsigned)ev.slot, (long long)ev.tUs, (unsigned)ev.val8, ev.distCm);
            } else {
                Serial.printf("AL OUT s=%u t=%lld zone=%u d=nan\n",
                              (unsigned)ev.slot, (long long)ev.tUs, (unsigned)ev.val8);
            }
            break;
        case EvKind::BUZ: {
            const char *st = (ev.val8 == 2) ? "CONT" : (ev.val8 == 1) ? "BEEP" : "OFF";
            Serial.printf("AL BUZ t=%lld st=%s\n", (long long)ev.tUs, st);
            break;
        }
        case EvKind::TX:
            Serial.printf("AL TX seq=%u t=%lld zone=%u\n",
                          (unsigned)ev.seq, (long long)ev.tUs, (unsigned)ev.val8);
            break;
        case EvKind::LOOP:
            Serial.printf("AL LOOP dt=%lld\n", (long long)ev.tUs);
            break;
        }
    }
}

} // namespace

void alertProbeInit()
{
    if (s_queue != nullptr) return;
    s_queue = xQueueCreate(64, sizeof(ProbeEvent));
    if (s_queue != nullptr) {
        xTaskCreatePinnedToCore(printerTask, "AlertProbe", 3072, nullptr, 1, nullptr, 0);
    }
}

int64_t alertProbeNowUs()
{
    return esp_timer_get_time();
}

void alertProbeOnRead(uint8_t wireSlot, const SensorReading &reading)
{
    if (wireSlot >= ESPNOW_SENSOR_SLOT_COUNT) return;
    int64_t tUs = esp_timer_get_time();
    int8_t rz = zoneFromDist(reading.error == nullptr, reading.distanceCm);
    if (rz == s_prevRawZone[wireSlot]) return;
    s_prevRawZone[wireSlot] = rz;

    ProbeEvent ev{};
    ev.kind = EvKind::RD;
    ev.slot = wireSlot;
    ev.cls = classifyRaw(reading);
    ev.tUs = tUs;
    ev.distCm = (reading.durationUs > 0) ? reading.distanceCm : NAN;
    pushEvent(ev);
}

void alertProbeOnOut(uint8_t wireSlot, float outCm, bool hasOut)
{
    if (wireSlot >= ESPNOW_SENSOR_SLOT_COUNT) return;
    int64_t tUs = esp_timer_get_time();
    int8_t oz = zoneFromDist(hasOut, outCm);
    if (oz == s_prevOutZone[wireSlot]) return;
    s_prevOutZone[wireSlot] = oz;

    ProbeEvent ev{};
    ev.kind = EvKind::OUT;
    ev.slot = wireSlot;
    ev.val8 = (oz >= 0 && oz <= 2) ? (uint8_t)oz : (uint8_t)SENSOR_ZONE_SAFE;
    ev.tUs = tUs;
    ev.distCm = hasOut ? outCm : NAN;
    pushEvent(ev);
}

void alertProbeOnBuzzer(uint8_t state)
{
    int64_t tUs = esp_timer_get_time();
    if ((int8_t)state == s_prevBuzState) return;
    s_prevBuzState = (int8_t)state;

    ProbeEvent ev{};
    ev.kind = EvKind::BUZ;
    ev.val8 = state;
    ev.tUs = tUs;
    pushEvent(ev);
}

void alertProbeOnTx(const espnow_sensor_msg_t &msg)
{
    int64_t tUs = esp_timer_get_time();
    uint8_t z = msgWorstZone(msg);
    if ((int8_t)z == s_prevTxZone) return;
    s_prevTxZone = (int8_t)z;

    ProbeEvent ev{};
    ev.kind = EvKind::TX;
    ev.seq = msg.seq;
    ev.val8 = z;
    ev.tUs = tUs;
    pushEvent(ev);
}

void alertProbeOnLoop(int64_t startUs)
{
    int64_t dt = esp_timer_get_time() - startUs;
    ProbeEvent ev{};
    ev.kind = EvKind::LOOP;
    ev.tUs = dt;
    pushEvent(ev);
}

#endif
