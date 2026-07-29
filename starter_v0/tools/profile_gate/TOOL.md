---
name: profile_gate
track: core
kind: local_knowledge
provider: none (deterministic, local)
requires_env: []
inputs: [learner_profile]
outputs: [is_complete, missing_fields, next_question_topic, suggested_question, invalid_fields, notes]
side_effect: false
---
# profile_gate

Kiểm tra hồ sơ người học (`learner_profile`) đã đủ điều kiện để dựng lộ trình chưa.
Tool **không** hỏi người dùng và **không** tra cứu gì — nó chỉ trả lời một câu:
*còn thiếu trường nào, và nên hỏi trường nào trước.*

## Khi nào dùng

- Trước **mọi** lần gọi `lookup` / `fetch` / `papers` để khảo sát tài nguyên học.
- Sau mỗi lượt người dùng bổ sung thông tin, để biết đã đủ chưa.

## Khi nào KHÔNG dùng

- Không dùng để hỏi người dùng — việc hỏi là của `clarify`.
  Luồng đúng: `profile_gate` → nếu `is_complete=false` thì `clarify(question=suggested_question)`.
- Không dùng cho câu hỏi khái niệm hoặc ngoài phạm vi.

## Điều kiện đủ (5 cổng bắt buộc)

| Cổng | Qua khi có ít nhất một trong | Ghi vào `missing_fields` |
|---|---|---|
| goal | `target_role`, `target_outcome` | `target_role` |
| level | `current_level` | `current_level` |
| background | `programming_background`, `math_background` | `programming_background` |
| time_budget | `hours_per_week` | `hours_per_week` |
| horizon | `horizon`, `deadline` | `horizon` |

`next_question_topic` = phần tử đầu tiên của `missing_fields`, tức trường ưu tiên hỏi trước.
Thứ tự ưu tiên cố định: goal → level → background → hours_per_week → horizon.

## Input

```json
{"learner_profile": {"target_role": "ML engineer", "current_level": "beginner",
                     "programming_background": "Python cơ bản", "hours_per_week": 10,
                     "horizon": "6 tháng"}}
```

- `learner_profile` nhận **object** hoặc **chuỗi JSON** của object đó.
- Trường ngoài schema bị bỏ qua và được ghi vào `notes`.
- Giá trị rỗng, `null`, hoặc "chưa biết" / "không rõ" / "n/a" đều tính là **chưa có**.
- `hours_per_week` chấp nhận `10`, `"10"`, `"10 giờ/tuần"`. Không parse được, hoặc ngoài
  khoảng 0–80, thì vào `invalid_fields` và vẫn tính là thiếu.

## Output

```json
{"tool": "profile_gate", "error": null, "is_complete": false,
 "missing_fields": ["hours_per_week", "horizon"],
 "next_question_topic": "hours_per_week",
 "suggested_question": "Mỗi tuần bạn dành được khoảng bao nhiêu giờ để học?",
 "provided_fields": ["current_level", "programming_background", "target_role"],
 "optional_missing": ["budget_level", "language_preference", "learning_style", "domain_interest"],
 "invalid_fields": [], "notes": []}
```

Lỗi trả về **như dữ liệu** (`{"tool", "error", "message"}`), không raise.

## Quicktest

```bash
python scripts/quicktest_new_tools.py --only profile_gate
```
