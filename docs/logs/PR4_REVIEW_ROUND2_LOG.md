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
