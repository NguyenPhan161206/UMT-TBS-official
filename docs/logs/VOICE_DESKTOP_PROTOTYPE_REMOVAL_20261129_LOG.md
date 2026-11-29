# Xóa prototype giọng nói desktop — 2026-11-29

## Mục tiêu và quyết định

Người dùng yêu cầu xóa `prototypes/` nếu không cần thiết. Đã xác nhận thư mục
chỉ chứa bản thử giọng nói chạy trên trình duyệt, không nằm trên đường build,
flash hoặc phát âm thanh MAX98357A của sensor-node.

- Đọc README/build/generate_audio của prototype, kiểm tra tham chiếu toàn repo,
  PlatformIO sensor-node và CI/release trước khi xóa.
- Không có dependency chạy/build từ firmware, tools hoặc CI vào prototype.
  Comment R5 trong main chỉ quy định nơi đặt demo; không phải dependency.
- Thư mục có 33 file gồm mã nguồn và output local, khoảng 1.9 MB; không có file
  tracked, symlink hoặc Git repository lồng bên trong.
- Giữ bản ghi roadmap lịch sử và kết quả cũ; đánh dấu ngừng sử dụng theo yêu cầu,
  không tự chuyển các bước chưa nghiệm thu thành hoàn tất.

## Thay đổi

- Xóa toàn bộ `prototypes/` bằng `rm -r -- prototypes`, đúng phạm vi được yêu cầu.
- `AGENTS.md`, `AGENTS.template.md`: bỏ mục tra cứu/lệnh chạy prototype desktop;
  thay bằng vị trí âm thanh firmware và lệnh test voice của sensor-node.
  Giữ ghi chú môi trường local và các sửa đổi có trước.
- `docs/roadmaps/voice-alert-prototype.md`: thêm thông báo hồ sơ lịch sử,
  các lệnh cũ không còn là workflow hiện hành.
- `docs/roadmaps/voice-alert-prototype.roadmap.json`: thêm trạng thái
  `retired_by_user`, ngày/lý do, giữ `previous_status` và lịch sử từng bước.
- Thêm log này. Không sửa firmware, audio, CI hoặc cấu hình build.

Các tham chiếu còn lại trong audit/log/roadmap cũ là lịch sử, không phải yêu cầu
khôi phục hoặc tiếp tục chạy prototype. Không xóa bằng chứng lịch sử đó.

## Xác minh

- Trước khi xóa, ghi SHA256 của 12 WAV firmware, PCM sinh, driver voice,
  shared thresholds và firmware.bin local vào
  `/tmp/umt-prototype-removal-firmware-hashes.json` (16 file).
- Sau khi xóa: xác nhận thư mục không còn, cả 16 hash không đổi, JSON roadmap
  parse được, mục hướng dẫn voice trong local/template khớp nhau: **PASS**.
- `python3.12 -m pytest tools/voice -q`: **29 passed** (1.19 s).
- `git diff --check`: **PASS**.
- `python3.12 tools/guard/scan_secrets.py`: **PASS**.
- Scanner riêng các tài liệu untracked thay đổi được chạy trước khi kết thúc.
- Không build/flash lại: không đổi source firmware hoặc dependency build.
  Không suy host tests thành bằng chứng loa thật hoạt động.

## Selfcheck và giới hạn

- Đã dùng `.agents/skills/selfcheck/SKILL.md`; không sửa contract/ngưỡng/pin,
  không thêm module/demo, không stage secret/binary, không commit/push.
- Giữ các thay đổi có trước ngoài phần tài liệu được cập nhật có chủ đích.
- Xóa prototype không nhằm sửa lỗi loa im lặng. Âm thanh firmware vẫn nằm ở
  `firmware/sensor-node/assets/voice/` và `src/voice_clips_gen.cpp` của sensor-node;
  trạng thái kiểm chứng phần cứng giữ nguyên.
