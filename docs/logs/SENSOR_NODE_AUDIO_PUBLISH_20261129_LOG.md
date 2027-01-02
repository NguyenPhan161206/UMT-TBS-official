# Chuẩn bị commit và push hạng mục âm thanh — 2026-11-29

## Phạm vi được yêu cầu

Người dùng yêu cầu push sau khi sửa chân, kiểm tra hạ tầng loa và xóa prototype.
Nhánh hiện tại `khuong`, HEAD ban đầu `4ba9747`; remote duy nhất `origin`.
Truy vấn remote trước khi ghi commit xác nhận `refs/heads/khuong` vẫn ở
`06413b653d4e7392423f7fa539f97969383e6f02`, là ancestor của HEAD hiện tại.

- Đưa commit reliability `4ba9747` chưa push và commit follow-up lên cùng nhánh.
- Commit follow-up gồm thresholds/test pin WS=GPIO1, handoff/state, log
  wiring/flash/audit, hồ sơ ngừng prototype và log publish này.
- `prototypes/` chưa được track và không tồn tại ở HEAD/remote baseline;
  xóa local không tạo Git deletion. Lưu quyết định trong roadmap/log.
- Giữ local các thay đổi cấu hình có trước: OpenCode package/lock,
  AGENTS.template rewrite, `.codex/`, các log setup, ảnh và file `12.2.3`.
  Vì HEAD của AGENTS.template không có workflow prototype nên không cần đưa
  cả bản rewrite cấu hình có trước vào commit cleanup.
- Không commit credential, binary, build output hoặc local AGENTS.md.
  Không đổi nhánh, pull/rebase/stash, reset hoặc force push.

## Xác minh trước commit

- `python3.12 -m pytest tools/guard/test_guard.py tools/voice -q`:
  **59 passed** (2.08 s).
- `python3.12 tools/guard/scan_secrets.py`: **PASS**.
- Scanner riêng 8 tài liệu untracked liên quan: **PASS**.
- `python3.12 tools/guard/arch_guard.py`: **PASS**.
- `python3.12 tools/guard/check_rulechain_thresholds.py`: **PASS**.
- `python3.12 tools/guard/gen_credentials.py --check`: **PASS**;
  chỉ kiểm cấu hình local, không in credential hoặc kết nối cloud.
- `git diff --check`: PASS trước chuẩn bị commit; kiểm tiếp staged diff.
- Đã đọc selfcheck, kiểm file sửa firmware dưới 400 dòng; không đổi PCM,
  payload, thuật toán, dependency hoặc mốc nghiệm thu phần cứng.
- Native/build/flash ngày 2026-11-28 đã ghi ở log pinmap; phiên push không
  build/flash lại hoặc dùng test host làm bằng chứng loa nghe được.

## Cách xuất bản và hậu kiểm

Stage từng đường dẫn đã kiểm tra, đọc staged diff/name-status và kiểm secret
log này trước commit. Dùng conventional commit, sau đó:

```bash
git push origin HEAD:refs/heads/khuong
git ls-remote --heads origin khuong
git rev-parse HEAD
git status --short --branch
```

Chỉ báo push thành công sau khi remote ref bằng HEAD. Đây là log chuẩn bị và
phạm vi xuất bản; kết quả push/commit hash được xác nhận bằng Git ở cuối lượt,
không suy thành CI thành công hoặc nghiệm thu âm thanh thực tế.
