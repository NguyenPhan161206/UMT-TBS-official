# DMXT-61 — Rà soát bảo mật credential Wi-Fi trong tài liệu & kiểm thử `scan_secrets.py`

- **Ngày:** 2027-01-01
- **Issue:** DMXT-61 (P0 — Gỡ mật khẩu hotspot Wi-Fi khỏi tài liệu roadmap V2 và bổ sung kiểm tra trong `scan_secrets.py`)
- **Nhánh:** `khuong` (HEAD `1fd82b9`)

## 1. Mục tiêu
- Đối chiếu 2 file tài liệu được nêu trong DMXT-61 (`docs/roadmaps/wifi-espnow-stability.state.md` và `docs/roadmaps/wifi-espnow-stability.roadmap.json`) để chắc chắn không còn SSID/mật khẩu plaintext.
- Kiểm tra pattern phát hiện credential trong tài liệu của `tools/guard/scan_secrets.py` và bổ sung bộ unit test hồi quy.
- Chạy toàn bộ guard kiểm tra bảo mật & kiến trúc (R1, R3, R11).

## 2. Kết quả đối chiếu hiện trạng
- `docs/roadmaps/wifi-espnow-stability.state.md`: đã được thay bằng placeholder `<WIFI_SSID>/<WIFI_PASSWORD>` từ trước; không còn mật khẩu plaintext.
- `docs/roadmaps/wifi-espnow-stability.roadmap.json`: đã sạch, chỉ tham chiếu `config/keys.json` (gitignored); không còn mật khẩu plaintext.
- `tools/guard/scan_secrets.py`: đã có sẵn 2 pattern `doc-pass-phrase` và `doc-wifi-slash-pair`, nhưng chưa có unit test hồi quy riêng cho 2 pattern này.

## 3. File đã tạo / sửa
- Tạo `tools/guard/test_scan_secrets_docs.py` (76 dòng, đạt R7 ≤ 400 dòng): kiểm thử phát hiện `doc-wifi-slash-pair`, `doc-pass-phrase`, bỏ qua placeholder `<WIFI_SSID>/<WIFI_PASSWORD>`, và xác nhận 2 file `wifi-espnow-stability.*` sạch.
- Tạo log này: `docs/logs/SECURITY_DMXT61_AUDIT_LOG.md`.

## 4. Lệnh & kết quả kiểm chứng
- `C:\msys64\ucrt64\bin\python.exe tools/guard/test_scan_secrets_docs.py` → `TEST-SCAN-SECRETS-DOCS OK (4 passed)`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/scan_secrets.py` → `SECRET-SCAN OK: no secret patterns found.`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/scan_secrets.py --path tools/guard/test_scan_secrets_docs.py` → `SECRET-SCAN OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/scan_secrets.py --path docs/logs/SECURITY_DMXT61_AUDIT_LOG.md` → `SECRET-SCAN OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/arch_guard.py` → `[arch-guard] ARCH-GUARD OK`
- `C:\msys64\ucrt64\bin\python.exe tools/guard/check_rulechain_thresholds.py` → `CHECK-RULECHAIN OK`

## 5. Phần còn lại cần chủ tài khoản / thiết bị xác nhận (không tự đóng DMXT-61)
- Do mật khẩu hotspot cũ từng nằm trong lịch sử Git (commit `6326682`), **chủ thiết bị phát hotspot bắt buộc phải đổi mật khẩu hotspot thật** và cập nhật lại `config/keys.json` cục bộ (không commit).
- **Chủ tài khoản Jira** thu hồi API token Jira đã từng lộ trong chat và tạo token mới (theo `docs/plans/DMXT_KE_HOACH_UU_TIEN.md` mục P0).
- Chưa tự đổi trạng thái Jira hoặc `docs/roadmaps/dmxt-execution.state.md` cho tới khi chủ tài khoản xác nhận đã đổi mật khẩu/token thật.
