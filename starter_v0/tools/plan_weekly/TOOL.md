---
name: plan_weekly
track: team_new
kind: local_deterministic
provider: none
requires_env: []
inputs: [stages, hours_per_week, horizon_months, stage_hours]
outputs: [weeks, total_weeks, budget_hours, required_hours, feasible, warnings]
side_effect: false
---
# plan_weekly

Chia các giai đoạn học thành lịch theo tuần, và nói thẳng khi lộ trình không vừa quỹ thời gian.

## Vì sao cần tool này

Đây là chỗ agent hay hứa hão nhất: "6 tháng là bạn thành ML engineer" trong khi người dùng chỉ
có 5 giờ/tuần. `plan_weekly` làm phép tính đó một cách deterministic và trả `feasible` cùng
`warnings`, để agent buộc phải nói ra ràng buộc thay vì làm đẹp câu trả lời.

## Hợp đồng

| Arg | Mặc định | Ý nghĩa |
|---|---|---|
| `stages` | `[]` | Danh sách tên giai đoạn theo đúng thứ tự học. |
| `hours_per_week` | `0` | Lấy từ hồ sơ, không tự đặt. |
| `horizon_months` | `0` | Lấy từ hồ sơ, không tự đặt. |
| `stage_hours` | `null` | Thời lượng ước tính từng giai đoạn (thường lấy `hours` từ `courses`). Cùng độ dài với `stages` thì được dùng làm trọng số chia tuần. |

Số tuần tính theo `horizon_months × 4.345`. `budget_hours = hours_per_week × total_weeks`.
Khi có `stage_hours`, tool so tổng thời lượng yêu cầu với ngân sách và cảnh báo nếu vượt.

## Đầu vào thiếu

Thiếu `stages` → `error: "missing_stages"`. Thiếu hoặc bằng 0 ở `hours_per_week` /
`horizon_months` → `error: "missing_time_budget"`. Trong cả hai trường hợp tool **không đặt giá
trị mặc định thay người dùng**; agent phải quay lại `clarify`.

## Khi nào dùng / không dùng

- **Dùng** ở bước cuối, sau khi đã có giai đoạn từ `skill_gap` và thời lượng từ `courses`.
- **Không dùng** khi hồ sơ chưa đủ (`profile_gate` báo `is_complete: false`), hoặc khi người
  dùng chỉ hỏi nên học gì mà không hỏi lịch.

## Quicktest

```bash
python -c "from pathlib import Path; from env_loader import load_lab_env; load_lab_env(Path.cwd()); from tools import TOOL_FUNCTIONS as T; r=T['plan_weekly'](stages=['Nen tang','Classical ML','Deep learning'], hours_per_week=10, horizon_months=6); print({'error':r.get('error'), 'total_weeks':r.get('total_weeks'), 'n_weeks_block':len(r.get('weeks') or [])})"
```

PASS khi `error` là `None`, `total_weeks` bằng `26` và có đúng 3 khối giai đoạn.
