---
name: plan_weekly
track: bonus
kind: local_formatter
provider: none (deterministic, local)
requires_env: []
inputs: [stages, hours_per_week, horizon, start_week]
outputs: [weeks, stage_spans, weeks_needed, fits_horizon, overflow_weeks, warnings, suggestion]
side_effect: false
---
# plan_weekly

Chia các giai đoạn của lộ trình thành **lịch theo tuần** dựa trên quỹ giờ thật của
người học, và cảnh báo khi tổng thời lượng **vượt** mốc thời gian họ đưa ra.

Đây là bước biến "lộ trình 3 giai đoạn" thành "tuần 1 làm gì" — và là chỗ phát hiện
sớm lời hứa bất khả thi kiểu *"6 tháng thành ML engineer với 3h/tuần"*.

## Khi nào dùng

- Sau khi đã chốt các giai đoạn (từ `courses` / `lookup`) và đã biết
  `hours_per_week` + `horizon` từ hồ sơ.

## Khi nào KHÔNG dùng

- Chưa biết `hours_per_week` → gọi `clarify` trước; tool sẽ trả lỗi chứ không đoán.
- Chỉ cần trình bày danh sách item đã có thành markdown → dùng `format`.

## Input

| Arg | Kiểu | Ghi chú |
|---|---|---|
| `stages` | array | Mỗi phần tử `{name, est_hours, goal?}`. Nhận cả chuỗi JSON của array. Giai đoạn thiếu `est_hours` dương bị bỏ qua và ghi vào `invalid_stages`. |
| `hours_per_week` | number | Bắt buộc, > 0. Nhận `"10 giờ"` → `10`. > 40 thì vẫn dựng lịch nhưng thêm cảnh báo. |
| `horizon` | string/number | `"6 tháng"`, `"12 tuần"`, `"1 năm"`. Số trần được hiểu là **số tuần**. Bỏ trống thì không kiểm tra `fits_horizon`. |
| `start_week` | integer | Tuần bắt đầu đánh số, mặc định 1. |

Quy đổi: 1 tháng = 4.345 tuần, 1 năm = 52 tuần. Giới hạn 260 tuần.

## Thuật toán

Rải tuần tự, lấp đầy `hours_per_week` mỗi tuần; một tuần có thể chứa hai giai đoạn
nếu giai đoạn trước kết thúc giữa tuần. Không có randomness — cùng input ra cùng lịch.

## Output

```json
{"tool": "plan_weekly", "error": null, "total_hours": 130, "weeks_needed": 13,
 "last_week": 13, "horizon_weeks": 26, "fits_horizon": true, "overflow_weeks": 0,
 "stage_spans": [{"stage": "Nền tảng Python", "start_week": 1, "end_week": 2, "weeks": 2}],
 "weeks": [{"week": 1, "hours": 10, "blocks": [{"stage": "Nền tảng Python", "hours": 10}]}],
 "warnings": [], "suggestion": null}
```

Khi không kịp mốc: `fits_horizon=false`, `overflow_weeks>0`, và `suggestion` đề nghị
nới **đúng một** ràng buộc (tăng giờ/tuần, kéo dài mốc, hoặc bỏ giai đoạn cuối) —
khớp quy tắc fallback ở mục 5 của PROJECT_CONTEXT.

Lỗi trả về như dữ liệu (`error`, `message`), không raise.

## Quicktest

```bash
python scripts/quicktest_new_tools.py --only plan_weekly
```
