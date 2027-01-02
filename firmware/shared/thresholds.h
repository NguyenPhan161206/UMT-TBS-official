/*
 * SPDX-FileCopyrightText: 2026 Truck Blind-spot Warning System
 * SPDX-License-Identifier: MIT
 *
 * thresholds.h — SHARED CONTRACT (R2/R3/R4).
 *
 * 2026-09-16: Thêm sensor_health_t và hằng số phát hiện lỗi cảm biến
 *   (SENSOR_FAULT_CONSECUTIVE_MISS, SENSOR_STALE_TIMEOUT_MS) — dùng chung
 *   để phân biệt "mất cảm biến" vs "không có vật cản" (Safety-Critical).
 *
 * SINGLE source of truth for every threshold, zone semantic, measurement
 * parameter and physical sensor layout used by BOTH firmwares:
 *   - firmware/sensor-node        (Arduino / C++, ESP32-S3)
 *   - firmware/waveshare-screen   (ESP-IDF / C,   ESP32-S3)
 *
 * Cấm định nghĩa lại bất kỳ symbol nào trong file này tại nơi khác (R2/R3);
 * nếu cần đổi ngưỡng => sửa DUY NHẤT tại đây.
 *
 * SENSOR_COUNT được suy từ SENSOR_PINS bằng sizeof() (R4), không gõ tay,
 * kèm static_assert để chặn lệch khi thêm/bớt cảm biến.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
/* ==================================================================
 * Cảnh báo âm thanh loa I2S (MAX98357A) — sensor-node
 * ================================================================== */
#define VOICE_I2S_BCLK_PIN 12  /* Yolo UNO A5/SCL -> MAX98357A BCLK; không phải D12 */
#define VOICE_I2S_LRC_PIN  1   /* Yolo UNO A0 -> MAX98357A LRC/WS */
#define VOICE_I2S_DOUT_PIN 2   /* Yolo UNO A1 -> MAX98357A DIN; không phải D2 */

/* ==================================================================
 * Vùng phân loại cảnh báo (dùng chung cả 2 board)
 * ================================================================== */

/* Dải do hợp lệ của JSN-SR04T (datasheet 20–600 cm). */
#define SENSOR_RANGE_MIN_CM 20
#define SENSOR_RANGE_MAX_CM 600
#define SENSOR_BEAM_FOV_DEG 75

typedef enum {
    SENSOR_ZONE_SAFE = 0,   /* > CAUTION_CM            */
    SENSOR_ZONE_CAUTION = 1,/* DANGER_CM < x <= CAUTION */
    SENSOR_ZONE_DANGER = 2, /* x <= DANGER_CM          */
} sensor_zone_t;

/* Ngưỡng zone (cm) — nguồn duy nhất (R3). */
#define SENSOR_CAUTION_CM 100
#define SENSOR_DANGER_CM 30

/* Trạng thái sức khỏe từng cảm biến — dùng chung cả 2 board (R2/R3).
 * Phân biệt rõ "Không có vật cản" vs "Hỏng / mất kết nối cảm biến".
 * QUAN TRỌNG (Safety-Critical): DISCONNECTED/STALE phải bị loại HOÀN
 * TOÀN khỏi phép tính hazard; không dùng khoảng cách cũ để báo DANGER. */
typedef enum {
    SENSOR_HEALTH_OK = 0,        /* Cảm biến đo tốt, có vật cản trong dải hợp lệ */
    SENSOR_HEALTH_OUT_OF_RANGE,  /* Cảm biến tốt, phía trước thoáng (echo timeout) */
    SENSOR_HEALTH_DISCONNECTED,  /* Mất kết nối / mất nguồn / đứt dây Echo-Trig    */
    SENSOR_HEALTH_STALE,         /* Quá hạn: màn hình không nhận dữ liệu mới        */
    SENSOR_HEALTH_NEAR_HOLD,     /* Giữ DANGER khi vật vào vùng mù < MIN_DISTANCE_CM */
} sensor_health_t;

