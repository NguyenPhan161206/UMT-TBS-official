# PR4 software fixes — ledger

Nguồn: PR #4 head `bef33a1`; thực hiện phần độc lập phần cứng.
Roadmap: `docs/roadmaps/pr4-software-fixes.roadmap.json`.

| Giai đoạn | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| 1 | Tách sensor task và giữ đủ ACC | DONE (build/native) | native 29/29; build yolo_uno + accuracy; pytest voice/accuracy 38 |
| 2 | Ghi phím Linux chính xác | DONE | pytest fieldtest 7 pass, pseudo-terminal |
| 3 | Tách nền báo nhầm | DONE | pytest fieldtest 8 pass |
| 4 | Cấu hình còi và mốc probe | DONE (build) | 4 env build, ELF isolation; pytest 37 |
| 5 | Tích hợp test vào CI | DONE (local) | pytest 81 pass; CI YAML chưa chạy trên GitHub |
| 6 | Tổng kiểm và báo cáo | TODO | — |

## Contract

Giữ wire slot, ngưỡng, health và hành vi; không flash hoặc tự thay trạng thái Jira.

## Deviations

Giai đoạn 1: `git diff --cached --check` phát hiện dòng trống cuối file sau khi stage, đã dọn ở giai đoạn 2; code giai đoạn 1 đã commit trước khi phát hiện lệnh kiểm bị bỏ qua do shell không dừng khi lỗi.
