#pragma once

#include "espnow_protocol.h"
#include "lvgl.h"

#if defined(TBS_ALERT_PROBE) && TBS_ALERT_PROBE

void alert_probe_init(void);
void alert_probe_attach_display(lv_display_t *disp);
void alert_probe_on_rx(const espnow_sensor_msg_t *msg);
void alert_probe_on_ui(const espnow_sensor_msg_t *msg);

#else

static inline void alert_probe_init(void) {}
static inline void alert_probe_attach_display(lv_display_t *disp) { (void)disp; }
static inline void alert_probe_on_rx(const espnow_sensor_msg_t *msg) { (void)msg; }
static inline void alert_probe_on_ui(const espnow_sensor_msg_t *msg) { (void)msg; }

#endif
