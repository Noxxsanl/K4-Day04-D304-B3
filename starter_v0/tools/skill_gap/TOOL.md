---
name: skill_gap
track: team_new
kind: local_deterministic
provider: none (role map trong data/roadmap_catalog.json)
requires_env: []
inputs: [target_role, current_level, known_skills]
outputs: [missing_skills, next_skills, skills_have, coverage, known_role, supported_roles]
side_effect: false
---
# skill_gap

So kỹ năng người dùng đã có với kỹ năng mà vai trò mục tiêu đòi hỏi.

## Vì sao cần tool này

Không có tool này, agent tự nghĩ ra danh sách kỹ năng — mỗi lần chạy một kiểu, và không cách
nào kiểm chứng. `skill_gap` neo bước đó vào một role map cố định, nên lộ trình luôn bắt đầu từ
cùng một tập kỹ năng cho cùng một vai trò, và eval của nhóm chấm được.

## Hợp đồng

| Arg | Mặc định | Ý nghĩa |
|---|---|---|
| `target_role` | `""` | Một trong `ml_engineer`, `data_analyst`, `genai_engineer`, `ai_researcher`, `ai_product_manager`. |
| `current_level` | `beginner` | Quyết định kỹ năng nào đánh dấu `reachable_now`. |
| `known_skills` | `""` | Chuỗi phân tách bằng dấu phẩy, ví dụ `"python, sql"`. Được chuẩn hóa bỏ dấu và đổi khoảng trắng thành `_`. |

`missing_skills` sắp theo level rồi theo `weight` giảm dần — thứ nền tảng và quan trọng lên đầu.
`next_skills` là tối đa 3 kỹ năng học được ngay ở trình độ hiện tại, dùng làm đầu vào cho `courses`.

## Vai trò không có trong catalog

Tool **không đoán**. Nó trả `known_role: false` kèm `supported_roles` và `error: None` —
đây là kết quả hợp lệ, không phải lỗi. Agent phải gọi `clarify` để người dùng chọn lại,
không được tự map sang vai trò gần giống.

## Khi nào dùng / không dùng

- **Dùng** sau khi `profile_gate` báo `is_complete`, trước khi tra `courses`.
- **Không dùng** khi người dùng chỉ hỏi một khóa học cụ thể, hoặc chưa nêu vai trò mục tiêu.

## Quicktest

```bash
python -c "from pathlib import Path; from env_loader import load_lab_env; load_lab_env(Path.cwd()); from tools import TOOL_FUNCTIONS as T; r=T['skill_gap'](target_role='ml_engineer', current_level='beginner', known_skills='python'); print({'error':r.get('error'), 'coverage':r.get('coverage'), 'next':r.get('next_skills')})"
```

PASS khi `error` là `None`, `coverage > 0` và `next_skills` không rỗng.
