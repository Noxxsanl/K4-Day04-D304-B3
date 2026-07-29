---
name: skill_gap
track: bonus
kind: local_knowledge
provider: none (role catalog JSON cục bộ)
requires_env: []
inputs: [target_role, current_skills, learner_profile]
outputs: [role_id, missing_skills, covered_skills, coverage_ratio, focus_next, suggested_topics]
side_effect: false
---
# skill_gap

So khoảng cách giữa kỹ năng **hiện có** của người học và bộ kỹ năng của **vai trò mục tiêu**,
rồi xếp phần còn thiếu theo độ ưu tiên. Đây là bước quyết định *thứ tự học*, trước khi
`courses` chọn tài nguyên và `plan_weekly` rải lịch.

## Khi nào dùng

- Sau khi `profile_gate` báo đủ hồ sơ, để biết nên bắt đầu từ đâu.
- Khi người dùng đổi `target_role` và cần xem lộ trình đổi thế nào.

## Khi nào KHÔNG dùng

- Không dùng để đánh giá năng lực cá nhân người dùng. Tool chỉ so với danh sách kỹ năng
  của một vai trò; nó **không** kết luận người dùng giỏi hay dở, và không dự đoán khả năng
  có việc hay mức lương.
- Cần yêu cầu tuyển dụng thật, cập nhật → dùng `lookup` và trích nguồn.

## Vai trò có sẵn

`ml_engineer`, `data_analyst`, `ai_product`, `ai_researcher`, `mlops_engineer`.

Khớp bằng alias tiếng Việt/tiếng Anh ("kỹ sư machine learning", "phân tích dữ liệu",
"nghiên cứu", "mlops"...). Không khớp → trả `error: "UnknownRole"` kèm `available_roles`;
agent phải `clarify` chứ **không** được tự chọn vai trò thay người dùng.

## Dữ liệu

> **DỮ LIỆU DEMO.** Bộ kỹ năng theo vai trò do nhóm tổng hợp tay cho lab, không phải
> tiêu chuẩn tuyển dụng chính thức. Output luôn kèm `disclaimer`.

## Input

| Arg | Kiểu | Ghi chú |
|---|---|---|
| `target_role` | string | Vai trò mục tiêu. Bỏ trống thì lấy từ `learner_profile.target_role`. |
| `current_skills` | array/string | Danh sách kỹ năng; nhận cả `"python, sql"` hoặc chuỗi JSON array. |
| `learner_profile` | object/string | Lấy thêm tín hiệu từ `programming_background`, `math_background`, `current_level`, `domain_interest`. |

`current_level` được dùng để **suy ra** một số kỹ năng nền (`intermediate` → python + classical_ml).
Mỗi lần suy ra đều được ghi vào `notes` để agent xác nhận lại, không im lặng bỏ qua.

## Output

```json
{"tool": "skill_gap", "error": null, "role_id": "ml_engineer", "role_label": "ML Engineer",
 "coverage_ratio": 0.2727, "covered_skills": ["data_wrangling", "python", "sql"],
 "missing_skills": [{"skill": "classical_ml", "priority": 1, "priority_label": "must_have",
                     "topic": "ml", "why": "..."}],
 "focus_next": ["classical_ml", "model_evaluation", "portfolio_projects"],
 "suggested_topics": ["ml"], "unrecognized_input": [], "notes": []}
```

`priority`: `1 = must_have`, `2 = should_have`, `3 = nice_to_have`.
`suggested_topics` cắm thẳng được vào arg `topic` của `courses`.

Lỗi trả về như dữ liệu (`error`, `message`), không raise.

## Quicktest

```bash
python scripts/quicktest_new_tools.py --only skill_gap
```
