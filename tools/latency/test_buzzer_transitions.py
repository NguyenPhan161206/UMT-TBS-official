"""Run the real buzzer task against fake GPIO and task scheduling."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_buzzer_probe_reports_off_on_danger_exit(tmp_path):
    compiler = shutil.which('g++')
    if not compiler:
        pytest.skip('g++ unavailable')
    stubs = {
        'Arduino.h': '''#pragma once
#include <stdint.h>
#define OUTPUT 1
#define LOW 0
#define pdMS_TO_TICKS(x) (x)
void pinMode(int,int); void digitalWrite(int,int); void noTone(int); void tone(int,int);
uint32_t millis(); void vTaskDelay(uint32_t);
''',
        'buzzer.h': '''#pragma once
#include "thresholds.h"
void buzzerInit(); void buzzerTask(void*);
''',
        'shared_state.h': '''#pragma once
bool sharedStateGetNearest(float&); bool sharedStateGetMute();
''',
        'alert_probe.h': '''#pragma once
#include <stdint.h>
void alertProbeOnBuzzer(uint8_t);
''',
        'task_cfg.h': '#pragma once\n#define TASK_POLL_INTERVAL_MS 20\n',
    }
    for name, content in stubs.items():
        (tmp_path / name).write_text(content)
    source = ROOT / 'firmware/sensor-node/src/buzzer.cpp'
    harness = tmp_path / 'harness.cpp'
    harness.write_text('''#include <vector>
#include <stdexcept>
#include <cassert>
#include <stdint.h>
static int idx; static int mode; static std::vector<int> events;
void pinMode(int,int) {} void digitalWrite(int,int) {} void noTone(int) {} void tone(int,int) {}
uint32_t millis() { return idx * 20; }
void vTaskDelay(uint32_t) { if (++idx == 2) throw std::runtime_error("done"); }
bool sharedStateGetNearest(float &d) { d = idx == 0 ? 20.0f : mode == 0 ? 50.0f : 150.0f; return true; }
bool sharedStateGetMute() { return idx == 1 && mode == 2; }
void alertProbeOnBuzzer(uint8_t s) { events.push_back(s); }
#include "''' + str(source) + '''"
int main() {
  for (mode=0; mode<3; ++mode) { idx=0; events.clear();
    try { buzzerTask(nullptr); } catch (const std::runtime_error&) {}
    assert(events == std::vector<int>({2,0}));
  }
}
''')
    exe = tmp_path / 'buzzer_test'
    subprocess.run([compiler, '-std=c++17', '-I', str(tmp_path), '-I', str(ROOT / 'firmware/shared'),
                    str(harness), '-o', str(exe)], check=True, capture_output=True, text=True)
    subprocess.run([str(exe)], check=True, capture_output=True, text=True)
