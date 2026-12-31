# Phụ lục Jira DMXT — phần 2

Tiếp theo [phần 1](DMXT_JIRA_CHI_TIET.md); ảnh chụp ngày 31/12/2026.

## [DMXT-71](https://kcnumt.atlassian.net/browse/DMXT-71) — [SAS 2027] Bản thảo đầy đủ sau phản biện (nộp trước 20/01/2027)

Ưu tiên Jira: Medium.

Hiện trạng: Abstract EDAS #1571367006 đã được nhận; bản thảo đầy đủ sẽ được phản biện lại. Theo sensorapps.org (đọc ngày 31/12/2026): hạn nộp bản sửa 20/01/2027, bản cuối và đăng ký tác giả 01/02/2027; xác nhận lại trên EDAS ở DMXT-78. Tối đa 6 trang gồm tài liệu tham khảo, mẫu IEEE conference khổ A4; bản cuối mới cần PDF eXpress; trang hướng dẫn tác giả yêu cầu nêu việc dùng văn bản do AI tạo trong phần Acknowledgements.
Năm nhận xét phải trả lời, mỗi nhận xét ứng với một chỗ trong bài:
R1.1: thử trên bàn chỉ dùng 1 đến 2 cảm biến; cần đủ 6 cảm biến trên xe đứng yên với mục tiêu di chuyển, báo vùng phủ, bỏ sót, báo nhầm. Trong bài: mục đánh giá trên xe đứng yên, gồm sơ đồ 6 cảm biến theo vị trí lắp thật, hình vùng phủ, bảng phát hiện, bỏ sót, báo nhầm. Số liệu: DMXT-84, DMXT-85, DMXT-86, DMXT-76.
R1.2: 106 ms (p95) kết thúc ở lúc nhận gói; cần đo từ lúc vật vào vùng đến còi và đến màn hình, gồm trễ bộ lọc. Trong bài: mục độ trễ cảnh báo, định nghĩa t0 là lúc vật vào vùng, bảng ngân sách độ trễ đến còi và đến màn hình. Số liệu: DMXT-81, DMXT-82, DMXT-83.
R1.3: vật vào vùng mù thì còi tắt; cần kiểm chứng giữ DANGER trên phần cứng, kể cả lúc nhả. Trong bài: mục hành vi vùng gần, quy tắc giữ đúng như firmware, kết quả giữ và nhả, nêu rõ trường hợp không phân định được. Số liệu: DMXT-79, DMXT-80, DMXT-74.
R2.1: abstract quá mô tả; cần ngắn gọn, nêu kết quả chính. Trong bài: abstract viết lại.
R2.2: làm rõ báo nhầm được xử lý và sửa thế nào. Trong bài: tiểu mục xử lý báo nhầm với bảng F4. Số liệu: DMXT-87.
Hoàn thành khi:
PDF không quá 6 trang, đúng mẫu, đã nộp EDAS (kèm ảnh xác nhận); GVHD duyệt bản nộp.
Abstract mới không quá 200 từ (kiểm tra giới hạn của mẫu): 1 câu vấn đề, 1 câu phương pháp, 3 đến 4 câu kết quả có số (p95 đến còi và đến màn hình; tỷ lệ phát hiện và số báo nhầm mỗi giờ trên xe; kết quả giữ DANGER), 1 câu giới hạn. Bỏ phần mô tả cấu hình.
Có bảng trả lời phản biện tại docs/paper/sas2027/response_to_reviewers.md, 5 dòng: nhận xét, đã làm gì, mục, hình hoặc bảng nào.
Mỗi con số trong bài có một dòng trong docs/paper/sas2027/provenance.md: số, file dữ liệu, lệnh tạo ra, commit firmware.
Con số 106 ms chỉ còn là một đoạn trong bảng ngân sách (tuổi mẫu và radio), không phải độ trễ cảnh báo. Không trộn số V1; số của firmware trước và sau khi sửa ghi nhãn rõ.
Bài mô tả đúng nhánh cảnh báo đang dùng (còi hay giọng nói, xem DMXT-70). Nếu là còi: DANGER từ 30 cm trở xuống kêu liên tục; CAUTION từ 100 cm trở xuống bíp 120 ms mỗi 1 s.
Có ảnh bàn thử và hình bố trí cảm biến nhìn từ trên (DMXT-75).
Số liệu bổ sung đã biết từ lúc nộp: soak từ 48 h (DMXT-72), đo lại độ chính xác có thước laser và nhiệt kế (DMXT-73).
Tỷ lệ WHO ở phần Giới thiệu khớp nguồn (bản 15/10 còn lệch: theo WHO, 30 % là người trong ô tô, không phải xe 2 đến 3 bánh).
Đã rà câu dịch còn gượng và thống nhất chính tả Mỹ hoặc Anh.
Thứ tự tác giả, tên từng tác giả và tên GVHD trên EDAS khớp với PDF.
Mục Limitations nêu: xe đứng yên, một xe, một địa điểm, thời tiết khô, giới hạn của siêu âm ở vùng gần.
Mốc đề xuất:
10/01: khung bài, phần phương pháp, các kết quả đã có (độ chính xác, soak, radio).
16/01: bản đầy đủ gửi GVHD.
18/01: sửa xong theo góp ý.
19/01: nộp EDAS, dự phòng 1 ngày trước hạn.
Ghi chú: Tiêu đề bài hiện kết thúc bằng Latency Budget and Bench Validation; khi có kết quả trên xe, GVHD quyết định có đổi tiêu đề không, tuỳ EDAS cho phép. Soak tốn nhiều ngày nên chạy trước. Mô tả cũ của issue này (hạn 20/12/2026) nằm trong lịch sử. Spec gốc của cả đợt: docs/logs/JIRA_ISSUE_DRAFTS_SAS2027.md trong repo.

