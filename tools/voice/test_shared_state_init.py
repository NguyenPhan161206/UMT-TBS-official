"""Exercise real shared-state initialization/mute with fake RTOS, without a board."""
from pathlib import Path
import os
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
STUBS = {
    "Arduino.h": r"""
#pragma once
#include <stdint.h>
#include <cstdio>
#define F(x) x
struct SerialStub {
    void println(const char* text) {
        fputs(text,stderr); fputc('\n',stderr); fflush(stderr);
    }
};
extern SerialStub Serial;
uint32_t millis();
""",
    "freertos/FreeRTOS.h": r"""
#pragma once
#include <stdint.h>
typedef uint32_t TickType_t;
typedef int BaseType_t;
#define pdTRUE 1
#define pdFALSE 0
#define pdMS_TO_TICKS(x) (x)
""",
    "freertos/semphr.h": r"""
#pragma once
#include "FreeRTOS.h"
typedef void* SemaphoreHandle_t;
SemaphoreHandle_t xSemaphoreCreateMutex();
BaseType_t xSemaphoreTake(SemaphoreHandle_t,TickType_t);
BaseType_t xSemaphoreGive(SemaphoreHandle_t);
""",
}

HARNESS = r"""
#include <cassert>
#include <cstdio>
#include <string>
#include "Arduino.h"
#include "freertos/semphr.h"
SerialStub Serial;
static bool allocate=true, lockAvailable=true;
static unsigned allocations=0, takes=0, gives=0;
uint32_t millis() {return 123;}
SemaphoreHandle_t xSemaphoreCreateMutex() {
    ++allocations;
    return allocate?reinterpret_cast<void*>(1):nullptr;
}
BaseType_t xSemaphoreTake(SemaphoreHandle_t mutex,TickType_t wait) {
    assert(mutex!=nullptr && wait<=10); ++takes;
    return lockAvailable?pdTRUE:pdFALSE;
}
BaseType_t xSemaphoreGive(SemaphoreHandle_t mutex) {
    assert(mutex!=nullptr); ++gives; return pdTRUE;
}
#include "STATE_SOURCE"

int main(int argc,char** argv) {
    assert(argc==2);
    std::string mode=argv[1];
    if (mode=="allocation_failure") {
        allocate=false;
        sharedStateInit();
        puts("MUST_NOT_REACH"); return 99;
    }
    if (mode=="mute_before_init") {
        assert(!sharedStateGetMute());
        sharedStateSetMute(true); assert(sharedStateGetMute());
        sharedStateSetMute(false); assert(!sharedStateGetMute());
        assert(allocations==0 && takes==0 && gives==0);
    } else {
        sharedStateInit(); assert(allocations==1);
        if (mode=="normal") {
            assert(!sharedStateGetMute());
            for (size_t i=0;i<SENSOR_COUNT;++i)
                assert(sharedStateGetHealth(i)==SENSOR_HEALTH_DISCONNECTED);
            float distance=42; size_t index=99;
            assert(!sharedStateGetNearestIndex(index,distance));
            assert(!sharedStateGetNearest(distance));
        } else if (mode=="repeat_init") {
            sharedStateSetHealth(1,SENSOR_HEALTH_OK);
            sharedStateSetMute(true);
            sharedStateInit();
            assert(allocations==1 && sharedStateGetMute());
            for (size_t i=0;i<SENSOR_COUNT;++i)
                assert(sharedStateGetHealth(i)==SENSOR_HEALTH_DISCONNECTED);
        } else if (mode=="mute_with_lock_unavailable") {
            lockAvailable=false;
            sharedStateSetMute(true); assert(sharedStateGetMute());
            sharedStateSetMute(false); assert(!sharedStateGetMute());
            assert(takes==0 && gives==0);
        } else if (mode=="distance_unchanged") {
            sharedStateSet(4,80,true); sharedStateSetHealth(4,SENSOR_HEALTH_OK);
            sharedStateSet(0,25,true); sharedStateSetHealth(0,SENSOR_HEALTH_OK);
            sharedStateSetMute(true);
            size_t index=99; float nearest=0;
            assert(sharedStateGetNearestIndex(index,nearest) && index==0 && nearest==25);
            assert(sharedStateGetUpdatedMs(0)==123);
            assert(takes==gives && takes==6);
        } else {assert(false);}
    }
    puts("PASS");
}
"""


def disable_core_dumps():
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


@pytest.fixture(scope="module")
def executable(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shared-state")
    compiler = shutil.which("g++")
    assert compiler, "g++ is required for shared-state host regression"
    for name, source in STUBS.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source)
    source = folder / "shared-state.cpp"
    source.write_text(HARNESS.replace("STATE_SOURCE", str(ROOT / "firmware/sensor-node/src/shared_state.cpp")))
    target = folder / "shared-state"
    build = subprocess.run([
        compiler, "-std=c++11", "-Wall", "-Wextra", "-Werror",
        "-I" + str(folder), "-I" + str(ROOT / "firmware/sensor-node/include"),
        "-I" + str(ROOT / "firmware/shared"), str(source), "-o", str(target),
    ], capture_output=True, text=True, timeout=30)
    assert build.returncode == 0, build.stdout + build.stderr
    return target


@pytest.mark.parametrize("scenario", [
    "normal", "repeat_init", "mute_with_lock_unavailable",
    "mute_before_init", "distance_unchanged", "allocation_failure",
])
def test_shared_state(executable, scenario):
    options = {"preexec_fn": disable_core_dumps} if os.name == "posix" else {}
    result = subprocess.run(
        [str(executable), scenario], capture_output=True, text=True, timeout=5,
        cwd=executable.parent, **options,
    )
    if scenario == "allocation_failure":
        assert result.returncode != 0
        assert "MUST_NOT_REACH" not in result.stdout
        assert "[STATE] FATAL: shared mutex allocation failed" in result.stderr
        assert not list(executable.parent.glob("core*"))
    else:
        assert result.returncode == 0, result.stdout + result.stderr
        assert result.stdout.strip() == "PASS"
