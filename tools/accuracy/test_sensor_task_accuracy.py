"""Integration test: real sensorTask, filter and near-hold with fake sensors/RTOS."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_accuracy_logs_every_sample_through_hold_and_release(tmp_path):
    compiler = shutil.which('g++')
    if not compiler:
        pytest.skip('g++ unavailable')
    stubs = {
        'Arduino.h': r'''#pragma once
#include <stdint.h>
#include <string>
#include <cstdarg>
#include <cstdio>
using TickType_t = uint32_t;
#define pdMS_TO_TICKS(x) (x)
class String {
    std::string value;
public:
    String(const char *s): value(s) {}
    String(float x, int) { char b[64]; snprintf(b,sizeof b,"%.2f",x); value=b; }
    String operator+(const char *s) const { return String((value+s).c_str()); }
    const char *c_str() const { return value.c_str(); }
};
struct SerialStub {
    std::string output;
    void printf(const char *fmt, ...) { char b[1024]; va_list a; va_start(a,fmt);
        vsnprintf(b,sizeof b,fmt,a); va_end(a); output += b; }
    void println(const char *s) { output += s; output += '\n'; }
};
extern SerialStub Serial;
uint32_t millis(); TickType_t xTaskGetTickCount(); void vTaskDelay(TickType_t);
void vTaskDelayUntil(TickType_t *, TickType_t);
''',
        'ultrasonic_sensor.h': r'''#pragma once
#include <stdint.h>
#include "near_hold.h"
struct SensorReading { uint32_t durationUs; float distanceCm; const char *error; SensorReadClass readClass; };
class UltrasonicSensor {
    bool first = false;
public:
    void begin(uint8_t trig, uint8_t) { first = (trig == SENSOR_PINS[0].trigPin); }
    SensorReading readOnce();
};
''',
        'alert_probe.h': r'''#pragma once
#include "ultrasonic_sensor.h"
inline int64_t alertProbeNowUs() { return 0; }
inline void alertProbeOnRead(uint8_t, const SensorReading&) {}
inline void alertProbeOnOut(uint8_t, float, bool) {}
inline void alertProbeOnLoop(int64_t) {}
''',
        'field_log.h': r'''#pragma once
#include "ultrasonic_sensor.h"
inline void fieldLogBeginCycle() {}
inline void fieldLogRecordSkipped(uint8_t, sensor_health_t) {}
inline void fieldLogRecordSample(uint8_t,const SensorReading&,float,bool,sensor_health_t,uint8_t) {}
inline void fieldLogEmit(uint32_t) {}
''',
        'shared_state.h': r'''#pragma once
#include <stddef.h>
#include "thresholds.h"
sensor_health_t sharedStateGetHealth(size_t);
void sharedStateSet(size_t,float,bool); void sharedStateSetHealth(size_t,sensor_health_t);
bool sharedStateGet(size_t,float&);
''',
        'task_cfg.h': '#pragma once\n#define SENSOR_SETTLE_DELAY_MS 500\n',
    }
    for name, content in stubs.items():
        (tmp_path / name).write_text(content)
    harness = tmp_path / 'harness.cpp'
    harness.write_text(r'''#include <stdexcept>
#include <string>
#include <cassert>
#include <cmath>
#include "Arduino.h"
#include "thresholds.h"
#include "ultrasonic_sensor.h"
SerialStub Serial;
static int loop_index = 0;
extern const uint8_t SENSOR_ESPNOW_SLOT[SENSOR_COUNT] = {0,2,4,3,5,1};
uint32_t millis() { return loop_index * 100; }
TickType_t xTaskGetTickCount() { return 0; }
void vTaskDelay(TickType_t) {}
void vTaskDelayUntil(TickType_t *,TickType_t) { if (++loop_index == 5) throw std::runtime_error("done"); }
sensor_health_t sharedStateGetHealth(size_t) { return SENSOR_HEALTH_OK; }
void sharedStateSet(size_t,float,bool) {}
void sharedStateSetHealth(size_t,sensor_health_t) {}
bool sharedStateGet(size_t,float&) { return false; }
SensorReading UltrasonicSensor::readOnce() {
    if (!first) return {0,0,"timeout",SensorReadClass::NO_ECHO};
    if (loop_index < 3) return {500, 8.5f, "below minimum", SensorReadClass::BELOW_MIN};
    return {1000, loop_index == 3 ? 16.0f : 18.0f, nullptr, SensorReadClass::VALID};
}
void sensorTask(void*);
int main() {
    try { sensorTask(nullptr); } catch (const std::runtime_error&) {}
    size_t count=0, pos=0;
    while ((pos=Serial.output.find("ACC S0 ",pos)) != std::string::npos) { ++count; pos+=7; }
    assert(count == 5);
    assert(Serial.output.find("NEAR_HOLD enter") != std::string::npos);
    assert(Serial.output.find("NEAR_HOLD exit") != std::string::npos);
    assert(Serial.output.find("rej=below minimum") != std::string::npos);
    assert(Serial.output.find("status=near_hold") != std::string::npos);
}
''')
    exe = tmp_path / 'sensor_task_test'
    sources = ROOT / 'firmware/sensor-node/src'
    subprocess.run([compiler, '-std=c++17', '-DTBS_ACCURACY_PROBE=1', '-I', str(tmp_path),
                    '-I', str(ROOT / 'firmware/sensor-node/include'), '-I', str(ROOT / 'firmware/shared'),
                    str(harness), str(sources / 'sensor_task.cpp'), str(sources / 'near_hold.cpp'),
                    str(sources / 'distance_filter.cpp'), '-o', str(exe)],
                   check=True, capture_output=True, text=True)
    subprocess.run([str(exe)], check=True, capture_output=True, text=True)
