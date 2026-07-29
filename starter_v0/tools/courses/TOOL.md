---
name: courses
track: team_new
kind: local_deterministic
provider: none (catalog demo trong data/roadmap_catalog.json)
requires_env: []
inputs: [topic, level, language, budget, max_results]
outputs: [items, item_count, total_matched, catalog_id, data_disclaimer]
side_effect: false
---
# courses

Tra cứu khóa học/tài nguyên học AI trong catalog demo cục bộ.

## Vì sao là tool riêng, không dùng `lookup`

`lookup` (Tavily) trả kết quả web thay đổi theo ngày, không có `level`, `hours` hay
`budget` ở dạng có cấu trúc — nghĩa là agent phải tự suy ra, và đó chính là chỗ nó bịa.
`courses` trả về dữ liệu đã chuẩn hóa, deterministic, nên:

- eval của nhóm ổn định giữa các lần chạy;
- `plan_weekly` có `hours` thật để tính lịch, không phải số agent tự nghĩ ra;
- mọi con số trong lộ trình đều truy được về một `id` trong catalog.

## Hợp đồng

| Arg | Mặc định | Ý nghĩa |
|---|---|---|
| `topic` | `""` | Chủ đề: `python`, `linear_algebra`, `rag`, `mlops`… Khớp cả `title` và `tags`. |
| `level` | `any` | `beginner` / `intermediate` / `advanced` / `any`. |
| `language` | `any` | `vi` / `en` / `any`. |
| `budget` | `any` | `free` / `paid` / `any`. |
| `max_results` | `5` | Kẹp trong khoảng 1–20. |

Khớp đúng `topic` được cộng điểm ưu tiên, sau đó sắp theo level rồi theo `hours` tăng dần —
tài nguyên ngắn, đúng trình độ lên trước.

## Khi nào dùng / không dùng

- **Dùng** khi người dùng hỏi học ở đâu, tài nguyên nào cho một kỹ năng cụ thể, hoặc sau khi
  `skill_gap` đã chỉ ra kỹ năng còn thiếu.
- **Không dùng** khi người dùng hỏi tin tức/xu hướng AI (đó là `lookup`), hoặc khi đã có link
  cụ thể muốn đọc (đó là `fetch`).

## Không có kết quả

Khi mọi ràng buộc lọc hết kết quả, tool trả `items: []` và `message` gợi ý nới **một** ràng buộc.
Agent phải nói lại giới hạn đó cho người dùng, **không được bịa khóa học ngoài catalog**.

## Dữ liệu

Catalog là **dữ liệu demo** biên soạn thủ công cho lab, không phải nguồn thương mại thời gian
thực. Trường `data_disclaimer` luôn được trả về; UI và report phải hiển thị nó khi trình bày giá
hoặc thời lượng. Một vài URL dùng domain `example-demo.local` để đánh dấu rõ mục demo.

## Quicktest

```bash
python -c "from pathlib import Path; from env_loader import load_lab_env; load_lab_env(Path.cwd()); from tools import TOOL_FUNCTIONS as T; r=T['courses'](topic='rag', max_results=3); items=r.get('items') or []; print({'error':r.get('error'), 'item_count':len(items), 'first':items[0]['title'] if items else None})"
```

PASS khi `error` là `None` và `item_count >= 1`.