## [DMXT-70](https://kcnumt.atlassian.net/browse/DMXT-70) — [T3.3] Cảnh báo giọng nói tiếng Việt theo vị trí, thay còi bíp

Ưu tiên Jira: Medium.

Hiện trạng: Kế hoạch 8 bước đã có trong docs/handoff/ANTIGRAVITY_VOICE_ALERT_HANDOFF.md và docs/roadmaps/voice-alert.roadmap.json (03/10): 12 clip ghi sẵn (6 vị trí × CAUTION/DANGER), phát qua I2S trên sensor-node, bật bằng cờ USE_VOICE_ALERT, giữ buzzer.cpp làm dự phòng. Nhóm đang làm, nhưng đến 11/11 trên GitHub cả 8 bước vẫn TODO (lần đẩy gần nhất 11/10). Chưa có loa và mạch khuếch đại; giọng đang là âm hiệu placeholder.
Hoàn thành khi:
Bước 1–7 nằm trên một nhánh và vào main qua PR, CI xanh.
12 clip giọng tiếng Việt thật thay placeholder; python3 tools/voice/gen_voice_clips.py --check thoát 0.
Đã mua và đấu MAX98357A + loa ≥ 5 W + bộ hạ áp 24 V → 5 V; chân I2S đã đối chiếu danh sách GPIO cấm.
Bước 8 có kết quả thật trong docs/TEST_PROTOCOL.md (mục "Cảnh báo giọng nói"): xướng đúng phía cho 6 vị trí × 2 mức, Mute từ màn hình dừng ngay, cảm biến rút dây không bị xướng, DANGER ngắt CAUTION, không xướng dồn dập quanh mốc 100 cm.
Đo thời gian từ lúc cảm biến phát hiện đến khi phát mẫu âm thanh đầu tiên.
Ghi chú: Bài SAS 2027 nói về độ trễ cảnh báo cục bộ và hiện mô tả còi bíp. Clip dài tới 1,5 s nên truyền nghĩa chậm hơn tiếng bíp; GVHD chốt bản sửa 20/12 mô tả còi hay giọng nói. Mức nghe tại tai tài xế đo trong buổi thử xe tải. Tiếp nối DMXT-45 (mạch khuếch đại còi).


