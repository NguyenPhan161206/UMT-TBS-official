#include "voice_alert.h"

#include <Arduino.h>
#include "driver/i2s.h"
#include "esp_err.h"

#include "buzzer.h"
#include "espnow_protocol.h"
#include "shared_state.h"
#include "task_cfg.h"
#include "thresholds.h"
#include "voice_clips.h"

namespace {
constexpr i2s_port_t I2S_PORT = I2S_NUM_0;
constexpr uint32_t CHUNK_SAMPLE_COUNT = 256;
constexpr uint32_t WRITE_WAIT_MS = 100;
constexpr uint32_t CHUNK_BUDGET_MS = 250;
constexpr uint32_t RETRY_DELAY_MS = 250;
constexpr unsigned MAX_FAILURES = 3;
constexpr size_t FRAME_BYTES = sizeof(int16_t) * 2;

bool s_i2sReady = false;
bool s_driverInstalled = false;

enum class PlaybackResult { COMPLETE, STOPPED, FAULT };

// Vật lý -> wire; giữ cùng SENSOR_ESPNOW_SLOT[] trong main.cpp.
const uint8_t SENSOR_SLOT_MAP[SENSOR_COUNT] = {
    ESPNOW_SLOT_FRONT, ESPNOW_SLOT_LEFT_FRONT, ESPNOW_SLOT_RIGHT_FRONT,
    ESPNOW_SLOT_LEFT_REAR, ESPNOW_SLOT_RIGHT_REAR, ESPNOW_SLOT_REAR,
};

void logI2sError(const char *operation, esp_err_t error)
{
    Serial.printf("[VOICE-I2S] %s failed: %s (%d)\n",
                  operation, esp_err_to_name(error), (int)error);
}

void releaseI2s()
{
    s_i2sReady = false;
    if (s_driverInstalled) {
        esp_err_t error = i2s_driver_uninstall(I2S_PORT);
        if (error != ESP_OK) logI2sError("uninstall", error);
        s_driverInstalled = (error != ESP_OK);
    }
}

PlaybackResult playbackFault(const char *operation, esp_err_t error)
{
    logI2sError(operation, error);
    releaseI2s();
    return PlaybackResult::FAULT;
}

bool stopRequested(bool allowPreemptByDanger)
{
    if (sharedStateGetMute()) return true;
    size_t index = 0;
    float nearest = 0.0f;
    return allowPreemptByDanger && sharedStateGetNearestIndex(index, nearest) &&
           nearest > 0.0f && nearest <= (float)SENSOR_DANGER_CM;
}

PlaybackResult playClipI2S(uint8_t clipId, bool allowPreemptByDanger)
{
    if (!s_i2sReady || clipId >= VOICE_CLIP_COUNT)
        return playbackFault("clip/state", ESP_ERR_INVALID_STATE);
    const voice_clip_t &clip = VOICE_CLIPS[clipId];
    if (clip.samples == nullptr || clip.sample_count == 0)
        return playbackFault("empty clip", ESP_ERR_INVALID_ARG);

    int16_t stereoBuffer[CHUNK_SAMPLE_COUNT * 2];
    for (uint32_t offset = 0; offset < clip.sample_count;) {
        uint32_t batch = clip.sample_count - offset;
        if (batch > CHUNK_SAMPLE_COUNT) batch = CHUNK_SAMPLE_COUNT;
        // Giữ biên độ PCM gốc; x8 trước đây gây clipping 11–16% mẫu.
        for (uint32_t i = 0; i < batch; ++i) {
            stereoBuffer[i * 2] = clip.samples[offset + i];
            stereoBuffer[i * 2 + 1] = clip.samples[offset + i];
        }
        const size_t chunkBytes = batch * FRAME_BYTES;
        size_t sent = 0;
        const uint32_t started = millis();
        while (sent < chunkBytes) {
            if (stopRequested(allowPreemptByDanger)) {
                esp_err_t error = i2s_zero_dma_buffer(I2S_PORT);
                if (error != ESP_OK) return playbackFault("stop/zero", error);
                return PlaybackResult::STOPPED;
            }
            uint32_t elapsed = (uint32_t)(millis() - started);
            if (elapsed >= CHUNK_BUDGET_MS)
                return playbackFault("chunk deadline", ESP_ERR_TIMEOUT);
            uint32_t waitMs = CHUNK_BUDGET_MS - elapsed;
            if (waitMs > WRITE_WAIT_MS) waitMs = WRITE_WAIT_MS;
            TickType_t waitTicks = pdMS_TO_TICKS(waitMs);
            if (waitTicks == 0) waitTicks = 1;
            size_t written = 0;
            esp_err_t error = i2s_write(
                I2S_PORT, reinterpret_cast<const uint8_t *>(stereoBuffer) + sent,
                chunkBytes - sent, &written, waitTicks);
            if (error != ESP_OK) return playbackFault("write", error);
            if (written == 0) return playbackFault("write/no progress", ESP_ERR_TIMEOUT);
            if (written > chunkBytes - sent || written % FRAME_BYTES != 0)
                return playbackFault("write/byte count", ESP_ERR_INVALID_SIZE);
            if ((uint32_t)(millis() - started) > CHUNK_BUDGET_MS)
                return playbackFault("chunk deadline", ESP_ERR_TIMEOUT);
            sent += written;
        }
        offset += batch; // Chỉ tiến khi cả chunk đã được driver nhận.
    }
    // Xóa hàng đợi, không phải đợi drain. Asset hiện có 400ms silence padding.
    esp_err_t error = i2s_zero_dma_buffer(I2S_PORT);
    if (error != ESP_OK) return playbackFault("finish/zero", error);
    return PlaybackResult::COMPLETE; // Chỉ xác nhận DMA nhận dữ liệu, chưa xác minh loa.
}

bool initializeWithRetry()
{
    for (unsigned attempt = 1; attempt <= MAX_FAILURES; ++attempt) {
        voiceAlertInit();
        if (s_i2sReady) return true;
        Serial.printf("[VOICE-I2S] Init attempt %u/%u failed\n", attempt, MAX_FAILURES);
        if (attempt < MAX_FAILURES) vTaskDelay(pdMS_TO_TICKS(RETRY_DELAY_MS));
    }
    return false;
}

void runBuzzerFallback()
{
    releaseI2s();
    Serial.println(F("[VOICE-I2S] Voice unavailable; using legacy buzzer task"));
    buzzerTask(nullptr); // Tái dùng task hiện tại, không chạy đồng thời hai đầu ra.
    vTaskDelete(nullptr); // Phòng vệ nếu buzzerTask trả về ngoài dự kiến.
}

void logPlayback(uint8_t clipId, PlaybackResult result)
{
    const char *state = result == PlaybackResult::COMPLETE ? "DMA_QUEUED" :
                        result == PlaybackResult::STOPPED ? "STOPPED" : "FAULT";
    Serial.printf("[VOICE-I2S] Clip %u: %s (not speaker verification)\n", clipId, state);
}
} // namespace

