#include <Arduino.h>
#include "sensor_task.h"
#include "alert_probe.h"
#include "distance_filter.h"
#include "field_log.h"
#include "near_hold.h"
#include "shared_state.h"
#include "task_cfg.h"
#include "thresholds.h"
#include "ultrasonic_sensor.h"

#if TBS_ALGO_TEST
extern volatile float g_test_raw_cm[SENSOR_COUNT];
extern volatile float g_test_filtered_cm[SENSOR_COUNT];
#endif

// Mảng tĩnh, kích thước cố định = SENSOR_COUNT (thresholds.h) - không dùng
// std::vector nên không có cấp phát heap/mảnh vụn bộ nhớ khi chạy.
static UltrasonicSensor s_sensors[SENSOR_COUNT];
static DistanceFilter s_filters[SENSOR_COUNT];
static NearFieldHold s_nearHold[SENSOR_COUNT];
static int s_invalidCount[SENSOR_COUNT] = {0};

// =========================================================
// ÁNH XẠ VẬT LÝ -> SLOT ESP-NOW (wire)
// Thứ tự SENSOR_PINS[] KHÔNG trùng espnow_slot_t (xem thresholds.h).
// Mảng này là nguồn duy nhất cho việc gửi đúng slot; xoá = sai nhãn.
// =========================================================



// =========================================================
// CẢNH BÁO GPIO ĐÃ BỊ CHIẾM DỤNG NỘI BỘ CHIP (runtime boot check)
// =========================================================

struct ReservedPin
{
    uint8_t pin;
    const char *reason;
};

static const ReservedPin RESERVED_PINS[] = {
    {47, "Octal PSRAM SPICLK_P_DIFF (chip Embedded PSRAM 8MB) - khong dung duoc lam GPIO"},
    {48, "Octal PSRAM SPICLK_N_DIFF (chip Embedded PSRAM 8MB) - khong dung duoc lam GPIO"},
    {26, "SPI0 flash/PSRAM CS"},
    {27, "SPI0 flash/PSRAM"},
    {28, "SPI0 flash/PSRAM"},
    {29, "SPI0 flash/PSRAM"},
    {30, "SPI0 flash/PSRAM"},
    {31, "SPI0 flash/PSRAM"},
    {32, "SPI0 flash/PSRAM"},
    {19, "USB D- (native USB CDC dang dung de Serial)"},
    {20, "USB D+ (native USB CDC dang dung de Serial)"},
};

static const char *reservedPinReason(uint8_t pin)
{
    for (size_t i = 0; i < sizeof(RESERVED_PINS) / sizeof(RESERVED_PINS[0]); ++i)
    {
        if (RESERVED_PINS[i].pin == pin)
        {
            return RESERVED_PINS[i].reason;
        }
    }
    return nullptr;
}

static void warnIfReservedPin(size_t sensorIndex, uint8_t pin, const char *role)
{
    const char *reason = reservedPinReason(pin);
    if (reason != nullptr)
    {
        Serial.printf(
            "  [S%u] CANH BAO: %s=GPIO%u da bi chiem dung noi bo (%s) - doi sang chan khac!\n",
            (unsigned)sensorIndex, role, pin, reason);
    }
}

// =========================================================
// HÀM HỖ TRỢ
// =========================================================

static String distanceToText(bool valid, float cm)
{
    if (!valid)
    {
        return "--";
    }
    return String(cm, 2) + " cm";
}

// =========================================================
// SENSOR TASK (core 1)
// =========================================================