## [DMXT-69](https://kcnumt.atlassian.net/browse/DMXT-69) — [T4.1d] Người dùng tự tạo hồ sơ mới (để dành giai đoạn sau)

Ưu tiên Jira: Medium.

Không có mô tả trong phản hồi Jira.

## [DMXT-68](https://kcnumt.atlassian.net/browse/DMXT-68) — [T4.1c] Chỉnh tay từng cảm biến, ghi đè hồ sơ

Ưu tiên Jira: Medium.

Không có mô tả trong phản hồi Jira.

## [DMXT-67](https://kcnumt.atlassian.net/browse/DMXT-67) — [T4.1b] Thêm 2 hồ sơ, màn hình chọn hồ sơ, lưu vào NVS

Ưu tiên Jira: Medium.

Không có mô tả trong phản hồi Jira.

## [DMXT-65](https://kcnumt.atlassian.net/browse/DMXT-65) — Chuyển các tài liệu V1 còn dùng sang V2 (ADR, changelog, data schema, API guide, prototype)

Ưu tiên Jira: Low.

V1 có 4 ADR, CHANGELOG.md, DATA_SCHEMA.md, API_GUIDE.md, README cho từng firmware, 2 prototype cảm biến, tool vẽ đồ thị và PDF báo cáo. Chọn phần còn dùng để chuyển sang V2, hoặc giữ link đến repo V1 đã archive.

## [DMXT-64](https://kcnumt.atlassian.net/browse/DMXT-64) — [B7b] Bật bảo vệ nhánh main: bắt buộc PR và CI xanh

Ưu tiên Jira: Medium.

Cần quyền admin, làm sau khi chuyển repo. Hiện phần lớn commit được đẩy thẳng lên main; mới có 1 PR được merge.

## [DMXT-63](https://kcnumt.atlassian.net/browse/DMXT-63) — Archive hoặc chuyển private repo V1 (sau khi đã đổi credential)

Ưu tiên Jira: Medium.

Cần chủ repo (YdtTran) thực hiện; tài khoản giảng viên chỉ có quyền đọc.
Xử lý PR #1 còn mở trước khi archive.
Chuyển private không xoá được những gì đã lộ; đổi credential mới là cách xử lý chính.

## [DMXT-62](https://kcnumt.atlassian.net/browse/DMXT-62) — Chuyển repo UMT-TBS-official sang GitHub organization của nhóm

Ưu tiên Jira: High.

Repo đang nằm trên tài khoản cá nhân NguyenPhan161206 (56/62 commit); giảng viên chỉ có quyền đọc. Nếu tài khoản này rời đi, nhóm mất repo, release và secrets CI.
Chủ repo thực hiện: Settings → Danger Zone → Transfer ownership. GitHub tự chuyển hướng URL cũ nên các bản clone hiện tại vẫn dùng được.
Sau khi chuyển: cấp quyền admin cho giảng viên, kiểm tra lại secrets (Discord webhook).

## [DMXT-61](https://kcnumt.atlassian.net/browse/DMXT-61) — Gỡ mật khẩu hotspot Wi-Fi khỏi tài liệu roadmap V2 và đổi mật khẩu

Ưu tiên Jira: High.

docs/roadmaps/wifi-espnow-stability.state.md và docs/roadmaps/wifi-espnow-stability.roadmap.json ghi SSID + mật khẩu hotspot điện thoại dạng plaintext (commit 6326682, 08/09), trái quy tắc R1.
Gitleaks và scan_secrets.py không phát hiện được vì credential nằm trong văn bản tài liệu.
Việc cần làm: đổi mật khẩu hotspot (mật khẩu vẫn còn trong lịch sử git nên bắt buộc phải đổi); xoá khỏi 2 file trên; bổ sung pattern cho scan_secrets.py để bắt cặp SSID/mật khẩu trong tài liệu.

## [DMXT-59](https://kcnumt.atlassian.net/browse/DMXT-59) — [T5.9] Tỷ lệ báo nhầm / bỏ sót trên tập replay đã gán nhãn