void voiceAlertInit()
{
    releaseI2s();
    if (s_driverInstalled) return; // Chưa giải phóng được resource cũ.
    i2s_config_t config = {
        .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX),
        .sample_rate = VOICE_SAMPLE_RATE_HZ,
        .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
        .channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT,
        .communication_format = I2S_COMM_FORMAT_STAND_I2S,
        .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
        .dma_buf_count = 6,
        .dma_buf_len = CHUNK_SAMPLE_COUNT,
        .use_apll = false,
        .tx_desc_auto_clear = true,
        .fixed_mclk = 0
    };
    i2s_pin_config_t pins = {
        .mck_io_num = I2S_PIN_NO_CHANGE,
        .bck_io_num = VOICE_I2S_BCLK_PIN,
        .ws_io_num = VOICE_I2S_LRC_PIN,
        .data_out_num = VOICE_I2S_DOUT_PIN,
        .data_in_num = I2S_PIN_NO_CHANGE
    };
    Serial.printf("[VOICE-I2S] BCLK=%d LRC=%d DIN=%d MCLK=disabled PCM=%uHz/16bit\n",
                  VOICE_I2S_BCLK_PIN, VOICE_I2S_LRC_PIN, VOICE_I2S_DOUT_PIN,
                  (unsigned)VOICE_SAMPLE_RATE_HZ);
    esp_err_t error = i2s_driver_install(I2S_PORT, &config, 0, nullptr);
    if (error != ESP_OK) {
        logI2sError("install", error);
        return;
    }
    s_driverInstalled = true;
    error = i2s_set_pin(I2S_PORT, &pins);
    if (error == ESP_OK) error = i2s_zero_dma_buffer(I2S_PORT);
    if (error != ESP_OK) {
        logI2sError("pin/initial zero", error);
        releaseI2s();
        return;
    }
    s_i2sReady = true;
    Serial.println(F("[VOICE-I2S] ESP32 I2S peripheral ready; speaker not verified"));
}

