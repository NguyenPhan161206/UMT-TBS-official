# Kế hoạch chi tiết VA-P1: thử cảnh báo giọng nói

> Hồ sơ lịch sử — ngừng sử dụng ngày 2026-11-29 theo yêu cầu người dùng.
> Thư mục prototype desktop đã xóa vì không phải dependency của firmware SSN.
> Các lệnh, kết quả và trạng thái bên dưới mô tả bản thử trước khi xóa;
> không còn là workflow đang sử dụng và không chứng minh nghiệm thu loa thật.
> Chi tiết: `../logs/VOICE_DESKTOP_PROTOTYPE_REMOVAL_20261129_LOG.md`.

Ngày 2026-10-31. Mục tiêu: mô phỏng sáu cảm biến, nghe tiếng Việt trên máy tính, kiểm tra ưu tiên/Mute/nhắc lại trước khi mua phần cứng.

## Quyết định

Dùng HTML cục bộ với WAV nhúng. Tạo giọng bằng eSpeak NG có sẵn, không gọi TTS trực tuyến. Engine độc lập với thiết bị phát. Theo R5, demo nằm trong prototypes; theo R3, ngưỡng đọc từ shared header. Firmware hiện tại giữ nguyên. Bản HTML là snapshot cấu hình lúc build.

## Các bước

| ID | Công việc chi tiết | Đầu ra và điều kiện đạt | Trạng thái |
|---|---|---|---|
| VA01 | Đọc buzzer, shared state, thresholds; chốt mô phỏng sau lọc | Xác định thứ tự vị trí và ngưỡng từ source | Đã thực hiện |
| VA02 | Đọc config từ header, tạo hai mức × sáu vị trí | `serve.py`, `generate_audio.py`; đủ WAV có dữ liệu | Đã thực hiện |
| VA03 | Chọn mức/vị trí, ngắt câu cũ, cooldown, Mute | `engine.js`, unit test; 9 bài đạt | Đã thực hiện |
| VA04 | Giao diện khoảng cách/trạng thái, preset, chuỗi tự chạy, nhật ký | `index.html`, `style.css`, `app.js`; 6 bài adapter mô phỏng đạt | Đã viết; chờ QA trình duyệt |
| VA05 | HTML chứa sẵn WAV, không cần server | `build.py`, `standalone.html`; kiểm tra bundle/WAV/config | Đã tạo; kiểm tra cấu trúc đạt |
| VA06 | Hướng dẫn, lệnh tái tạo, ranh giới bằng chứng | README, QA, roadmap JSON | Đã thực hiện |
| VA07 | Nghe và quan sát trên máy thật | Thực hiện 12 bước README, ghi OS/browser/thiết bị/kết quả | Chưa xác minh |

Đường phụ thuộc: VA01 → VA02 → VA03 → VA04 → VA05 → VA06 → VA07. Không tạo agent phụ, không commit/push.

## Kiểm chứng

Từ repository:

```bash
python3 prototypes/voice-alert/build.py
node prototypes/voice-alert/tests/engine.test.js
node prototypes/voice-alert/tests/audio_adapter.test.js
python3 prototypes/voice-alert/tests/test_assets.py
```

Đã đạt 18 kiểm tra: 9 logic + 6 adapter mô phỏng + 3 cấu hình/WAV. Cần build trước asset/adapter test. Không dùng kết quả này để khẳng định người nghe đã nghe rõ hay đã đo latency.

## Giới hạn thực thi

- Đã tạo 12 WAV tiếng Việt và bản HTML chứa toàn bộ âm thanh.
- HTTP localhost bị sandbox chặn: `PermissionError: [Errno 1] Operation not permitted`. Đã bổ sung đường dùng HTML trực tiếp.
- Công cụ trình duyệt trả `apps: [], browsers: []`; chưa quan sát giao diện, chưa có screenshot hay nghe thử bằng trình duyệt thật.
- Node test runner subprocess có hành vi sandbox bất thường; đã chạy trực tiếp từng test bằng Node, có tên/kết quả từng bài.
- Không thay sửa đổi có sẵn trong `.opencode/package.json` và lockfile. Chưa nối USB/MQTT hay sửa firmware.

## Tiêu chí nghiệm thu

Theo bảng 12 bước trong README. Đặc biệt kiểm tra: không chồng tiếng; nguy hiểm ngắt chú ý; Mute/đặt lại dừng ngay; loại cảm biến lỗi; nhật ký xuất đúng. Chốt câu đọc và nhịp lặp sau nhận xét nghe thực tế.

## Giai đoạn sau (chưa triển khai)

1. Hoàn tất VA07, sửa phát âm/nội dung/nhịp lặp theo phản hồi.
2. Thêm cầu nối USB Serial, sau khi xác nhận định dạng log có đủ sáu trạng thái và timestamp.
3. Chọn DFPlayer/I2S, kiểm tra GPIO và nguồn theo board thật; viết adapter firmware riêng.
4. Đo từ sự kiện đến lúc bắt đầu âm thanh và thử khả năng nghe trong cabin. Kết quả mô phỏng không thay thế phép đo này.

## Tự rà soát repository

Không tìm thấy skill `selfcheck` hay `.opencode/docs/SELFCHECK.md` được hiến chương nhắc tới. Đã rà thủ công: không secret; không sửa shared contract; đọc ngưỡng từ shared; ánh xạ vật lý rõ; demo trong prototypes; không thêm module firmware; bỏ qua binary đầu ra trong Git; không commit; có lệnh kiểm chứng; ghi giới hạn runtime. Đây là rà thủ công, không phải đã gọi được skill còn thiếu.