Ưu tiên Jira: Medium.

Cần dữ liệu thật đã gán nhãn từ T1.4.

## [DMXT-56](https://kcnumt.atlassian.net/browse/DMXT-56) — [T5.6] Đo tầm thực tế, phản xạ mặt đường ở 3 độ cao và góc búp

Ưu tiên Jira: Medium.

Chưa đo. Mẫu biểu đo có trong docs/TEST_PROTOCOL.md.

## [DMXT-48](https://kcnumt.atlassian.net/browse/DMXT-48) — [T4.1] Hồ sơ xe (vehicle profile) cho nhiều loại xe tải

Ưu tiên Jira: Medium.

Chưa bắt đầu. Sidebar hiện chỉ có tab Collision/System. Phụ thuộc T3.2 (sơ đồ xe EX8). Chia thành 4 subtask T4.1a–d.

## [DMXT-47](https://kcnumt.atlassian.net/browse/DMXT-47) — [T3.5] Cân chỉnh độ trễ bộ lọc cho vật chuyển động

Ưu tiên Jira: Medium.

Bộ lọc vẫn được thiết kế cho bài toán đo mực nước (5 mẫu + 3 lần xác nhận ≈ 0,5–0,8 s). Cần dữ liệu thật từ T1.4 trước khi thay đổi.

## [DMXT-44](https://kcnumt.atlassian.net/browse/DMXT-44) — Nghiệm thu trên board: mất link, dữ liệu cũ và buzzer

Ưu tiên Jira: Medium.

Roadmap next-branch bước 7; cần 2 board + token thật.
Tắt sensor-node → màn hình báo mất link trong ≤ 3 s.
Slot cũ không giữ cảnh báo.
Buzzer kêu đúng ngưỡng DANGER/CAUTION.
Ghi log bằng chứng vào docs/logs/.

## [DMXT-39](https://kcnumt.atlassian.net/browse/DMXT-39) — [T1.4] Ghi và phát lại dữ liệu thật (record/replay)

Ưu tiên Jira: High.

Đã làm: tools/record_telemetry.py + tools/replay_telemetry.py (JSONL, kiểm tra schema V2, có recv_epoch_ms để đo độ trễ) (cea49c6).
Còn lại: ghi bộ dữ liệu thật đầu tiên từ board (cần flash yolo_uno_coreiot + token) và gán nhãn. Việc này đang chặn T3.5, T5.5 và T5.9.

## [DMXT-33](https://kcnumt.atlassian.net/browse/DMXT-33) — [T0.2] Chốt nhánh chính thức

Ưu tiên Jira: Medium.

Chờ số đo độ trễ đầu–cuối của T5.7 (ESP-NOW so với MQTT) rồi mới quyết định. Không vội.

## [DMXT-28](https://kcnumt.atlassian.net/browse/DMXT-28) — [B9b] Nghiệm thu CoreIoT đầu–cuối: dashboard warning_status + buzzer

Ưu tiên Jira: Medium.

Đã làm:
Tạo token CoreIoT MỚI (03/09). Sensor-node env yolo_uno_coreiot báo [NET] MQTT connected, device Active trên dashboard.
Còn lại:
Nghiệm thu warning_status trên dashboard và buzzer đầy đủ.
Sensor-node MQTT không giữ được kết nối khi chạy qua hotspot điện thoại (ghi nhận trong soak ESP-NOW 10/09): cần kiểm tra lại với mạng ổn định.
Nguồn: docs/PROGRESS.md (B0b/B9b).

## [DMXT-13](https://kcnumt.atlassian.net/browse/DMXT-13) — Tài liệu, báo cáo & bảo vệ

Ưu tiên Jira: Medium.

Phạm vi: tài liệu kỹ thuật (lắp đặt, test protocol, hướng dẫn), báo cáo LaTeX report/ và report-code/, chuẩn bị bảo vệ trước hội đồng.
Nguồn: docs/, report/, report-code/ trong repo UMT-TBS-official.
Ghi chú: báo cáo hiện chưa có số đo thật; cần số liệu từ epic Thực nghiệm & đánh giá hiệu năng.