bool voiceAlertStart(TaskHandle_t *handle)
{
    if (handle == nullptr) return false;
    *handle = nullptr;
    BaseType_t result = xTaskCreatePinnedToCore(
        voiceAlertTask, "VoiceAlertTask", 4096, nullptr, 1, handle, 0);
    if (result == pdPASS) return true;
    Serial.printf("[VOICE-I2S] Create voice task failed (%d); trying buzzer\n", (int)result);
    *handle = nullptr;
    result = xTaskCreatePinnedToCore(
        buzzerTask, "BuzzerTask", 2048, nullptr, 1, handle, 0);
    if (result == pdPASS) return true;
    *handle = nullptr;
    Serial.printf("[VOICE-I2S] Create buzzer task failed (%d)\n", (int)result);
    return false;
}

void voiceAlertTask(void *pvParameters)
{
    (void)pvParameters;
    if (!initializeWithRetry()) {
        runBuzzerFallback();
        return;
    }
    unsigned failures = 0;
    Serial.println(F("[VOICE-I2S] Startup clip test (mute-aware)"));
    PlaybackResult result = playClipI2S(0, false);
    logPlayback(0, result);
    if (result == PlaybackResult::FAULT) ++failures;
    vTaskDelay(pdMS_TO_TICKS(500));

    for (;;) {
        if (!s_i2sReady) {
            if (failures >= MAX_FAILURES || !initializeWithRetry()) {
                runBuzzerFallback();
                return;
            }
        }
        if (sharedStateGetMute()) {
            vTaskDelay(pdMS_TO_TICKS(TASK_POLL_INTERVAL_MS));
            continue;
        }
        size_t index = 0;
        float nearest = 0.0f;
        if (!sharedStateGetNearestIndex(index, nearest) || nearest <= 0.0f ||
            nearest > (float)SENSOR_CAUTION_CM || index >= SENSOR_COUNT) {
            vTaskDelay(pdMS_TO_TICKS(TASK_POLL_INTERVAL_MS));
            continue;
        }
        bool danger = nearest <= (float)SENSOR_DANGER_CM;
        uint8_t slot = SENSOR_SLOT_MAP[index];
        if (slot >= ESPNOW_SENSOR_SLOT_COUNT) {
            vTaskDelay(pdMS_TO_TICKS(TASK_POLL_INTERVAL_MS));
            continue;
        }
        uint8_t target = (danger ? 6 : 0) + slot;
        Serial.printf("[VOICE-I2S] Request clip=%u nearest=%.1fcm slot=%u\n", target, nearest, slot);
        result = playClipI2S(target, !danger);
        logPlayback(target, result);
        if (result == PlaybackResult::FAULT) {
            ++failures;
            continue;
        }
        if (result == PlaybackResult::COMPLETE) failures = 0;
        const uint32_t pauseMs = danger ? 400 : 1200;
        for (uint32_t paused = 0; paused < pauseMs; paused += 50) {
            vTaskDelay(pdMS_TO_TICKS(50));
            if (stopRequested(!danger)) break;
        }
    }
}
