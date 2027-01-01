#pragma once

#include <stddef.h>
#include <stdint.h>

#include "thresholds.h"

// Phân loại lần đọc cảm biến (DMXT-80 M2) — không so sánh chuỗi reading.error.
enum class SensorReadClass : uint8_t {
    VALID = 0,
    BELOW_MIN,
    NO_ECHO,
    OVER_MAX,
    ECHO_STUCK,
};

struct NearHoldResult {
    bool holding;
    bool armed;
    bool entered;
    bool exited;
    bool forceDisconnect;
    const char *enterReason; // "E1" | "E2" | nullptr
    const char *exitReason;  // "X1" | "X2" | "X3" | nullptr
    uint32_t heldMs;
    bool hasExitSeed;
    float exitOutputCm;
    float seedSamples[FILTER_RELEASE_CONFIRM_SAMPLES];
    size_t seedCount;
};

// Module thuần C++ giữ cảnh báo DANGER khi vật vào vùng mù gần (< MIN_DISTANCE_CM).
// Không phụ thuộc Arduino/FreeRTOS; mỗi cảm biến một instance (chạy được trong env native).
class NearFieldHold {
public:
    void reset();
    bool isHolding() const { return _holding; }
    bool isArmed(uint32_t nowMs) const;

    NearHoldResult update(SensorReadClass cls, float rawCm, uint32_t nowMs);

private:
    bool _holding = false;
    uint32_t _holdStartMs = 0;

    // Trạng thái arming: 2 mẫu VALID liên tiếp <= NEAR_HOLD_ARM_CM trong dung sai cụm
    bool _hasPrevNear = false;
    float _prevNearCm = 0.0f;
    bool _armed = false;
    uint32_t _armedAtMs = 0;

    // Bộ đếm vào HOLD
    int _belowMinCount = 0;
    int _invalidCount = 0;

    // Bộ đếm thoát HOLD (X1: thấy lại vật <= CAUTION; X2: nền xa ổn định; X3: timeout toàn lỗi)
    float _x1Buf[NEAR_HOLD_EXIT_NEAR_SAMPLES];
    size_t _x1Count = 0;

    float _x2Buf[FILTER_RELEASE_CONFIRM_SAMPLES];
    size_t _x2Count = 0;

    bool _x3Tracking = false;
    uint32_t _x3StartMs = 0;

    void clearExitTrackers();
    void enterHold(const char *reason, uint32_t nowMs, NearHoldResult &out);
    void exitHold(const char *reason, uint32_t nowMs, NearHoldResult &out);
};
