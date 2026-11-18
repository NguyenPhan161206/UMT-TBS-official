#include "voice_alert.h"

#include <Arduino.h>
#include "driver/i2s.h"

#include "espnow_protocol.h"
#include "shared_state.h"
#include "task_cfg.h"
#include "thresholds.h"
#include "voice_clips.h"

#define I2S_PORT            I2S_NUM_0
#define SAMPLE_RATE         VOICE_SAMPLE_RATE_HZ
#define CHUNK_SAMPLE_COUNT  256

static bool s_i2sReady = false;

// Ánh xạ cảm biến vật lý (SENSOR_PINS[0..5]) sang wire slot (espnow_slot_t)
// Đồng bộ tuyệt đối với SENSOR_ESPNOW_SLOT[] trong main.cpp
static const uint8_t SENSOR_SLOT_MAP[SENSOR_COUNT] = {
    ESPNOW_SLOT_FRONT,       // SENSOR_PINS[0] -> Front (Slot 0)
    ESPNOW_SLOT_LEFT_FRONT,  // SENSOR_PINS[1] -> Left-Front (Slot 2)
    ESPNOW_SLOT_RIGHT_FRONT, // SENSOR_PINS[2] -> Right-Front (Slot 4)
    ESPNOW_SLOT_LEFT_REAR,   // SENSOR_PINS[3] -> Left-Rear (Slot 3)
    ESPNOW_SLOT_RIGHT_REAR,  // SENSOR_PINS[4] -> Right-Rear (Slot 5)
    ESPNOW_SLOT_REAR,        // SENSOR_PINS[5] -> Rear (Slot 1)
};

void voiceAlertInit()
{
    i2s_config_t i2s_config = {
        .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX),
        .sample_rate = SAMPLE_RATE,
        .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
        .channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT, // Stereo frame chuẩn cho MAX98357A
        .communication_format = I2S_COMM_FORMAT_STAND_I2S,
        .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
        .dma_buf_count = 6,
        .dma_buf_len = CHUNK_SAMPLE_COUNT,
        .use_apll = false,
        .tx_desc_auto_clear = true,
        .fixed_mclk = 0
    };

    i2s_pin_config_t pin_config = {
        .bck_io_num = VOICE_I2S_BCLK_PIN,
        .ws_io_num = VOICE_I2S_LRC_PIN,
        .data_out_num = VOICE_I2S_DOUT_PIN,
        .data_in_num = I2S_PIN_NO_CHANGE
    };

    if (i2s_driver_install(I2S_PORT, &i2s_config, 0, NULL) != ESP_OK)
    {
        Serial.println(F("[VOICE-I2S] Lỗi: Cài đặt driver I2S thất bại!"));
        s_i2sReady = false;
        return;
    }

    if (i2s_set_pin(I2S_PORT, &pin_config) != ESP_OK)
    {
        Serial.println(F("[VOICE-I2S] Lỗi: Gán chân I2S thất bại!"));
        s_i2sReady = false;
        return;
    }

    // Xả DMA về 0 để tránh loa phát tiếng lạch cạch khi bật nguồn
    i2s_zero_dma_buffer(I2S_PORT);
    s_i2sReady = true;
    Serial.println(F("[VOICE-I2S] MAX98357A I2S khởi tạo thành công (16kHz Voice Alert)!"));
}

// Hàm phát đoạn âm thanh PCM từ Flash qua I2S DMA.
// Trả về true nếu phát xong trọn vẹn, false nếu bị ngắt giữa chừng (Mute hoặc DANGER ưu tiên).
static bool playClipI2S(uint8_t clipId, bool allowPreemptByDanger)
{
    if (!s_i2sReady || clipId >= VOICE_CLIP_COUNT)
    {
        return false;
    }

    const voice_clip_t *clip = &VOICE_CLIPS[clipId];
    if (clip->samples == nullptr || clip->sample_count == 0)
    {
        return false;
    }

    int16_t stereoBuffer[CHUNK_SAMPLE_COUNT * 2]; // 2 kênh L + R
    uint32_t offset = 0;

    while (offset < clip->sample_count)
    {
        // 1. Kiểm tra Mute: Nếu người dùng tắt tiếng, dừng ngay lập tức
        if (sharedStateGetMute())
        {
            i2s_zero_dma_buffer(I2S_PORT);
            return false;
        }

        // 2. Kiểm tra ngắt ưu tiên: Nếu đang đọc Chú ý (Caution) mà xe chuyển sang Nguy hiểm (Danger),
        // lập tức cắt câu đọc cũ để nhường cho câu cảnh báo khẩn cấp DANGER.
        if (allowPreemptByDanger)
        {
            size_t curIdx = 0;
            float curNearestCm = 0.0f;
            if (sharedStateGetNearestIndex(curIdx, curNearestCm))
            {
                if (curNearestCm > 0.0f && curNearestCm <= (float)SENSOR_DANGER_CM)
                {
                    i2s_zero_dma_buffer(I2S_PORT);
                    return false;
                }
            }
        }

        uint32_t batch = clip->sample_count - offset;
        if (batch > CHUNK_SAMPLE_COUNT)
        {
            batch = CHUNK_SAMPLE_COUNT;
        }

        // Nhân bản mono thành stereo và khuếch đại âm lượng x8 (chống tiếng quá nhỏ)
        for (uint32_t i = 0; i < batch; ++i)
        {
            int32_t amp = (int32_t)clip->samples[offset + i] * 8;
            if (amp > 32767) amp = 32767;
            if (amp < -32768) amp = -32768;
            int16_t s = (int16_t)amp;
            stereoBuffer[i * 2]     = s;
            stereoBuffer[i * 2 + 1] = s;
        }

        size_t bytesWritten = 0;
        i2s_write(I2S_PORT, stereoBuffer, batch * sizeof(int16_t) * 2, &bytesWritten, portMAX_DELAY);
        offset += batch;
    }

    // Xả DMA về 0 kết thúc clip
    i2s_zero_dma_buffer(I2S_PORT);
    return true;
}