## [DMXT-12](https://kcnumt.atlassian.net/browse/DMXT-12) — Thực nghiệm & đánh giá hiệu năng

Ưu tiên Jira: Medium.

Phạm vi: nghiệm thu trên board và đo hiệu năng: độ chính xác, tầm đo và góc búp, độ trễ đầu–cuối, soak 24–72 h, tỷ lệ báo nhầm/bỏ sót.
Nguồn: docs/TEST_PROTOCOL.md, docs/CHECKLIST.md (T5.5–T5.9). Số liệu đưa vào docs/PROGRESS.md và báo cáo.

## [DMXT-11](https://kcnumt.atlassian.net/browse/DMXT-11) — Kiểm thử, CI/CD & chất lượng code

Ưu tiên Jira: Medium.

Phạm vi: công cụ kiểm thử (giả lập MQTT theo kịch bản, host_sim LVGL + SDL, unit test, record/replay), CI/CD GitHub Actions, release firmware, dọn cấu hình gắn cứng.
Nguồn: docs/ARCHITECTURE_G1_TESTING.md, docs/roadmaps/next-branch.roadmap.json, .github/workflows/.

## [DMXT-10](https://kcnumt.atlassian.net/browse/DMXT-10) — Hồ sơ xe (tính mới của đề tài)

Ưu tiên Jira: Medium.

Phạm vi: hồ sơ xe (vehicle profile) để một hệ thống dùng được cho nhiều loại xe tải: sơ đồ xe EX8, bản đồ vị trí cảm biến một nguồn, chọn và lưu hồ sơ (NVS), chỉnh tay từng cảm biến.
Nguồn: docs/CHECKLIST.md (giai đoạn G4, dự kiến 11/11/2026–12/01/2027).

## [DMXT-9](https://kcnumt.atlassian.net/browse/DMXT-9) — Truyền thông ESP-NOW & IoT/Cloud (CoreIoT)

Ưu tiên Jira: Medium.

Phạm vi: link ESP-NOW sensor-node → màn hình (hợp đồng espnow_protocol.h, độ ổn định, phát hiện mất link), CoreIoT/MQTT và Rule-Chain, quản lý credential (token CoreIoT, mật khẩu Wi-Fi).
Nguồn: repo UMT-TBS-official, docs/PROGRESS.md, SECURITY.md, review ngày 21/09/2026.

## [DMXT-8](https://kcnumt.atlassian.net/browse/DMXT-8) — Firmware màn hình & giao diện cảnh báo

Ưu tiên Jira: Medium.

Phạm vi: firmware/waveshare-screen: màn hình Waveshare 7" (ESP-IDF, LVGL 9.1), giao diện cảnh báo, biểu tượng vật thể, nút chức năng và cấu hình build (PSRAM).
Nguồn: repo UMT-TBS-official, docs/CHECKLIST.md.

## [DMXT-7](https://kcnumt.atlassian.net/browse/DMXT-7) — Firmware sensor-node & còi cảnh báo

Ưu tiên Jira: Medium.

Phạm vi: firmware/sensor-node: đọc 6 cảm biến JSN-SR04T (Mode 0), bộ lọc khoảng cách, còi cảnh báo (buzzer, mạch khuếch đại 5 V) và ngưỡng cảnh báo dùng chung.
Nguồn: repo UMT-TBS-official, docs/CHECKLIST.md, docs/PROGRESS.md.

## [DMXT-5](https://kcnumt.atlassian.net/browse/DMXT-5) — Điều phối & quy trình (GVHD)

Ưu tiên Jira: Medium.

Phạm vi: việc điều phối chung của GVHD: tiếp quản V1 → V2, chuyển repo sang organization của nhóm, quy trình Git (bảo vệ nhánh main, chốt nhánh chính thức), theo dõi lỗi P0 và kiểm kê phần cứng.
Nguồn: docs/CHECKLIST.md (kế hoạch T0–T5, audit 08/09) và review repo ngày 21/09/2026.