/* Ngưỡng phát hiện lỗi nhanh trên sensor-node:
 * SENSOR_FAULT_CONSECUTIVE_MISS lần đo liên tiếp thất bại (timeout/miss)
 * → chuyển ngay sang SENSOR_HEALTH_DISCONNECTED, không chờ 15 lần cũ.
 * 3 × MEASURE_INTERVAL_MS (100ms) = ~300ms phát hiện. */
#define SENSOR_FAULT_CONSECUTIVE_MISS 3

/* Ngưỡng timeout per-sensor trên waveshare-screen:
 * Nếu quá SENSOR_STALE_TIMEOUT_MS không nhận gói mới cho slot đó,
 * tự động đánh dấu STALE và loại khỏi phép tính hazard. */
#define SENSOR_STALE_TIMEOUT_MS 1000

/* ==================================================================
 * Cảnh báo còi (buzzer) — vật lý nằm trên sensor-node
 * ================================================================== */

#define BUZZER_PIN 11
#define BUZZER_TONE_HZ 2500
#define BUZZER_WARNING_PERIOD_MS 1000
#define BUZZER_BEEP_ON_MS 120

/* ==================================================================
 * Tham số đo/lọc cảm biến (sensor-node)
 * ================================================================== */

#define MIN_DISTANCE_CM 15.0f
#define MAX_DISTANCE_CM 500.0f
#define SOUND_SPEED_CM_PER_US 0.0343f
#define ECHO_TIMEOUT_US 40000
#define ECHO_LOW_TIMEOUT_US 5000
#define TRIGGER_LOW_US 5
#define TRIGGER_HIGH_US 20
#define MEASURE_INTERVAL_MS 100

/* Bộ lọc cluster-EMA */
#define FILTER_HISTORY_SIZE 9
#define FILTER_MIN_SAMPLES 5
#define FILTER_MIN_CLUSTER_SIZE 5
#define FILTER_BASE_CLUSTER_TOLERANCE_CM 8.0f
#define FILTER_CLUSTER_TOLERANCE_RATIO 0.08f
#define FILTER_EMA_ALPHA 0.30f
#define FILTER_MIN_JUMP_THRESHOLD_CM 30.0f
#define FILTER_JUMP_THRESHOLD_RATIO 0.25f
#define FILTER_JUMP_CONFIRM_COUNT 2
#define FILTER_BASE_JUMP_TOLERANCE_CM 12.0f
#define FILTER_JUMP_TOLERANCE_RATIO 0.10f
/* "Nhanh vào – chậm ra": chiều RA (khoảng cách tăng đột ngột) chỉ nhả khi ngần này mẫu MỚI NHẤT
 * liên tiếp đều xa hơn kết quả hiện tại >= FILTER_MIN_JUMP_THRESHOLD_CM; giá trị nhả = mẫu GẦN
 * NHẤT trong số đó. 1 mẫu (bản 21/9) làm đầu ra nhảy theo từng echo ảo xa (tường/trần/phản xạ
 * kép) trong khi vật vẫn ở gần; 5 mẫu = 0,5 s ở MEASURE_INTERVAL_MS. Nhả trễ chỉ làm cảnh báo tắt
 * muộn, còn báo "xa" sai khi vật đang gần mới nguy hiểm. */
#define FILTER_RELEASE_CONFIRM_SAMPLES 5
/* Bộ lọc fallback: nếu sensor-node chưa áp dụng SENSOR_FAULT_CONSECUTIVE_MISS,
 * đây vẫn là lưới cuối reset bộ lọc cluster. Giá trị lớn hơn để tránh reset
 * nhầm khi chỉ miss vài xung lẻ tẻ do nhiễu âm học. */
#define FILTER_RESET_AFTER_INVALID 3

/* Giữ DANGER khi vật đi vào vùng mù gần (< MIN_DISTANCE_CM) — DMXT-80. */
#define NEAR_HOLD_ENTER_BELOW_MIN   2
#define NEAR_HOLD_ENTER_MISS        2
#define NEAR_HOLD_ARM_CM            40.0f
#define NEAR_HOLD_ARM_WINDOW_MS     500
#define NEAR_HOLD_REPORT_CM         MIN_DISTANCE_CM
#define NEAR_HOLD_EXIT_NEAR_SAMPLES 2
/* X3 (chỉ toàn mẫu lỗi không có xung gần): giới hạn giữ an toàn chờ chốt Q2 của DMXT-79. */
#define NEAR_HOLD_MAX_MS            5000

