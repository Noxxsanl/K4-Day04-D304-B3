---
name: courses
track: bonus
kind: local_knowledge
provider: none (catalog JSON cục bộ)
requires_env: []
inputs: [topic, level, language, budget_level, max_results]
outputs: [items, total_matched, filters_applied, relaxed_filters, disclaimer]
side_effect: false
---
# courses

Tra **catalog tài nguyên học AI cục bộ** (`catalog.json`) theo chủ đề, trình độ,
ngôn ngữ và khả năng chi trả. Deterministic: cùng input luôn ra cùng output,
không gọi mạng, không tốn quota.

## Khi nào dùng

- Cần gợi ý khóa học/tài liệu cho một giai đoạn trong lộ trình, sau khi
  `profile_gate` báo `is_complete=true`.
- Muốn kết quả ổn định để demo hoặc để làm eval case.

## Khi nào KHÔNG dùng

- Cần thông tin **mới** ("khóa nào đang hot tuần này", học phí hiện tại) → dùng `lookup`.
- Người dùng đưa sẵn một URL cụ thể → dùng `fetch`.

## Dữ liệu

> **Đây là DỮ LIỆU DEMO.** Tên và link là tài nguyên công khai có thật, nhưng
> `hours` và `price_type` là ước lượng nhóm nhập tay cho lab, chưa đối chiếu trang gốc.
> Mọi item trả về đều mang `is_demo_data: true` và output có trường `disclaimer`.
> Khi trình bày cho người dùng, phải nói rõ đây là catalog nội bộ và cần kiểm tra lại
> học phí/thời lượng trên trang chính thức.

`topics` hiện có: `python`, `math`, `ml`, `deep_learning`, `nlp`, `cv`, `mlops`,
`data_analysis`, `genai`.

## Input

| Arg | Kiểu | Ghi chú |
|---|---|---|
| `topic` | string | Nhận tiếng Việt tự nhiên: "học máy", "thị giác máy tính", "toán" → tự map về topic key. Bỏ trống = không lọc. |
| `level` | string | `beginner` / `intermediate` / `advanced`, hoặc "mới bắt đầu", "nâng cao". |
| `language` | string | `vi` / `en` / `any` (mặc định `any`). |
| `budget_level` | string | `free` / `paid` / `any` (mặc định `any`). |
| `max_results` | integer | 1–20, mặc định 5. |

Kết quả sắp theo `level` rồi `hours` tăng dần.

## Hành vi khi không có kết quả

Nếu bộ lọc quá chặt và không khớp gì, tool **nới các ràng buộc mềm**
(`language`, `budget_level`) rồi ghi tên chúng vào `relaxed_filters`.
Tool **không bao giờ tự sinh khóa học mới**. Vẫn rỗng thì `items: []` +
`message` giải thích — agent phải nói thật là catalog không có, không được bịa.

## Output

```json
{"tool": "courses", "error": null, "item_count": 2, "total_matched": 5,
 "filters_applied": {"topic": "ml", "level": "beginner", "language": null, "budget_level": "free"},
 "relaxed_filters": [], "disclaimer": "DỮ LIỆU DEMO...",
 "items": [{"id": "google-ml-crash-course", "title": "...", "url": "...",
            "hours": 20, "price_type": "free", "is_demo_data": true}]}
```

Lỗi trả về như dữ liệu (`{"tool", "error", "message"}`), không raise.

## Quicktest

```bash
python scripts/quicktest_new_tools.py --only courses
```
