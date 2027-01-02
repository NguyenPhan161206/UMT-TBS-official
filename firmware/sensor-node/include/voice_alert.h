#pragma once

#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

#ifdef __cplusplus
extern "C" {
#endif

void voiceAlertInit();
void voiceAlertTask(void *pvParameters);

// Tạo task voice hoặc còi dự phòng; false nếu cả hai lần cấp phát đều lỗi.
// handle luôn chỉ task thực sự được tạo (hoặc nullptr khi thất bại).
bool voiceAlertStart(TaskHandle_t *handle);

#ifdef __cplusplus
}
#endif
