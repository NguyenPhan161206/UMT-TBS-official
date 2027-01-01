# DMXT-80 — Giữ cảnh báo DANGER khi vật vào vùng mù gần (`near_hold`)

- **Ngày:** 2027-01-01
- **Issue:** DMXT-80 (P1 — Firmware giữ DANGER khi vật vào vùng mù gần và test native)
- **Nhánh:** `khuong`

## 1. Quy tắc & tham số (`firmware/shared/thresholds.h`)
- Hằng số dùng chung (kèm `TBS_STATIC_ASSERT`):
  - `NEAR_HOLD_ENTER_BELOW_MIN = 2`
  - `NEAR_HOLD_ENTER_MISS = 2`
  - `NEAR_HOLD_ARM_CM = 40.0f`, `NEAR_HOLD_ARM_WINDOW_MS = 500`
  - `NEAR_HOLD_REPORT_CM = MIN_DISTANCE_CM` (15.0 cm)
  - `NEAR_HOLD_EXIT_NEAR_SAMPLES = 2`
  - `NEAR_HOLD_MAX_MS = 5000` (X3 tạm thời, chờ chốt theo Q2 của DMXT-79 & GVHD)
- Thêm `SENSOR_HEALTH_NEAR_HOLD` ở cuối `sensor_health_t` (không đổi giá trị cũ 0..3).
- Thêm `SensorReadClass` (`VALID`, `BELOW_MIN`, `NO_ECHO`, `OVER_MAX`, `ECHO_STUCK`) vào `SensorReading` (không so sánh chuỗi `reading.error`).
- **Vào HOLD:** `E1` (2 mẫu `BELOW_MIN` liên tiếp) hoặc `E2` (đang armed + 2 mẫu lỗi liên tiếp). Trong HOLD: `valid=1`, `distance=NEAR_HOLD_REPORT_CM`, `health=SENSOR_HEALTH_NEAR_HOLD`, bỏ qua ngắt nhanh `DISCONNECTED`, `MUTE` vẫn giữ hiệu lực.
- **Thoát HOLD:** `X1` (2 mẫu `VALID` nhất quán ≤ `SENSOR_CAUTION_CM`, seed lại `DistanceFilter` không tạo khoảng `valid=0`), `X2` (5 mẫu `VALID` > `SENSOR_CAUTION_CM` nhất quán, xuất mẫu gần nhất), `X3` (toàn mẫu mất echo/lỗi kéo dài ≥ `NEAR_HOLD_MAX_MS` → chuyển `DISCONNECTED`).
- **Log chuyển trạng thái:** `[S<i>] NEAR_HOLD enter reason=<E1|E2>` và `[S<i>] NEAR_HOLD exit reason=<X1|X2|X3> held_ms=<n>`.

## 2. File đã tạo / sửa
- `firmware/shared/thresholds.h`
- `firmware/sensor-node/include/near_hold.h` & `src/near_hold.cpp` (thuần C++, chạy trên `native`)
- `firmware/sensor-node/include/distance_filter.h` & `src/distance_filter.cpp` (`DistanceFilter::seed`)
- `firmware/sensor-node/include/ultrasonic_sensor.h` & `src/ultrasonic_sensor.cpp` (`SensorReadClass`)
- `firmware/sensor-node/src/main.cpp` & `platformio.ini`
- `firmware/sensor-node/test/test_near_hold.cpp` & `test_runner.cpp` (10 test native mới)
- `firmware/waveshare-screen/src/main.c` & `host_sim/tests/test_hazard_core.c`
- `docs/HARDWARE_INSTALLATION.md` (dòng 112) & `docs/TEST_PROTOCOL.md` (mục 2.3)

## 3. Lệnh & kết quả kiểm chứng
- `pio test -e native` (sensor-node) → **29/29 PASSED** (19 test cũ + 10 test `near_hold` mới).
- `hazard_core_tests` (host_sim, có test `SENSOR_HEALTH_NEAR_HOLD`) → **74 checks PASSED**.
- `pio run -e yolo_uno -e yolo_uno_coreiot` (sensor-node) → **2 succeeded** (`yolo_uno_coreiot`: RAM 14.2%, Flash 43.8%).
- `pio run -e yolo_uno` (waveshare-screen) → **1 succeeded** (RAM 32.7%, Flash 32.0%).
- `scan_secrets.py`, `arch_guard.py`, `check_rulechain_thresholds.py` → đều **OK**.

## 4. Phần còn lại chờ phần cứng (không tự đóng DMXT-80 / DMXT-74)
- Phương án `X3` cuối cùng phụ thuộc câu Q2 của **DMXT-79** và phê duyệt của GVHD.
- Nghiệm thu phần cứng (H1–H9) thực hiện trên 2 board thật ở **DMXT-74**.
