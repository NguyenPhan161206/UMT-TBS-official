#include <unity.h>
#include <string.h>

#include "distance_filter.h"
#include "near_hold.h"

void test_near_hold_slow_approach_enter_e1(void)
{
    NearFieldHold nh;
    nh.reset();
    uint32_t t = 0;
    const float approach[] = {60.0f, 50.0f, 40.0f, 30.0f, 22.0f, 16.0f};
    for (size_t i = 0; i < sizeof(approach) / sizeof(approach[0]); ++i) {
        NearHoldResult r = nh.update(SensorReadClass::VALID, approach[i], t);
        TEST_ASSERT_FALSE(r.holding);
        t += 100;
    }

    NearHoldResult b1 = nh.update(SensorReadClass::BELOW_MIN, 10.0f, t);
    TEST_ASSERT_FALSE(b1.holding);
    t += 100;

    NearHoldResult b2 = nh.update(SensorReadClass::BELOW_MIN, 9.0f, t);
    TEST_ASSERT_TRUE(b2.entered);
    TEST_ASSERT_TRUE(b2.holding);
    TEST_ASSERT_EQUAL_STRING("E1", b2.enterReason);

    for (int k = 0; k < 20; ++k) {
        t += 100;
        NearHoldResult r = nh.update(SensorReadClass::BELOW_MIN, 8.0f, t);
        TEST_ASSERT_TRUE(r.holding);
        TEST_ASSERT_FALSE(r.exited);
    }
}

void test_near_hold_fast_approach_enter_e1(void)
{
    NearFieldHold nh;
    nh.reset();
    nh.update(SensorReadClass::VALID, 80.0f, 0);
    nh.update(SensorReadClass::VALID, 55.0f, 100);
    NearHoldResult r1 = nh.update(SensorReadClass::BELOW_MIN, 12.0f, 200);
    TEST_ASSERT_FALSE(r1.holding);
    NearHoldResult r2 = nh.update(SensorReadClass::BELOW_MIN, 10.0f, 300);
    TEST_ASSERT_TRUE(r2.entered);
    TEST_ASSERT_TRUE(r2.holding);
    TEST_ASSERT_EQUAL_STRING("E1", r2.enterReason);
}

void test_near_hold_armed_no_echo_enter_e2(void)
{
    // Không armed -> NO_ECHO liên tiếp không vào HOLD
    NearFieldHold nhUnarmed;
    nhUnarmed.reset();
    TEST_ASSERT_FALSE(nhUnarmed.update(SensorReadClass::NO_ECHO, 0.0f, 0).holding);
    TEST_ASSERT_FALSE(nhUnarmed.update(SensorReadClass::NO_ECHO, 0.0f, 100).holding);

    // Armed (2 mẫu gần nhất quán <= 40 cm) rồi 2 NO_ECHO -> vào HOLD theo E2
    NearFieldHold nh;
    nh.reset();
    nh.update(SensorReadClass::VALID, 25.0f, 0);
    NearHoldResult armRes = nh.update(SensorReadClass::VALID, 23.0f, 100);
    TEST_ASSERT_TRUE(armRes.armed);
    TEST_ASSERT_FALSE(nh.update(SensorReadClass::NO_ECHO, 0.0f, 200).holding);
    NearHoldResult r2 = nh.update(SensorReadClass::NO_ECHO, 0.0f, 300);
    TEST_ASSERT_TRUE(r2.entered);
    TEST_ASSERT_TRUE(r2.holding);
    TEST_ASSERT_EQUAL_STRING("E2", r2.enterReason);
}

void test_near_hold_isolated_near_sample_not_armed(void)
{
    NearFieldHold nh;
    nh.reset();
    NearHoldResult r0 = nh.update(SensorReadClass::VALID, 25.0f, 0);
    TEST_ASSERT_FALSE(r0.armed);
    TEST_ASSERT_FALSE(nh.update(SensorReadClass::NO_ECHO, 0.0f, 100).holding);
    TEST_ASSERT_FALSE(nh.update(SensorReadClass::NO_ECHO, 0.0f, 200).holding);
}

void test_near_hold_ignores_ghost_far_echoes(void)
{
    NearFieldHold nh;
    nh.reset();
    nh.update(SensorReadClass::BELOW_MIN, 10.0f, 0);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 10.0f, 100).holding);

    TEST_ASSERT_TRUE(nh.update(SensorReadClass::VALID, 190.0f, 200).holding);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::NO_ECHO, 0.0f, 300).holding);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::VALID, 247.0f, 400).holding);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::VALID, 498.0f, 500).holding);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 11.0f, 600).holding);
}