void voiceAlertTask(void *pvParameters)
{
    (void)pvParameters;
    voiceAlertInit();

    // Phát âm thanh kiểm tra loa ngay khi khởi động (Power-On Self-Test)
    if (s_i2sReady)
    {
        Serial.println(F("[VOICE-I2S] Đang phát âm thanh kiểm tra loa khi khởi động..."));
        playClipI2S(0, false);
        vTaskDelay(pdMS_TO_TICKS(500));
    }

    for (;;)
    {
        if (!s_i2sReady)
        {
            Serial.println(F("[VOICE-I2S] LỖI: Driver I2S chưa sẵn sàng (s_i2sReady = false)!"));
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }

        if (sharedStateGetMute())
        {
            vTaskDelay(pdMS_TO_TICKS(TASK_POLL_INTERVAL_MS));
            continue;
        }

        size_t nearestIndex = 0;
        float nearestCm = 0.0f;
        bool hasNearest = sharedStateGetNearestIndex(nearestIndex, nearestCm);

        // 1. AN TOÀN: Khi > 100cm hoặc không có vật cản
        if (!hasNearest || nearestCm <= 0.0f || nearestCm > (float)SENSOR_CAUTION_CM)
        {
            vTaskDelay(pdMS_TO_TICKS(TASK_POLL_INTERVAL_MS));
            continue;
        }

        bool isDanger = (nearestCm <= (float)SENSOR_DANGER_CM);
        uint8_t wireSlot = SENSOR_SLOT_MAP[nearestIndex];
        if (wireSlot >= ESPNOW_SENSOR_SLOT_COUNT)
        {
            wireSlot = 0;
        }

        // Clip 0..5 là CAUTION, Clip 6..11 là DANGER
        uint8_t targetClip = (isDanger ? 6 : 0) + wireSlot;

        Serial.printf("[VOICE-I2S] >>> KÍCH HOẠT LOA: Clip %u (%s) | Khoảng cách: %.1f cm | Slot: %u\n",
                      targetClip, isDanger ? "NGUY HIỂM" : "CHÚ Ý", nearestCm, wireSlot);

        // Phát file âm thanh: Nếu là CAUTION thì cho phép DANGER cắt ngang
        bool played = playClipI2S(targetClip, !isDanger);
        Serial.printf("[VOICE-I2S] <<< Kết thúc phát clip %u (Kết quả: %s)\n",
                      targetClip, played ? "THÀNH CÔNG" : "BỊ NGẮT");

        // Khoảng nghỉ sau khi đọc hết câu:
        // - DANGER: Nghỉ ngắn 400ms để đọc nhắc lại liên tục khẩn cấp
        // - CAUTION: Nghỉ 1200ms để không gây khó chịu cho tài xế
        uint32_t pauseDurationMs = isDanger ? 400 : 1200;
        uint32_t pauseElapsedMs = 0;

        while (pauseElapsedMs < pauseDurationMs)
        {
            vTaskDelay(pdMS_TO_TICKS(50));
            pauseElapsedMs += 50;

            if (sharedStateGetMute())
            {
                break;
            }

            // Nếu đang trong khoảng nghỉ của CAUTION mà có DANGER xuất hiện, thoát ngay để cảnh báo
            if (!isDanger)
            {
                size_t chkIdx = 0;
                float chkCm = 0.0f;
                if (sharedStateGetNearestIndex(chkIdx, chkCm) && chkCm > 0.0f && chkCm <= (float)SENSOR_DANGER_CM)
                {
                    break;
                }
            }
        }
    }
}
