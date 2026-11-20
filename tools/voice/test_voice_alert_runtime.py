"""Regression tests compile the real voice module with fake I2S/RTOS (no board).
Run: python3.12 -m pytest tools/voice/test_voice_alert_runtime.py -q
"""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
STUBS = {
    "freertos/FreeRTOS.h": r"""
#pragma once
#include <stdint.h>
typedef uint32_t TickType_t;
typedef int BaseType_t;
#define pdPASS 1
#define pdMS_TO_TICKS(x) (x)
""",
    "freertos/task.h": r"""
#pragma once
#include "FreeRTOS.h"
typedef void* TaskHandle_t;
typedef void (*TaskFunction_t)(void*);
BaseType_t xTaskCreatePinnedToCore(TaskFunction_t,const char*,uint32_t,void*,unsigned,TaskHandle_t*,int);
void vTaskDelay(TickType_t);
void vTaskDelete(TaskHandle_t);
""",
    "Arduino.h": r"""
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string>
#include "freertos/task.h"
#define F(x) x
#define ESP_INTR_FLAG_LEVEL1 1
struct SerialStub {
    std::string text;
    void println(const char*);
    void printf(const char*,...);
};
extern SerialStub Serial;
uint32_t millis();
""",
    "esp_err.h": r"""
#pragma once
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_FAIL -1
#define ESP_ERR_NO_MEM 0x101
#define ESP_ERR_INVALID_ARG 0x102
#define ESP_ERR_INVALID_STATE 0x103
#define ESP_ERR_INVALID_SIZE 0x104
#define ESP_ERR_TIMEOUT 0x107
const char* esp_err_to_name(esp_err_t);
""",
    "driver/i2s.h": r"""
#pragma once
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"
#include "freertos/task.h"
typedef int i2s_port_t;
typedef int i2s_mode_t;
#define I2S_NUM_0 0
#define I2S_MODE_MASTER 1
#define I2S_MODE_TX 2
#define I2S_BITS_PER_SAMPLE_16BIT 16
#define I2S_CHANNEL_FMT_RIGHT_LEFT 2
#define I2S_COMM_FORMAT_STAND_I2S 1
#define I2S_PIN_NO_CHANGE -1
struct i2s_config_t {
    int mode; uint32_t sample_rate;
    int bits_per_sample,channel_format,communication_format,intr_alloc_flags;
    int dma_buf_count,dma_buf_len;
    bool use_apll,tx_desc_auto_clear;
    int fixed_mclk;
};
struct i2s_pin_config_t {
    int mck_io_num,bck_io_num,ws_io_num,data_out_num,data_in_num;
};
esp_err_t i2s_driver_install(int,const i2s_config_t*,int,void*);
esp_err_t i2s_driver_uninstall(int);
esp_err_t i2s_set_pin(int,const i2s_pin_config_t*);
esp_err_t i2s_zero_dma_buffer(int);
esp_err_t i2s_write(int,const void*,size_t,size_t*,TickType_t);
""",
}

