# DMXT-85 — Công cụ ghi, gán nhãn và phân tích dữ liệu hiện trường trên xe

- **Ngày:** 2027-01-01
- **Issue:** DMXT-85 (P1 — Công cụ ghi, gán nhãn và tính vùng phủ, bỏ sót, báo nhầm cho buổi thử trên xe)
- **Nhánh:** `khuong`

## 1. Mục tiêu
- Bổ sung môi trường firmware `yolo_uno_fieldlog` (`-DTBS_FIELD_LOG=1`) in dòng `FT t=...` mỗi chu kỳ theo đúng thứ tự wire slot ESP-NOW, không đổi hành vi đo/lọc/cảnh báo và không rò chuỗi log vào bản phát hành (`yolo_uno`).
- Xây dựng bộ công cụ PC trong `tools/fieldtest/` (dùng lại `tools/serial_ports.py::resolve_port` và `tools/latency/measure_latency.py::describe`).
- Viết bộ unit test tổng hợp (`tools/fieldtest/test_fieldtest.py`) và tài liệu định nghĩa chỉ số dùng cho bài báo (`docs/FIELD_TEST.md`).

## 2. File đã tạo / sửa
- `firmware/sensor-node/platformio.ini`: thêm `[env:yolo_uno_fieldlog]` (`-DTBS_FIELD_LOG=1`).
- `firmware/sensor-node/include/field_log.h` & `firmware/sensor-node/src/field_log.cpp`: đóng gói định dạng dòng `FT t=<ms> raw=[..] cls=[..] out=[..] h=[..] zone=<n> buz=<0|1|2> hold=[..]` (biên dịch rỗng khi tắt `TBS_FIELD_LOG`).
- `firmware/sensor-node/src/main.cpp`: gọi hook `fieldLogBeginCycle` / `fieldLogRecordSkipped` / `fieldLogRecordSample` / `fieldLogEmit` trong `sensorTask`.
- `tools/fieldtest/__init__.py`
- `tools/fieldtest/record_fieldtest.py`: ghi serial JSONL, phím đánh dấu `e/d/x/n/q`, metadata lượt, đồng hồ PC cỡ lớn (`--show-clock`).
- `tools/fieldtest/analyze_fieldtest.py`: tính phát hiện/bỏ sót (`[t_e - 0.3s, t_x]`, `DANGER` với `t_d`), trễ phát hiện, báo nhầm ngoài `[t_e - 1s, t_x + 1s]` tách `CAUTION+`/`DANGER` kèm slot kích hoạt, vùng phủ tĩnh (`>= 80%`), Wilson 95%, xuất `coverage.csv` và `coverage_map.svg`.
- `tools/fieldtest/test_fieldtest.py`: 6 unit test tổng hợp (chạy được cả `pytest` và độc lập).
- `docs/FIELD_TEST.md`: hướng dẫn sử dụng và định nghĩa chính thức các chỉ số cho bài báo.

## 3. Lệnh & kết quả kiểm chứng
- `C:\msys64\ucrt64\bin\python.exe tools/fieldtest/test_fieldtest.py` → `TEST-FIELDTEST OK (6 passed)`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/scan_secrets.py` → `SECRET-SCAN OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/arch_guard.py` → `[arch-guard] ARCH-GUARD OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/check_rulechain_thresholds.py` → `CHECK-RULECHAIN OK`
- `pio run -e yolo_uno_fieldlog -e yolo_uno` → **2 succeeded** (`yolo_uno` SUCCESS, `yolo_uno_fieldlog` SUCCESS: RAM 13.6%, Flash 43.1%).
- Kiểm tra tách chuỗi ELF (`FT t=%lu`): `yolo_uno` = `False`, `yolo_uno_fieldlog` = `True` → **ELF-ISOLATION OK**.

## 4. Phần còn lại chờ phần cứng (không tự đánh dấu hoàn tất toàn bộ DMXT-85)
- Chạy thử trên bàn 5 phút với 2 lượt giả bằng board thật để xác nhận ra đủ bảng và bản đồ từ dữ liệu serial thật.
- Cập nhật trường `hold=[..]` từ `0` sang trạng thái giữ vùng gần thật sau khi hoàn tất DMXT-80.
