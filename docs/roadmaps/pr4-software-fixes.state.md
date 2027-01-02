# PR4 software fixes — ledger

Nguồn: PR #4 head `bef33a1`; thực hiện phần độc lập phần cứng.
Roadmap: `docs/roadmaps/pr4-software-fixes.roadmap.json`.

| Giai đoạn | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| 1 | Tách sensor task và giữ đủ ACC | DONE (build/native) | native 29/29; build yolo_uno + accuracy; pytest voice/accuracy 38 |
| 2 | Ghi phím Linux chính xác | TODO | — |
| 3 | Tách nền báo nhầm | TODO | — |
| 4 | Cấu hình còi và mốc probe | TODO | — |
| 5 | Tích hợp test vào CI | TODO | — |
| 6 | Tổng kiểm và báo cáo | TODO | — |

## Contract

Giữ wire slot, ngưỡng, health và hành vi; không flash hoặc tự thay trạng thái Jira.

## Deviations

Chưa có.