HARNESS = r"""
#include <algorithm>
#include <cassert>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "Arduino.h"
#include "driver/i2s.h"
#include "voice_alert.h"
#include "voice_clips.h"

struct StopTask {};
struct BuzzerFallback {};
SerialStub Serial;
static std::string mode;
static bool muted=false, nearest=true, danger=false, stopOnComplete=false;
static unsigned calls=0, installs=0, uninstalls=0, pinCalls=0, zeroCalls=0;
static unsigned installFailures=0, pinFailures=0, delays=0, buzzerCalls=0, deleted=0;
static uint32_t nowMs=0;
static i2s_pin_config_t pins;
static std::vector<int16_t> output;
struct Created { TaskFunction_t fn; uint32_t stack; unsigned priority; int core; };
static std::vector<Created> created;
static std::vector<int> creationResults;
static int16_t pcm[300];
#define CLIP {pcm,300}
const voice_clip_t VOICE_CLIPS[VOICE_CLIP_COUNT] = {
    CLIP,CLIP,CLIP,CLIP,CLIP,CLIP,CLIP,CLIP,CLIP,CLIP,CLIP,{nullptr,0}
};

void SerialStub::println(const char* s) { text += s; text += "\n"; }
void SerialStub::printf(const char* format,...) {
    char line[512];
    va_list args; va_start(args,format);
    vsnprintf(line,sizeof(line),format,args); va_end(args);
    text += line;
    if (stopOnComplete && strstr(line,"DMA_QUEUED")) throw StopTask{};
}
uint32_t millis() { return nowMs; }
void vTaskDelay(TickType_t ticks) {
    nowMs += ticks; ++delays;
    if (mode=="muted_task" && delays>=5) throw StopTask{};
}
void vTaskDelete(TaskHandle_t) { ++deleted; }
bool sharedStateGetMute() { return muted; }
bool sharedStateGetNearestIndex(size_t& index,float& distance) {
    index=0; distance=danger?20.0f:60.0f; return nearest;
}
extern "C" void buzzerTask(void*) { ++buzzerCalls; throw BuzzerFallback{}; }
const char* esp_err_to_name(esp_err_t e) {
    return e==ESP_OK?"ESP_OK":e==ESP_ERR_NO_MEM?"ESP_ERR_NO_MEM":"FAKE_I2S_ERROR";
}
esp_err_t i2s_driver_install(int,const i2s_config_t* cfg,int,void*) {
    ++installs;
    assert(cfg->sample_rate==16000 && cfg->bits_per_sample==16);
    if (installFailures) {--installFailures; return ESP_ERR_NO_MEM;}
    return ESP_OK;
}
esp_err_t i2s_driver_uninstall(int) {++uninstalls; return ESP_OK;}
esp_err_t i2s_set_pin(int,const i2s_pin_config_t* p) {
    ++pinCalls; pins=*p;
    if (pinFailures) {--pinFailures; return ESP_ERR_INVALID_ARG;}
    return ESP_OK;
}
esp_err_t i2s_zero_dma_buffer(int) {++zeroCalls; return ESP_OK;}
esp_err_t i2s_write(int,const void* src,size_t n,size_t* written,TickType_t wait) {
    ++calls;
    assert(wait>0 && wait<=100); // Regression: no portMAX_DELAY.
    *written=0;
    if (mode=="error" || (mode=="recover_once" && calls==1)) return ESP_FAIL;
    if (mode=="zero") return ESP_OK;
    if (mode=="misaligned") {*written=1; return ESP_OK;}
    if (mode=="oversized") {*written=n+4; return ESP_OK;}
    bool partial=mode=="partial" || mode=="slow" || mode=="mute_mid" || mode=="danger_mid";
    size_t take=std::min(n,(size_t)(partial?(mode=="slow"?4:16):n));
    const int16_t* values=static_cast<const int16_t*>(src);
    output.insert(output.end(),values,values+take/2);
    *written=take;
    nowMs += mode=="slow"?wait:1;
    if (mode=="mute_mid") muted=true;
    if (mode=="danger_mid") danger=true;
    return ESP_OK;
}
BaseType_t xTaskCreatePinnedToCore(TaskFunction_t fn,const char*,uint32_t stack,
                                 void*,unsigned priority,TaskHandle_t* out,int core) {
    assert(*out==nullptr);
    created.push_back({fn,stack,priority,core});
    int result=creationResults.empty()?pdPASS:creationResults[created.size()-1];
    if (result==pdPASS) *out=reinterpret_cast<void*>(created.size());
    return result;
}
#include "VOICE_SOURCE"

static void expectFullPcm() {
    assert(output.size()==600);
    for (size_t i=0;i<300;++i) assert(output[i*2]==pcm[i] && output[i*2+1]==pcm[i]);
}
int main(int argc,char** argv) {
    assert(argc==2);
    mode=argv[1];
    for (size_t i=0;i<300;++i) pcm[i]=(int16_t)(i%2?-16000+(int)i:16000-(int)i);
    if (mode=="create_ok" || mode=="create_fallback" || mode=="create_fail") {
        creationResults=mode=="create_ok"?std::vector<int>{1}:mode=="create_fallback"?
                        std::vector<int>{0,1}:std::vector<int>{0,0};
        TaskHandle_t handle=reinterpret_cast<void*>(99);
        bool ok=voiceAlertStart(&handle);
        assert(ok==(mode!="create_fail"));
        assert((handle!=nullptr)==ok);
        assert(created.size()==(mode=="create_ok"?1:2));
        assert(created[0].fn==voiceAlertTask && created[0].stack==4096);
        for (const auto& t:created) assert(t.priority==1 && t.core==0);
        if (created.size()==2) assert(created[1].fn==buzzerTask && created[1].stack==2048);
    } else if (mode=="null_handle") {
        assert(!voiceAlertStart(nullptr) && created.empty());
    } else if (mode=="init_retry" || mode=="init_exhausted" || mode=="pin_exhausted") {
        if (mode=="pin_exhausted") pinFailures=10;
        else installFailures=mode=="init_retry"?2:10;
        if (mode=="init_retry") {
            assert(initializeWithRetry() && s_i2sReady && installs==3 && delays==2);
        } else {
            try {voiceAlertTask(nullptr); assert(false);} catch (const BuzzerFallback&) {}
            assert(installs==3 && buzzerCalls==1 && !s_i2sReady);
            assert(uninstalls==(mode=="pin_exhausted"?3u:0u));
        }
    } else if (mode=="persistent" || mode=="recover_once" || mode=="muted_task") {
        if (mode=="persistent") {mode="error"; danger=true;}
        if (mode=="muted_task") muted=true;
        stopOnComplete=(mode=="recover_once");
        try {voiceAlertTask(nullptr); assert(false);}
        catch (const BuzzerFallback&) {
            assert(mode=="error" && calls==3 && installs==3 && uninstalls==3);
        } catch (const StopTask&) {
            assert(buzzerCalls==0);
            if (mode=="muted_task") assert(calls==0 && installs==1);
            else {assert(installs==2 && uninstalls==1); expectFullPcm();}
        }
        assert(Serial.text.find("not speaker verification")!=std::string::npos);
    } else if (mode=="pin_cleanup" || mode=="reinit") {
        if (mode=="pin_cleanup") pinFailures=1;
        voiceAlertInit();
        if (mode=="pin_cleanup") {
            assert(!s_i2sReady && !s_driverInstalled && uninstalls==1);
            voiceAlertInit(); assert(s_i2sReady && installs==2);
        } else {
            voiceAlertInit(); assert(installs==2 && uninstalls==1 && s_i2sReady);
        }
    } else {
        voiceAlertInit();
        assert(s_i2sReady && pins.mck_io_num==-1);
        assert(pins.bck_io_num==12 && pins.ws_io_num==13 && pins.data_out_num==2);
        if (mode=="muted") muted=true;
        PlaybackResult result=playClipI2S(mode=="empty"?11:0,true);
        if (mode=="healthy" || mode=="partial") {
            assert(result==PlaybackResult::COMPLETE); expectFullPcm();
            assert(Serial.text.find("speaker not verified")!=std::string::npos);
        } else if (mode=="muted" || mode=="mute_mid" || mode=="danger_mid") {
            assert(result==PlaybackResult::STOPPED && s_i2sReady && uninstalls==0);
            assert(calls==(mode=="muted"?0u:1u));
        } else {
            assert(result==PlaybackResult::FAULT && !s_i2sReady && uninstalls==1);
            if (mode=="error" || mode=="zero") assert(calls==1 && output.empty());
            if (mode=="slow") assert(calls==3 && nowMs==250);
        }
    }
    puts("PASS");
}
"""


