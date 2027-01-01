#include "near_hold.h"

#include <math.h>

namespace {

float clusterTolerance(float refCm)
{
    float dyn = refCm * FILTER_CLUSTER_TOLERANCE_RATIO;
    return dyn < FILTER_BASE_CLUSTER_TOLERANCE_CM ? FILTER_BASE_CLUSTER_TOLERANCE_CM : dyn;
}

} // namespace

void NearFieldHold::reset()
{
    _holding = false;
    _holdStartMs = 0;
    _hasPrevNear = false;
    _prevNearCm = 0.0f;
    _armed = false;
    _armedAtMs = 0;
    _belowMinCount = 0;
    _invalidCount = 0;
    clearExitTrackers();
}

void NearFieldHold::clearExitTrackers()
{
    _x1Count = 0;
    _x2Count = 0;
    _x3Tracking = false;
    _x3StartMs = 0;
}

bool NearFieldHold::isArmed(uint32_t nowMs) const
{
    return _armed && (uint32_t)(nowMs - _armedAtMs) <= (uint32_t)NEAR_HOLD_ARM_WINDOW_MS;
}

void NearFieldHold::enterHold(const char *reason, uint32_t nowMs, NearHoldResult &out)
{
    _holding = true;
    _holdStartMs = nowMs;
    _belowMinCount = 0;
    _invalidCount = 0;
    clearExitTrackers();
    out.holding = true;
    out.entered = true;
    out.enterReason = reason;
}

void NearFieldHold::exitHold(const char *reason, uint32_t nowMs, NearHoldResult &out)
{
    uint32_t held = (uint32_t)(nowMs - _holdStartMs);
    _holding = false;
    _armed = false;
    _hasPrevNear = false;
    _belowMinCount = 0;
    _invalidCount = 0;
    clearExitTrackers();
    out.holding = false;
    out.exited = true;
    out.exitReason = reason;
    out.heldMs = held;
}

NearHoldResult NearFieldHold::update(SensorReadClass cls, float rawCm, uint32_t nowMs)
{
    NearHoldResult out{};
    out.holding = _holding;

    if (!_holding) {
        if (cls == SensorReadClass::VALID) {
            _belowMinCount = 0;
            _invalidCount = 0;
            if (rawCm <= NEAR_HOLD_ARM_CM) {
                if (_hasPrevNear && fabsf(rawCm - _prevNearCm) <= FILTER_BASE_CLUSTER_TOLERANCE_CM) {
                    _armed = true;
                    _armedAtMs = nowMs;
                } else {
                    _armed = false;
                }
                _hasPrevNear = true;
                _prevNearCm = rawCm;
            } else {
                _hasPrevNear = false;
                _armed = false;
            }
            out.armed = isArmed(nowMs);
            return out;
        }

        // Mẫu không hợp lệ (BELOW_MIN / NO_ECHO / OVER_MAX / ECHO_STUCK)
        _hasPrevNear = false;
        _invalidCount++;
        if (cls == SensorReadClass::BELOW_MIN) {
            _belowMinCount++;
        } else {
            _belowMinCount = 0;
        }

        if (_belowMinCount >= NEAR_HOLD_ENTER_BELOW_MIN) {
            enterHold("E1", nowMs, out);
        } else if (isArmed(nowMs) && _invalidCount >= NEAR_HOLD_ENTER_MISS) {
            enterHold("E2", nowMs, out);
        }
        out.armed = isArmed(nowMs);
        return out;
    }

    // Đang ở trạng thái HOLD: chỉ thoát khi có bằng chứng (X1, X2, X3)
    if (cls == SensorReadClass::VALID) {
        _x3Tracking = false;

        if (rawCm <= (float)SENSOR_CAUTION_CM) {
            // X1: thấy lại vật trong vùng cảnh báo
            _x2Count = 0;
            if (_x1Count == 0) {
                _x1Buf[0] = rawCm;
                _x1Count = 1;
            } else if (fabsf(rawCm - _x1Buf[_x1Count - 1]) <= clusterTolerance(rawCm)) {
                _x1Buf[_x1Count++] = rawCm;
                if (_x1Count >= (size_t)NEAR_HOLD_EXIT_NEAR_SAMPLES) {
                    size_t n = _x1Count;
                    for (size_t i = 0; i < n; ++i) {
                        out.seedSamples[i] = _x1Buf[i];
                    }
                    out.seedCount = n;
                    out.hasExitSeed = true;
                    out.exitOutputCm = rawCm;
                    exitHold("X1", nowMs, out);
                    return out;
                }
            } else {
                _x1Buf[0] = rawCm;
                _x1Count = 1;
            }
            out.holding = true;
            return out;
        }

        // X2: nền xa ổn định (> SENSOR_CAUTION_CM)
        _x1Count = 0;
        if (_x2Count < (size_t)FILTER_RELEASE_CONFIRM_SAMPLES) {
            _x2Buf[_x2Count++] = rawCm;
        } else {
            for (size_t i = 1; i < (size_t)FILTER_RELEASE_CONFIRM_SAMPLES; ++i) {
                _x2Buf[i - 1] = _x2Buf[i];
            }
            _x2Buf[FILTER_RELEASE_CONFIRM_SAMPLES - 1] = rawCm;
        }

        if (_x2Count >= (size_t)FILTER_RELEASE_CONFIRM_SAMPLES) {
            float minV = _x2Buf[0];
            float maxV = _x2Buf[0];
            for (size_t i = 1; i < _x2Count; ++i) {
                if (_x2Buf[i] < minV) minV = _x2Buf[i];
                if (_x2Buf[i] > maxV) maxV = _x2Buf[i];
            }
            if ((maxV - minV) <= clusterTolerance(minV)) {
                size_t n = _x2Count;
                for (size_t i = 0; i < n; ++i) {
                    out.seedSamples[i] = _x2Buf[i];
                }
                out.seedCount = n;
                out.hasExitSeed = true;
                out.exitOutputCm = minV;
                exitHold("X2", nowMs, out);
                return out;
            }
        }
        out.holding = true;
        return out;
    }

    // Mẫu không hợp lệ trong khi đang HOLD
    _x1Count = 0;
    _x2Count = 0;

    if (cls == SensorReadClass::BELOW_MIN) {
        // Vẫn nhận được xung phản xạ vùng mù gần -> giữ DANGER tiếp, không timeout X3
        _x3Tracking = false;
        out.holding = true;
        return out;
    }

    // X3: chỉ toàn mẫu mất echo / lỗi kéo dài quá NEAR_HOLD_MAX_MS -> thoát sang DISCONNECTED
    if (!_x3Tracking) {
        _x3Tracking = true;
        _x3StartMs = nowMs;
    } else if ((uint32_t)(nowMs - _x3StartMs) >= (uint32_t)NEAR_HOLD_MAX_MS) {
        out.forceDisconnect = true;
        exitHold("X3", nowMs, out);
        return out;
    }

    out.holding = true;
    return out;
}
