# PR4 — sửa các vấn đề phần mềm

Ngày: 2027-01-02. Base `bef33a1`. Công việc thực hiện trong worktree riêng; chưa nghiệm thu board.

## Kế hoạch

Xem `docs/roadmaps/pr4-software-fixes.roadmap.json` và `docs/roadmaps/pr4-software-fixes.state.md`. Mỗi giai đoạn có commit và ghi lại lệnh kiểm chứng.

## Giai đoạn 1

- Tách `sensor_task.cpp` khỏi `main.cpp` và bảo toàn `SENSOR_ESPNOW_SLOT` trong main; log ACC cho nhánh HOLD/exit và đánh dấu everEcho trước nhánh thoát. `main.cpp` 317 dòng, sensor task 295 dòng.
- `python3.12 -m pytest tools/voice tools/accuracy -q`: 38 pass; PlatformIO native: 29 pass; build `yolo_uno`, `yolo_uno_accuracy`: SUCCESS.
- Chưa kiểm chứng chuỗi ACC bằng board hoặc test tích hợp sensor task giả; build/unit không thay thế xác minh runtime.

## Giai đoạn 2

- Bật cbreak khi ghi mốc trên Unix và khôi phục terminal; đọc phím không đợi Enter. Pseudo-terminal kiểm một phím và phục hồi sau exception. `python3.12 -m pytest tools/fieldtest -q`: 7 pass.
- Dọn dòng trắng thừa cuối `sensor_task.cpp` phát hiện sau commit trước; chưa kiểm thiết bị.

## Giai đoạn 3

- Loại các mẫu vùng phủ tĩnh phần A khỏi nền tính báo nhầm; vẫn tính phần C và các đoạn ngoài khoảng bảo vệ. Có test A/C. `python3.12 -m pytest tools/fieldtest -q`: 8 pass. Chưa xác thực nhãn trên dữ liệu hiện trường.

## Giai đoạn 4

- Cấu hình mặc định và alertprobe dùng còi, voice chuyển sang env `yolo_uno_voice`; `buz` được ghi rõ là dự kiến, không phải âm thanh thật. Không đổi chân thiết bị.
- Build yolo_uno, yolo_uno_voice, yolo_uno_alertprobe, yolo_uno_fieldlog: SUCCESS; kiểm tra ELF cách ly voice/probe/log PASS; pytest fieldtest/voice: 37 pass. Chưa flash/đo chân/loa.

## Giai đoạn 5

- CI chạy thêm test fieldtest/latency và build các env voice, accuracy, alertprobe, fieldlog. Chạy lệnh pytest tương ứng local: 81 pass; arch_guard và check_rulechain PASS. Workflow chưa được chạy trên GitHub.
