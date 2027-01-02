#include "alert_probe.h"

#if defined(TBS_ALERT_PROBE) && TBS_ALERT_PROBE

#include <stdbool.h>
#include <stdint.h>

#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "thresholds.h"

typedef enum {
    AL_EV_RX = 0,
    AL_EV_UI = 1,
    AL_EV_FLUSH = 2,
} al_ev_kind_t;

typedef struct {
    al_ev_kind_t kind;
    uint16_t seq;
    uint8_t zone;
    int64_t t_us;
} al_probe_ev_t;

static QueueHandle_t s_queue = NULL;
static int8_t s_prev_rx_zone = -1;
static int8_t s_prev_ui_zone = -1;
static volatile bool s_wait_flush = false;

static uint8_t msg_worst_zone(const espnow_sensor_msg_t *msg)
{
    uint8_t worst = SENSOR_ZONE_SAFE;
    for (uint8_t i = 0; i < ESPNOW_SENSOR_SLOT_COUNT; i++) {
        if (!msg->valid[i] || msg->distance_cm[i] <= 0.0f) {
            continue;
        }
        if (msg->health[i] == SENSOR_HEALTH_DISCONNECTED ||
            msg->health[i] == SENSOR_HEALTH_STALE) {
            continue;
        }
        if (msg->distance_cm[i] <= (float)SENSOR_DANGER_CM) {
            return SENSOR_ZONE_DANGER;
        }
        if (msg->distance_cm[i] <= (float)SENSOR_CAUTION_CM) {
            worst = SENSOR_ZONE_CAUTION;
        }
    }
    return worst;
}

static void push_ev(const al_probe_ev_t *ev)
{
    if (s_queue != NULL) {
        (void)xQueueSend(s_queue, ev, 0);
    }
}

static void alert_probe_task(void *arg)
{
    (void)arg;
    al_probe_ev_t ev;
    for (;;) {
        if (xQueueReceive(s_queue, &ev, portMAX_DELAY) != pdTRUE) {
            continue;
        }
        if (ev.kind == AL_EV_RX) {
            ESP_LOGI("AL", "RX seq=%u t=%lld zone=%u",
                     (unsigned)ev.seq, (long long)ev.t_us, (unsigned)ev.zone);
        } else if (ev.kind == AL_EV_UI) {
            ESP_LOGI("AL", "UI seq=%u t=%lld zone=%u",
                     (unsigned)ev.seq, (long long)ev.t_us, (unsigned)ev.zone);
        } else if (ev.kind == AL_EV_FLUSH) {
            ESP_LOGI("AL", "FLUSH t=%lld", (long long)ev.t_us);
        }
    }
}

static void on_display_refr_ready(lv_event_t *e)
{
    (void)e;
    if (!s_wait_flush) {
        return;
    }
    s_wait_flush = false;
    al_probe_ev_t ev = {
        .kind = AL_EV_FLUSH,
        .seq = 0,
        .zone = 0,
        .t_us = esp_timer_get_time(),
    };
    push_ev(&ev);
}

void alert_probe_init(void)
{
    if (s_queue != NULL) {
        return;
    }
    s_queue = xQueueCreate(32, sizeof(al_probe_ev_t));
    if (s_queue != NULL) {
        xTaskCreate(alert_probe_task, "AlertProbe", 3072, NULL, 1, NULL);
    }
}

void alert_probe_attach_display(lv_display_t *disp)
{
    if (disp != NULL) {
        lv_display_add_event_cb(disp, on_display_refr_ready, LV_EVENT_REFR_READY, NULL);
    }
}

void alert_probe_on_rx(const espnow_sensor_msg_t *msg)
{
    if (msg == NULL) {
        return;
    }
    int64_t t_us = esp_timer_get_time();
    uint8_t z = msg_worst_zone(msg);
    if ((int8_t)z == s_prev_rx_zone) {
        return;
    }
    s_prev_rx_zone = (int8_t)z;
    al_probe_ev_t ev = {
        .kind = AL_EV_RX,
        .seq = msg->seq,
        .zone = z,
        .t_us = t_us,
    };
    push_ev(&ev);
}

void alert_probe_on_ui(const espnow_sensor_msg_t *msg)
{
    if (msg == NULL) {
        return;
    }
    int64_t t_us = esp_timer_get_time();
    uint8_t z = msg_worst_zone(msg);
    if ((int8_t)z == s_prev_ui_zone) {
        return;
    }
    s_prev_ui_zone = (int8_t)z;
    s_wait_flush = true;
    al_probe_ev_t ev = {
        .kind = AL_EV_UI,
        .seq = msg->seq,
        .zone = z,
        .t_us = t_us,
    };
    push_ev(&ev);
}

#endif
