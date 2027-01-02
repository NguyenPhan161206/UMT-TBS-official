# PR #4 — Kế hoạch sửa phần mềm và tiến độ

Phạm vi: PR head `bef33a1`, nhánh `codex/pr4-software-fixes`. Mục tiêu là xử lý những lỗi có thể làm trên máy; không flash, đo phần cứng, merge hoặc cập nhật Jira. Roadmap và ledger máy đọc: `docs/roadmaps/pr4-software-fixes.roadmap.json` và `.state.md`.

## 1. Tách sensor task và giữ log ACC

- **Vấn đề:** nhánh near-hold thoát trước đoạn in ACC; `main.cpp` của PR vượt 400 dòng và dài hơn bản main.
- **Thực hiện:** tách sensor task và trạng thái riêng sang `sensor_task.cpp`; giữ nguồn `SENSOR_ESPNOW_SLOT` tại `main.cpp`. Trong env accuracy ghi ACC cho từng mẫu nhánh HOLD/exit và cập nhật nhận diện từng có echo trước khi thoát nhánh.
- **Kiểm tra:** native, pytest accuracy/voice, build `yolo_uno`, `yolo_uno_accuracy` và CoreIoT; rà dòng và guard. **Giới hạn:** chưa có test runtime giả lập toàn bộ sensor task hoặc xác nhận serial trên thiết bị.
- **Commit:** `4f89a55`.

## 2. Ghi phím Linux

- **Vấn đề:** terminal canonical giữ phím `e/d/x` tới Enter.
- **Thực hiện:** sử dụng cbreak trên Unix khi đọc phím, khôi phục trạng thái terminal ở `finally`, giữ Windows và non-TTY; kiểm bằng pseudo-terminal và trường hợp exception.
- **Kiểm tra:** `python3.12 -m pytest tools/fieldtest -q`.
- **Commit:** `5c00f2b`.

## 3. Phân tích vùng phủ và báo nhầm

- **Vấn đề:** mẫu phần A có mục tiêu tĩnh không có e/x bị coi là cảnh trống.
- **Thực hiện:** loại phần A khỏi nền báo nhầm, vẫn phân tích vùng phủ; test các phần A và C trong cùng dataset. Định nghĩa còn lại giữ như ticket.
- **Kiểm tra:** pytest fieldtest, kiểm tra mốc thời gian và các trường hợp chưa đủ dữ liệu khi dùng thật.
- **Commit:** `5bdf9d1`.

## 4. Cấu hình âm thanh và probe

- **Vấn đề:** bản mặc định chọn voice chưa nghiệm thu và alertprobe thiếu sự kiện còi; `buz` là giá trị suy ra.
- **Thực hiện:** các env thường và probe dùng còi; voice opt-in `yolo_uno_voice`. Giữ tên trường `buz` để tương thích và ghi rõ trong tài liệu đó là mức dự kiến, không phải trạng thái chân còi/âm thanh thật.
- **Kiểm tra:** build bốn env `yolo_uno`, `yolo_uno_voice`, `yolo_uno_alertprobe`, `yolo_uno_fieldlog`; kiểm chuỗi ELF. Không có nghĩa đã nghe được âm thanh hoặc đo độ trễ vật lý.
- **Commit:** `7804c6a`.

## 5. Tự động hoá CI

- **Vấn đề:** CI chưa chạy test fieldtest/latency và chưa build các env đo/voice.
- **Thực hiện:** mở rộng workflow để chạy pytest và build các env mới. Kiểm lệnh tương đương trên máy; CI GitHub cần được chạy sau khi có push được yêu cầu.
- **Commit:** `979e87f`.

## 6. Kiểm tra cuối và bàn giao

- Chạy guard, native, pytest và build phù hợp; ghi kết quả trong `docs/logs/PR4_SOFTWARE_FIXES_LOG.md`.
- Xác định còn thiếu: chạy CI thật, test tích hợp ACC và xác minh board/cloud/thực địa theo yêu cầu sau. X3 của near-hold cần số đo DMXT-79 và quyết định GVHD; không tự kết luận nghiệm thu.
- Đối chiếu diff, secret scan và chỉ commit các file theo phạm vi. Không tự push hay merge.