@pytest.fixture(scope="module")
def executable(tmp_path_factory):
    compiler = shutil.which("g++")
    assert compiler, "g++ is required for voice firmware host regressions"
    folder = tmp_path_factory.mktemp("voice-runtime")
    for name, source in STUBS.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    source = folder / "harness.cpp"
    source.write_text(HARNESS.replace("VOICE_SOURCE", str(ROOT / "firmware/sensor-node/src/voice_alert.cpp")))
    target = folder / "voice-runtime"
    command = [
        compiler, "-std=gnu++17", "-Wall", "-Wextra", "-Werror",
        "-I" + str(folder), "-I" + str(ROOT / "firmware/sensor-node/include"),
        "-I" + str(ROOT / "firmware/shared"), str(source), "-o", str(target),
    ]
    build = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert build.returncode == 0, build.stdout + build.stderr
    return target


@pytest.mark.parametrize("scenario", [
    "healthy", "partial", "error", "zero", "misaligned", "oversized", "slow",
    "muted", "mute_mid", "danger_mid", "empty", "pin_cleanup", "reinit",
    "init_retry", "init_exhausted", "pin_exhausted", "persistent", "recover_once",
    "muted_task", "create_ok", "create_fallback", "create_fail", "null_handle",
])
def test_voice_runtime(executable, scenario):
    result = subprocess.run([str(executable), scenario], capture_output=True, text=True, timeout=5)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "PASS"
