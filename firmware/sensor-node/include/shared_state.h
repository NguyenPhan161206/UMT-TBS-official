#pragma once
#include <stddef.h>
#include <stdint.h>

#include "thresholds.h"

// Khởi tạo mutex bảo vệ dữ liệu dùng chung. Gọi 1 lần trong setup().
void sharedStateInit();

// Ghi khoảng cách ổn định mới nhất của cảm biến sensorIndex (gọi từ SensorTask)
void sharedStateSet(size_t sensorIndex, float distanceCm, bool valid);

// Ghi trạng thái sức khỏe cảm biến (OK/OUT_OF_RANGE/DISCONNECTED).
// Gọi từ SensorTask khi phát hiện lỗi liên tiếp hoặc đo bình thường.
void sharedStateSetHealth(size_t sensorIndex, sensor_health_t health);

// Đọc khoảng cách ổn định gần nhất của cảm biến sensorIndex (gọi từ bất kỳ
// task nào khác). Trả về true nếu giá trị hợp lệ.
bool sharedStateGet(size_t sensorIndex, float &distanceCm);

// Đọc trạng thái sức khỏe của cảm biến sensorIndex.
sensor_health_t sharedStateGetHealth(size_t sensorIndex);

// millis() lúc sharedStateSet() gần nhất cho cảm biến sensorIndex (0 nếu chưa có).
// Dùng để log tuổi mẫu khi đo độ trễ (DMXT-57).
uint32_t sharedStateGetUpdatedMs(size_t sensorIndex);

// Lấy khoảng cách NHỎ NHẤT (gần nhất) trong các cảm biến hợp lệ.
// Trả về true nếu có ít nhất một cảm biến có giá trị hợp lệ.
// Dùng cho buzzer/telemetry: chỉ cần vật cản gần nhất trong tầm.
bool sharedStateGetNearest(float &nearestCm);

// Ghi trạng thái Mute còi (nhận từ màn hình)
void sharedStateSetMute(bool mute);
// Đọc trạng thái Mute còi
bool sharedStateGetMute();

// Lấy khoảng cách nhỏ nhất VÀ vị trí cảm biến (0..5) tương ứng
bool sharedStateGetNearestIndex(size_t &sensorIndex, float &nearestCm);
