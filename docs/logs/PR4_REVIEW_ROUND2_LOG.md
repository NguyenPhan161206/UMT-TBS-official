# PR4 — sửa các phát hiện review lần 2

Base `f162346`; roadmap `docs/roadmaps/pr4-review-round2.roadmap.json`; chỉ kiểm thử phần mềm.

## Giai đoạn 1

- Lượt không có mẫu hoặc khoảng trống >1000 ms được báo không đủ dữ liệu, không tính vào mẫu số; test thiếu mẫu và khoảng trống. Ngưỡng 1000 ms là ngưỡng chất lượng dữ liệu đề xuất, cần xác nhận nhịp thực tế.
- `python3.12 -m pytest tools/fieldtest -q`: 9 pass.

## Giai đoạn 2

- Chỉ tính báo nhầm trong phần C cảnh trống, tách phiên metadata; A/B/D/E không là nền. Không có thời gian C thì báo unavailable thay vì 0/h. Test A/B/C/D/E tổng hợp; pytest fieldtest 10 pass. Quy tắc bảo thủ này cần ghi lại khi so sánh định nghĩa Jira cũ.

## Giai đoạn 3

- Bổ sung AL BUZ OFF khi DANGER → CAUTION. Test biên dịch buzzerTask thật với GPIO/RTOS giả: tái hiện fail trước sửa, pass sau sửa cho CAUTION/SAFE/MUTE. `python3.12 -m pytest tools/latency -q`: 14 pass; build `yolo_uno_alertprobe` SUCCESS. Chưa đo thiết bị.

## Giai đoạn 4

- Biên dịch và chạy `sensor_task.cpp` thật cùng bộ lọc/near-hold, giả lập dữ liệu siêu âm và RTOS; xác nhận ACC ghi đủ mẫu khi vào, giữ và thoát near-hold. Thêm `tools/accuracy` vào CI. `python3.12 -m pytest tools/accuracy -q`: 10 pass. Không thay thế phép đo cảm biến thật.

## Giai đoạn 5 — tổng kiểm

- Khi tổng kiểm phát hiện tổng hợp 0/0 hiện 0%, đã sửa CAUTION/DANGER thành unavailable và kiểm thử trường hợp này.
- `scan_secrets.py`, `arch_guard.py`, `check_rulechain_thresholds.py`: OK.
- `python3.12 -m pytest tools/guard/test_guard.py tools/voice tools/fieldtest tools/latency tools/accuracy -q`: 94 pass.
- `python3.12 -m platformio test -e native`: 29 pass.
- Build sensor-node 6 env: `yolo_uno`, `yolo_uno_coreiot`, `yolo_uno_accuracy`, `yolo_uno_alertprobe`, `yolo_uno_fieldlog`, `yolo_uno_voice`: SUCCESS; PlatformIO local 6.2.0 khác CI 6.1.19.
- Chưa flash, đo thiết bị, kiểm âm thanh, cloud hoặc thực địa; build và dữ liệu giả không chứng minh đạt nghiệm thu vật lý. Khoảng hở 1000 ms và quy tắc cảnh C cần đối chiếu phương án đo thực tế; X3 cần xác nhận bằng dữ liệu/giảng viên. CI trên GitHub cho các commit local chưa chạy.