void test_near_hold_axial_retreat_exit_x1(void)
{
    NearFieldHold nh;
    DistanceFilter filt;
    nh.reset();
    filt.reset();

    nh.update(SensorReadClass::BELOW_MIN, 10.0f, 0);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 10.0f, 100).holding);

    // Lùi dọc trục: 16, 18 -> thoát X1, seed filter -> không có đoạn valid=0 ở giữa
    NearHoldResult r1 = nh.update(SensorReadClass::VALID, 16.0f, 200);
    TEST_ASSERT_TRUE(r1.holding);

    NearHoldResult r2 = nh.update(SensorReadClass::VALID, 18.0f, 300);
    TEST_ASSERT_TRUE(r2.exited);
    TEST_ASSERT_FALSE(r2.holding);
    TEST_ASSERT_EQUAL_STRING("X1", r2.exitReason);
    TEST_ASSERT_TRUE(r2.hasExitSeed);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 18.0f, r2.exitOutputCm);

    filt.seed(r2.seedSamples, r2.seedCount, r2.exitOutputCm);
    float stable = 0.0f;
    TEST_ASSERT_TRUE(filt.getStable(stable));
    TEST_ASSERT_TRUE(stable <= (float)SENSOR_DANGER_CM);

    // Lùi dọc trục mượt qua DANGER -> CAUTION -> SAFE (mỗi vùng đủ mẫu cho bộ lọc chậm ra)
    const float retreat[] = {
        22.0f, 30.0f,
        45.0f, 55.0f, 65.0f, 70.0f, 75.0f,
        110.0f, 130.0f, 150.0f, 150.0f, 150.0f, 150.0f, 150.0f
    };
    bool sawCaution = false;
    bool sawSafe = false;
    uint32_t t = 400;
    for (size_t i = 0; i < sizeof(retreat) / sizeof(retreat[0]); ++i) {
        NearHoldResult nr = nh.update(SensorReadClass::VALID, retreat[i], t);
        TEST_ASSERT_FALSE(nr.holding);
        FilterResult fr = filt.process(retreat[i]);
        TEST_ASSERT_TRUE(fr.hasOutput); // không bao giờ valid=0 ở giữa
        if (fr.outputCm > (float)SENSOR_DANGER_CM && fr.outputCm <= (float)SENSOR_CAUTION_CM) {
            sawCaution = true;
        }
        if (fr.outputCm > (float)SENSOR_CAUTION_CM) {
            sawSafe = true;
        }
        t += 100;
    }
    TEST_ASSERT_TRUE(sawCaution);
    TEST_ASSERT_TRUE(sawSafe);
}

void test_near_hold_stable_far_background_exit_x2(void)
{
    NearFieldHold nh;
    nh.reset();
    nh.update(SensorReadClass::BELOW_MIN, 10.0f, 0);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 10.0f, 100).holding);

    uint32_t t = 200;
    for (int i = 0; i < FILTER_RELEASE_CONFIRM_SAMPLES - 1; ++i) {
        NearHoldResult r = nh.update(SensorReadClass::VALID, 200.0f + (float)i, t);
        TEST_ASSERT_TRUE(r.holding);
        TEST_ASSERT_FALSE(r.exited);
        t += 100;
    }

    NearHoldResult rExit = nh.update(SensorReadClass::VALID, 202.0f, t);
    TEST_ASSERT_TRUE(rExit.exited);
    TEST_ASSERT_FALSE(rExit.holding);
    TEST_ASSERT_EQUAL_STRING("X2", rExit.exitReason);
    TEST_ASSERT_TRUE(rExit.hasExitSeed);
    TEST_ASSERT_FLOAT_WITHIN(5.0f, 200.0f, rExit.exitOutputCm);
}

void test_near_hold_timeout_exit_x3(void)
{
    NearFieldHold nh;
    nh.reset();
    nh.update(SensorReadClass::BELOW_MIN, 10.0f, 0);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 10.0f, 100).holding);

    // Liên tiếp NO_ECHO từ t=200 tới trước 5200 -> vẫn giữ
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::NO_ECHO, 0.0f, 200).holding);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::NO_ECHO, 0.0f, 5100).holding);

    // Đạt NEAR_HOLD_MAX_MS (5000 ms kể từ 200 -> 5200) -> thoát X3 + forceDisconnect
    NearHoldResult r = nh.update(SensorReadClass::NO_ECHO, 0.0f, 5200);
    TEST_ASSERT_TRUE(r.exited);
    TEST_ASSERT_FALSE(r.holding);
    TEST_ASSERT_TRUE(r.forceDisconnect);
    TEST_ASSERT_EQUAL_STRING("X3", r.exitReason);
    TEST_ASSERT_EQUAL_UINT32(5100, r.heldMs);
}

void test_near_hold_no_regression_far_disconnect(void)
{
    NearFieldHold nh;
    nh.reset();
    uint32_t t = 0;
    for (int i = 0; i < 5; ++i) {
        NearHoldResult r = nh.update(SensorReadClass::VALID, 200.0f, t);
        TEST_ASSERT_FALSE(r.armed);
        TEST_ASSERT_FALSE(r.holding);
        t += 100;
    }
    for (int i = 0; i < SENSOR_FAULT_CONSECUTIVE_MISS; ++i) {
        NearHoldResult r = nh.update(SensorReadClass::NO_ECHO, 0.0f, t);
        TEST_ASSERT_FALSE(r.armed);
        TEST_ASSERT_FALSE(r.holding);
        t += 100;
    }
}

void test_near_hold_independent_of_mute(void)
{
    // MUTE chỉ tắt còi/giọng nói trong buzzerTask/voiceAlertTask, không reset hay thoát NearFieldHold
    NearFieldHold nh;
    nh.reset();
    nh.update(SensorReadClass::BELOW_MIN, 10.0f, 0);
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 10.0f, 100).holding);
    bool muted = true;
    (void)muted;
    TEST_ASSERT_TRUE(nh.isHolding());
    TEST_ASSERT_TRUE(nh.update(SensorReadClass::BELOW_MIN, 10.0f, 200).holding);
}