void sensorTask(void *pvParameters)
{
    (void)pvParameters;
    for (size_t i = 0; i < SENSOR_COUNT; ++i)
    {
        s_sensors[i].begin(SENSOR_PINS[i].trigPin, SENSOR_PINS[i].echoPin);
        s_filters[i].reset();
        s_nearHold[i].reset();
    }

    // Chờ cảm biến ổn định sau khi cấp nguồn (không block task khác)
    vTaskDelay(pdMS_TO_TICKS(SENSOR_SETTLE_DELAY_MS));

    Serial.println("========================================");
    Serial.printf("Supersonic sensor array started (%u cam bien)\n", (unsigned)SENSOR_COUNT);
    for (size_t i = 0; i < SENSOR_COUNT; ++i)
    {
        Serial.printf("  [S%u] Trig=GPIO%u Echo=GPIO%u -> ESP-NOW slot %u\n",
                      (unsigned)i, SENSOR_PINS[i].trigPin, SENSOR_PINS[i].echoPin,
                      (unsigned)SENSOR_ESPNOW_SLOT[i]);
        warnIfReservedPin(i, SENSOR_PINS[i].trigPin, "Trig");
        warnIfReservedPin(i, SENSOR_PINS[i].echoPin, "Echo");
    }
    warnIfReservedPin(SENSOR_COUNT, BUZZER_PIN, "Buzzer");
    Serial.printf("Valid range: %.1f - %.1f cm\n", MIN_DISTANCE_CM, MAX_DISTANCE_CM);
    Serial.println("========================================");

    TickType_t lastWakeTime = xTaskGetTickCount();
    uint32_t loopCount = 0;

    for (;;)
    {
        ++loopCount;
        int64_t loopStartUs = alertProbeNowUs();
        fieldLogBeginCycle();
        for (size_t i = 0; i < SENSOR_COUNT; ++i)
        {
            /* Cảm biến đã xác nhận DISCONNECTED: chỉ thăm dò lại 1 lần mỗi 10 chu kỳ (~1s).
             * Tránh phí 40ms timeout trên mỗi chân chưa cắm, giúp vòng lặp đo của cảm biến
             * đang hoạt động chạy đúng chuẩn 100ms siêu nhạy. */
            sensor_health_t curHealth = sharedStateGetHealth(i);
#if TBS_ACCURACY_PROBE
            // Env yolo_uno_accuracy: cổng đã từng có xung Echo (có cảm biến) được đọc mọi chu kỳ kể cả
            // khi DISCONNECTED, để tỷ lệ phát hiện khi đo góc búp/tầm đo không lệch vì bỏ nhịp. Cổng
            // trống vẫn thăm dò 1 lần/10 chu kỳ như bản thường, giữ nhịp 10 mẫu/s cho cảm biến đang đo.
            static bool s_everEcho[SENSOR_COUNT] = {false};
            if (!s_everEcho[i] && curHealth == SENSOR_HEALTH_DISCONNECTED && ((loopCount + i) % 10 != 0))
#else
            if (curHealth == SENSOR_HEALTH_DISCONNECTED && ((loopCount + i) % 10 != 0))
#endif
            {
                fieldLogRecordSkipped(SENSOR_ESPNOW_SLOT[i], curHealth);
                continue;
            }

            SensorReading reading = s_sensors[i].readOnce();
            alertProbeOnRead(SENSOR_ESPNOW_SLOT[i], reading);
            NearHoldResult nh = s_nearHold[i].update(reading.readClass, reading.distanceCm, millis());
            if (nh.entered)
                Serial.printf("[S%u] NEAR_HOLD enter reason=%s\n", (unsigned)i, nh.enterReason);
            if (nh.exited)
                Serial.printf("[S%u] NEAR_HOLD exit reason=%s held_ms=%lu\n", (unsigned)i, nh.exitReason, (unsigned long)nh.heldMs);
#if TBS_ACCURACY_PROBE
            if (reading.durationUs > 0) s_everEcho[i] = true;
            if (nh.holding || nh.exited) {
                if (reading.error != nullptr) {
                    if (reading.durationUs > 0)
                        Serial.printf("ACC S%u raw=nan pulse=%lu calc=%.1f rej=%s\n", (unsigned)i,
                                      (unsigned long)reading.durationUs, reading.distanceCm, reading.error);
                    else
                        Serial.printf("ACC S%u raw=nan pulse=0 calc=nan rej=%s\n", (unsigned)i, reading.error);
                } else {
                    const float output = nh.holding ? NEAR_HOLD_REPORT_CM : nh.exitOutputCm;
                    Serial.printf("ACC S%u raw=%.1f out=%.1f has=1 status=near_hold n=0 pulse=%lu\n",
                                  (unsigned)i, reading.distanceCm, output, (unsigned long)reading.durationUs);
                }
            }
#endif
            if (nh.holding)
            {
                s_invalidCount[i] = 0;
                sharedStateSet(i, NEAR_HOLD_REPORT_CM, true);
                sharedStateSetHealth(i, SENSOR_HEALTH_NEAR_HOLD);
                alertProbeOnOut(SENSOR_ESPNOW_SLOT[i], NEAR_HOLD_REPORT_CM, true);
                fieldLogRecordSample(SENSOR_ESPNOW_SLOT[i], reading, NEAR_HOLD_REPORT_CM, true, SENSOR_HEALTH_NEAR_HOLD, 1);
                continue;
            }
            if (nh.exited && nh.hasExitSeed)
            {
                s_filters[i].seed(nh.seedSamples, nh.seedCount, nh.exitOutputCm);
                s_invalidCount[i] = 0;
                sharedStateSet(i, nh.exitOutputCm, true);
                sharedStateSetHealth(i, SENSOR_HEALTH_OK);
                alertProbeOnOut(SENSOR_ESPNOW_SLOT[i], nh.exitOutputCm, true);
                fieldLogRecordSample(SENSOR_ESPNOW_SLOT[i], reading, nh.exitOutputCm, true, SENSOR_HEALTH_OK, 0);
                continue;
            }
            if (nh.exited && nh.forceDisconnect)
            {
                s_filters[i].reset();
                s_invalidCount[i] = 0;
                sharedStateSet(i, 0.0f, false);
                sharedStateSetHealth(i, SENSOR_HEALTH_DISCONNECTED);
                alertProbeOnOut(SENSOR_ESPNOW_SLOT[i], 0.0f, false);
                fieldLogRecordSample(SENSOR_ESPNOW_SLOT[i], reading, 0.0f, false, SENSOR_HEALTH_DISCONNECTED, 0);
                continue;
            }

            if (reading.error != nullptr)
            {
#if TBS_ACCURACY_PROBE
                // DMXT-55/56: calc = khoảng cách tính từ xung (nan nếu không có Echo); rej để cuối
                // vì lý do có dấu cách. Định dạng: docs/ACCURACY_TEST.md.
                if (reading.durationUs > 0)
                    Serial.printf("ACC S%u raw=nan pulse=%lu calc=%.1f rej=%s\n", (unsigned)i,
                                  (unsigned long)reading.durationUs, reading.distanceCm, reading.error);
                else
                    Serial.printf("ACC S%u raw=nan pulse=0 calc=nan rej=%s\n", (unsigned)i, reading.error);
#endif
                s_invalidCount[i]++;

                float stableCm;
                bool hasStable = s_filters[i].getStable(stableCm);
                Serial.printf(
                    "[S%u] REJECT: %s | Pulse: %lu us | Raw: %s | Stable: %s | Invalid: %d\n",
                    (unsigned)i,
                    reading.error,
                    (unsigned long)reading.durationUs,
                    distanceToText(reading.durationUs > 0, reading.distanceCm).c_str(),
                    distanceToText(hasStable, stableCm).c_str(),
                    s_invalidCount[i]);

                /* Dynamic Fast-disconnect: không áp dụng khi đang armed near-field (DMXT-80 M4). */
                int missThreshold = (hasStable && stableCm < 150.0f) ? 2 : SENSOR_FAULT_CONSECUTIVE_MISS;

                if (!nh.armed && s_invalidCount[i] >= missThreshold)
                {
                    s_filters[i].reset();
                    sharedStateSet(i, 0.0f, false);
                    sharedStateSetHealth(i, SENSOR_HEALTH_DISCONNECTED);
                    s_invalidCount[i] = 0;
                    Serial.printf("[S%u] DISCONNECTED (x%d miss)\n",
                                  (unsigned)i, missThreshold);
                }
                /* Fallback (vẫn giữ FILTER_RESET_AFTER_INVALID cũ làm an toàn lưới bộ lọc). */
                else if (s_invalidCount[i] >= FILTER_RESET_AFTER_INVALID)
                {
                    s_filters[i].reset();
                    sharedStateSet(i, 0.0f, false);
                    s_invalidCount[i] = 0;
                }

                float snapOut = 0.0f;
                bool snapValid = sharedStateGet(i, snapOut);
                alertProbeOnOut(SENSOR_ESPNOW_SLOT[i], snapOut, snapValid);
                fieldLogRecordSample(SENSOR_ESPNOW_SLOT[i], reading, snapOut, snapValid,
                                     sharedStateGetHealth(i), 0);
            }
            else
            {
                s_invalidCount[i] = 0;

                FilterResult result = s_filters[i].process(reading.distanceCm);
#if TBS_ACCURACY_PROBE
                if (result.hasOutput)
                    Serial.printf("ACC S%u raw=%.1f out=%.1f has=1 status=%s n=%d pulse=%lu\n", (unsigned)i,
                                  reading.distanceCm, result.outputCm, result.status, result.clusterCount,
                                  (unsigned long)reading.durationUs);
                else
                    Serial.printf("ACC S%u raw=%.1f out=nan has=0 status=%s n=%d pulse=%lu\n", (unsigned)i,
                                  reading.distanceCm, result.status, result.clusterCount,
                                  (unsigned long)reading.durationUs);
#endif
#if TBS_ALGO_TEST
                g_test_raw_cm[i] = reading.distanceCm;
                g_test_filtered_cm[i] = result.outputCm;
#endif

                sharedStateSet(i, result.outputCm, result.hasOutput);
                alertProbeOnOut(SENSOR_ESPNOW_SLOT[i], result.outputCm, result.hasOutput);

                /* Xác định health theo kết quả đo. */
                sensor_health_t h = result.hasOutput
                                    ? SENSOR_HEALTH_OK
                                    : SENSOR_HEALTH_OUT_OF_RANGE;
                sharedStateSetHealth(i, h);
                fieldLogRecordSample(SENSOR_ESPNOW_SLOT[i], reading, result.outputCm,
                                     result.hasOutput, h, 0);
            }
        }

        fieldLogEmit(millis());
        alertProbeOnLoop(loopStartUs);

        // vTaskDelayUntil giữ chu kỳ đo đều đặn, không cộng dồn độ trễ
        // và không chặn các task khác trong lúc chờ.
        vTaskDelayUntil(&lastWakeTime, pdMS_TO_TICKS(MEASURE_INTERVAL_MS));
    }
}