/* ==================================================================
 * Layout vật lý 6 cảm biến (sensor-node)
 *
 * KHÔNG dùng GPIO47/48: chip Embedded PSRAM 8MB chiếm 2 chân đó làm
 * SPICLK_P/N_DIFF cho PSRAM (xem log cũ GPIO47_48_PSRAM) -> REAR dùng
 * {3,4}.
 *
 * LƯU Ý: thứ tự mảng này KHÔNG trùng espnow_protocol.h::espnow_slot_t.
 * Sensor-node phải giữ ánh xạ SENSOR_ESPNOW_SLOT[] (vật lý -> wire) ở
 * main.cpp; xoá ánh xạ đó = sai nhãn trên dashboard.
 * ================================================================== */

typedef struct {
    uint8_t trigPin;
    uint8_t echoPin;
} sensor_pin_cfg_t;

static const sensor_pin_cfg_t SENSOR_PINS[] = {
    {5, 6},   /* 0 FRONT        */
    {7, 8},   /* 1 LEFT_FRONT   */
    {9, 10},  /* 2 RIGHT_FRONT  */
    {17, 18}, /* 3 LEFT_REAR    */
    {21, 38}, /* 4 RIGHT_REAR   */
    {3, 4},   /* 5 REAR         */
};

#define SENSOR_COUNT (sizeof(SENSOR_PINS) / sizeof(SENSOR_PINS[0]))

#if defined(__cplusplus)
#define TBS_STATIC_ASSERT(cond, msg) static_assert(cond, msg)
#else
#define TBS_STATIC_ASSERT(cond, msg) _Static_assert(cond, msg)
#endif

/* Chặn lệch số cảm biến vật lý so với 6 slot (R4). */
TBS_STATIC_ASSERT(SENSOR_COUNT == 6, "SENSOR_COUNT must equal 6 sensor slots");

TBS_STATIC_ASSERT(VOICE_I2S_BCLK_PIN != VOICE_I2S_LRC_PIN &&
                  VOICE_I2S_BCLK_PIN != VOICE_I2S_DOUT_PIN &&
                  VOICE_I2S_LRC_PIN != VOICE_I2S_DOUT_PIN,
                  "Voice I2S pins must be distinct");
TBS_STATIC_ASSERT(VOICE_I2S_BCLK_PIN != BUZZER_PIN &&
                  VOICE_I2S_LRC_PIN != BUZZER_PIN &&
                  VOICE_I2S_DOUT_PIN != BUZZER_PIN,
                  "Voice I2S pins must not overlap the buzzer pin");

/* Nhả cảnh báo cần >= 2 mẫu (1 mẫu = quay lại lỗi echo ảo) và phải nằm gọn trong lịch sử bộ lọc. */
TBS_STATIC_ASSERT(FILTER_RELEASE_CONFIRM_SAMPLES >= 2 && FILTER_RELEASE_CONFIRM_SAMPLES <= FILTER_HISTORY_SIZE,
                  "FILTER_RELEASE_CONFIRM_SAMPLES must be in [2, FILTER_HISTORY_SIZE]");

/* Ràng buộc hợp đồng near-field hold (DMXT-80 M7). */
TBS_STATIC_ASSERT(NEAR_HOLD_ARM_CM >= (float)SENSOR_DANGER_CM,
                  "NEAR_HOLD_ARM_CM must be >= SENSOR_DANGER_CM");
TBS_STATIC_ASSERT(NEAR_HOLD_REPORT_CM <= (float)SENSOR_DANGER_CM,
                  "NEAR_HOLD_REPORT_CM must be <= SENSOR_DANGER_CM");
TBS_STATIC_ASSERT(NEAR_HOLD_ENTER_BELOW_MIN >= 2 &&
                  NEAR_HOLD_ENTER_MISS >= 2 &&
                  NEAR_HOLD_EXIT_NEAR_SAMPLES >= 2,
                  "Near-hold confirmation counts must be >= 2");

#ifdef __cplusplus
}
#endif
