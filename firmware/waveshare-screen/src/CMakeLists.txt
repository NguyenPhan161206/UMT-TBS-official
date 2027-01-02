idf_component_register(
    SRCS
        "main.c"
        "alert_probe.c"
        "soak_heartbeat.c"
        "bsp/waveshare_rgb_lcd_port.c"
    INCLUDE_DIRS
        "."
        "bsp"
        "../../shared"
    REQUIRES
        esp_lcd
        driver
        esp_driver_gpio
        esp_driver_i2c
        esp_lvgl_adapter
        esp_lcd_touch_gt911
        lvgl
        cjson
        sensor_model
        coreiot_client
        espnow_receiver
        ui_dashboard
        vehicle_profile
        vehicle_store
        nvs_flash
        esp_wifi
        esp_event
        esp_netif
        esp_timer
)

# Env yolo_uno_alertprobe truyền -DTBS_ALERT_PROBE=1 qua board_build.cmake_extra_args (DMXT-82).
if(TBS_ALERT_PROBE)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE TBS_ALERT_PROBE=1)
endif()