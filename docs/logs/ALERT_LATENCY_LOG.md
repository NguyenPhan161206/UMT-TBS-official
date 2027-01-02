# DMXT-82 — Probe độ trễ cảnh báo đầu–cuối trên 2 board & công cụ phân tích

- **Ngày:** 2027-01-01
- **Issue:** DMXT-82 (P1 — Probe độ trễ cảnh báo đầu–cuối trên 2 board và công cụ phân tích)
- **Nhánh:** `khuong`

## 1. Mục tiêu
- Bổ sung cờ `TBS_ALERT_PROBE=1` và env `yolo_uno_alertprobe` (kế thừa `yolo_uno_latency`) trên cả `sensor-node` và `waveshare-screen`.
- Ghi mốc thời gian `esp_timer_get_time()` (µs) qua hàng đợi và task in nền (không in trong ISR/Wi-Fi callback), đủ 8 sự kiện `AL` (`RD`, `OUT`, `BUZ`, `TX`, `LOOP`, `RX`, `UI`, `FLUSH` dùng `LV_EVENT_REFR_READY`).
- Xây dựng công cụ phân tích `tools/latency/analyze_alert_latency.py` + unit test `tools/latency/test_alert_latency.py` (xử lý tràn `seq` 16-bit, rớt dòng log, không trừ chéo đồng hồ 2 board).

## 2. File đã tạo / sửa
- `firmware/sensor-node/platformio.ini`, `include/alert_probe.h`, `src/alert_probe.cpp`, `src/main.cpp`, `src/buzzer.cpp`
- `firmware/waveshare-screen/platformio.ini`, `src/CMakeLists.txt`, `src/alert_probe.h`, `src/alert_probe.c`, `src/main.c`
- `tools/latency/analyze_alert_latency.py`
- `tools/latency/test_alert_latency.py`
- `docs/LATENCY_TEST.md` (bổ sung mục 6 và giới hạn đo)

## 3. Lệnh & kết quả kiểm chứng
- `C:\msys64\ucrt64\bin\python.exe tools/latency/test_alert_latency.py` → `TEST-ALERT-LATENCY OK (4 passed)`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/scan_secrets.py` → `SECRET-SCAN OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/arch_guard.py` → `[arch-guard] ARCH-GUARD OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/check_rulechain_thresholds.py` → `CHECK-RULECHAIN OK`
- Build `sensor-node`: `pio run -e yolo_uno -e yolo_uno_latency -e yolo_uno_alertprobe` → **3 succeeded** (`yolo_uno_alertprobe`: RAM 13.8%, Flash 43.1%).
- Kiểm tra ELF `sensor-node` (`AL RD s=%u` & `LAT RTT`): `yolo_uno` = `False`, `yolo_uno_latency` = `False`, `yolo_uno_alertprobe` = `True` (có cả `LAT RTT`) → **SENSOR-ELF-ISOLATION OK**.
- Build `waveshare-screen`: `pio run -e yolo_uno -e yolo_uno_latency -e yolo_uno_alertprobe` → **3 succeeded** (`yolo_uno_alertprobe`: RAM 32.8%, Flash 32.0%).
- Kiểm tra ELF `waveshare-screen` (`RX seq=%u t=%lld zone=%u`): `yolo_uno` = `False`, `yolo_uno_latency` = `False`, `yolo_uno_alertprobe` = `True` → **SCREEN-ELF-ISOLATION OK**.

## 4. Phần còn lại chờ phần cứng (không tự đóng toàn bộ DMXT-82)
- Chạy thử 60 s trên 2 board thật chạy env `yolo_uno_alertprobe` để xác nhận đủ 8 loại dòng `AL`, lưu CSV vào `data/latency/` và điền bảng số liệu thực tế vào log này.
