---
name: profile_gate
track: team_new
kind: local_deterministic
provider: none
requires_env: []
inputs: [target_role, current_level, hours_per_week, horizon_months, interests]
outputs: [is_complete, missing_fields, next_question_topic, suggested_question, total_study_hours_available, warnings]
side_effect: false
---
# profile_gate

Cổng kiểm tra hồ sơ người học trước khi agent được phép dựng lộ trình.

## Vì sao cần tool này

Đề tài của nhóm là trợ lý tư vấn lộ trình AI. Lỗi nguy hiểm nhất của agent trong đề tài
này không phải là gọi sai tool tra cứu, mà là **dựng lộ trình khi chưa biết người dùng là ai** —
tự đoán trình độ, tự đoán quỹ thời gian, rồi trả về một lộ trình nghe hợp lý nhưng sai người.

`profile_gate` biến điều kiện "đủ dữ liệu" thành một phép kiểm tra deterministic thay vì
để model tự cảm nhận. Agent gọi tool này trước, và chỉ khi `is_complete = true` mới đi tiếp.

## Hợp đồng

Bốn trường bắt buộc, kiểm theo đúng thứ tự ưu tiên này:

1. `target_role` — vai trò muốn hướng tới
2. `current_level` — trình độ hiện tại (`beginner` / `intermediate` / `advanced`)
3. `hours_per_week` — số giờ học mỗi tuần
4. `horizon_months` — mốc thời gian, tính bằng tháng

`interests` là tùy chọn; thiếu thì tool chỉ cảnh báo, không chặn.

Khi thiếu, tool trả `missing_fields` (theo thứ tự ưu tiên) và `suggested_question` cho **đúng
một** trường đứng đầu. Agent dùng câu đó để gọi `clarify(response_type="text")` — mỗi lượt hỏi
một thứ, không dồn thành bảng khảo sát.

Khi đủ, tool trả thêm `total_study_hours_available = hours_per_week × horizon_months × 4.345`
để bước lập lịch biết ngân sách thời gian thật sự là bao nhiêu.

## Khi nào dùng / không dùng

- **Dùng** ngay khi người dùng hỏi về lộ trình, khóa học, hoặc "nên học gì tiếp theo".
- **Không dùng** cho câu hỏi khái niệm ("transformer là gì"), câu hỏi meta về agent, hay khi
  hồ sơ đã được xác nhận đủ ở lượt trước trong cùng hội thoại.

## Lỗi và giới hạn

Tool không gọi mạng nên không có lỗi network. `current_level` ngoài enum không làm tool fail —
nó vào `warnings` và được coi là `beginner`. Mọi exception bất ngờ trả về qua `err()` với
`error` là tên exception, không raise ra ngoài.

## Quicktest

```bash
python -c "from pathlib import Path; from env_loader import load_lab_env; load_lab_env(Path.cwd()); from tools import TOOL_FUNCTIONS as T; r=T['profile_gate'](target_role='ml_engineer', current_level='beginner'); print({'error':r.get('error'), 'is_complete':r.get('is_complete'), 'missing':r.get('missing_fields')})"
```

PASS khi `error` là `None`, `is_complete` là `False` và `missing_fields` bằng
`['hours_per_week', 'horizon_months']`.
