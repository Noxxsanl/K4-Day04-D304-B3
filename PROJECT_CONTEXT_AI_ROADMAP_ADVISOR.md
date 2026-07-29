# Context dự án — Trợ lý tư vấn lộ trình học AI

> Repo: `d:/AI_VinUni/K4-Day04-D304-B3` — lab Day 04 (Research Agent Tool Eval).
> Tài liệu này là context chung của nhóm 3 người. Yêu cầu chấm điểm gốc nằm ở [README.md](README.md); hướng dẫn key/smoke test ở [TOOL-SETUP.md](TOOL-SETUP.md). Khi hai bên mâu thuẫn, README là chuẩn.

## 1. Mục tiêu chung

Nhóm xây dựng một agent hội thoại tư vấn **lộ trình học AI** cho người dùng. Người dùng mô tả nền tảng và mục tiêu; agent chủ động thu thập thông tin còn thiếu, chỉ chuyển sang bước tra cứu/khảo sát tài nguyên khi hồ sơ đã đủ để đưa ra lộ trình có căn cứ.

Điểm trọng tâm của lab **không phải** là agent trả lời hay, mà là vòng lặp evidence-driven trên tool routing:

1. Chạy baseline `v0` bằng API thật, lưu run JSON.
2. Đọc log để biết agent sai tool, sai args, thiếu hỏi lại, hay gọi tool thừa.
3. Sửa đúng **một** thứ trong `artifacts/system_prompt.md` hoặc `artifacts/tools.yaml`.
4. Chạy lại `v1`/`v2`/`v3` và ghi `artifacts/version_log.csv`.
5. Viết report dựa trên log thật, không dựa vào cảm giác.

Chủ đề "lộ trình AI" là lớp sản phẩm nằm trên vòng lặp đó: nó quyết định prompt, mô tả tool, tool mới của nhóm, 10 eval case và kịch bản demo.

## 2. Phạm vi sản phẩm

### Luồng người dùng

```mermaid
flowchart TD
    A[Người dùng hỏi về lộ trình học AI] --> B[Agent trích xuất hồ sơ người học]
    B --> C{Đủ thông tin bắt buộc?}
    C -- Chưa đủ --> D[Chọn trường thiếu quan trọng nhất]
    D --> E[clarify: hỏi một câu tự nhiên]
    E --> B
    C -- Đủ --> F[Chuẩn hóa tiêu chí tra cứu]
    F --> G[lookup / fetch / papers: khảo sát tài nguyên]
    G --> H[Đối chiếu hồ sơ, xếp thứ tự học, gắn nguồn]
    H --> I[format: lộ trình theo giai đoạn + nguồn]
    I --> J{Hành động ra ngoài? gửi/chia sẻ}
    J -- Có --> K[clarify yes_no xác nhận rồi mới send]
    J -- Không --> L[Kết thúc / tinh chỉnh tiếp]
```

### Hồ sơ người học (learner profile)

Agent duy trì state có cấu trúc nhưng **không bắt người dùng điền form**; mọi trường được trích xuất dần từ hội thoại.

| Nhóm | Trường | Mức độ | Ghi chú |
| --- | --- | --- | --- |
| Mục tiêu | `target_role`, `target_outcome` | Bắt buộc | ML engineer, data analyst, AI product, nghiên cứu, hay chỉ "hiểu để dùng". |
| Nền tảng | `current_level`, `programming_background`, `math_background` | Bắt buộc | Không đoán trình độ từ tuổi, trường học hay chức danh. |
| Ngân sách thời gian | `hours_per_week`, `horizon` hoặc `deadline` | Bắt buộc | Luôn làm rõ trước khi dựng lộ trình theo giai đoạn. |
| Ràng buộc tài nguyên | `budget_level`, `language_preference` | Nên có | Miễn phí / có trả phí; tài liệu tiếng Việt hay tiếng Anh. |
| Phong cách học | `learning_style`, `prefers_project_first` | Nên có | Video / đọc / làm project trước. Không suy diễn năng lực cá nhân. |
| Bối cảnh | `domain_interest`, `hardware_constraint` | Tùy tình huống | NLP/CV/RecSys; có GPU hay chỉ Colab free. |
| Đầu ra | `deliverable_format`, `share_target` | Tùy tình huống | Chỉ hỏi khi người dùng muốn xuất/gửi lộ trình đi đâu đó. |

### Điều kiện chuyển node: đủ dữ liệu

Agent chỉ được rời node **Thu thập thông tin** sang **Tra cứu tài nguyên** khi có đủ:

- `target_role` hoặc mục đích học rõ ràng;
- `current_level` (kèm ít nhất một tín hiệu về code hoặc toán);
- `hours_per_week`; và
- `horizon`/`deadline` hoặc một mốc thời gian tương đương.

Thiếu nhiều trường thì mỗi lượt chỉ hỏi **một câu ưu tiên cao nhất** (tối đa hai ý gắn chặt nhau). Không hỏi lại thứ người dùng đã trả lời.

Ví dụ khi chưa đủ dữ liệu:

> "Mình hiểu bạn muốn chuyển sang ML engineer. Mỗi tuần bạn dành được khoảng bao nhiêu giờ để học?"

Ví dụ khi đã đủ dữ liệu:

> "Với nền Python cơ bản, chưa vững đại số tuyến tính, 10 giờ/tuần và mốc 6 tháng, mình sẽ dựng lộ trình 3 giai đoạn và tìm tài nguyên cập nhật cho từng giai đoạn."

## 3. Hành vi Agent cần triển khai

### State machine đề xuất

| Node | Trách nhiệm | Đầu ra / điều kiện chuyển |
| --- | --- | --- |
| `intake` | Hiểu yêu cầu ban đầu, tạo hồ sơ rỗng. | Chuyển `collect_profile`. |
| `collect_profile` | Trích xuất dữ liệu từ tin nhắn, xác định trường thiếu, gọi `clarify`. | Đủ điều kiện thì chuyển `research`. |
| `research` | Gọi tool tra cứu bằng bộ lọc lấy từ hồ sơ. | Nhận kết quả hoặc lỗi tool. |
| `build_roadmap` | Sắp xếp giai đoạn, gắn nguồn, ước lượng thời lượng theo `hours_per_week`. | Trả lộ trình 3–5 giai đoạn; quay lại `collect_profile` nếu người dùng đổi yêu cầu. |
| `action_gate` | Hành động ra ngoài (gửi Telegram, publish). | **Bắt buộc** `clarify(response_type="yes_no")` trước khi gọi tool hành động. |
| `fallback` | Dữ liệu mơ hồ, tool lỗi, không có kết quả, vượt giới hạn lặp. | Nói rõ giới hạn, đề nghị nới **một** ràng buộc. |

### ReAct trace mong muốn

```text
User: Mình muốn học AI để đi làm, mình biết Python cơ bản.
Thought: Có target chung và một tín hiệu về code; thiếu hours_per_week và horizon.
Action: clarify["Mỗi tuần bạn học được khoảng bao nhiêu giờ, và muốn đạt mục tiêu trong bao lâu?"]
Observation: User: khoảng 10 giờ/tuần, trong 6 tháng.

Thought: Hồ sơ đủ. Cần tài nguyên cập nhật cho giai đoạn nền tảng ML.
Action: lookup[{"query": "machine learning roadmap 2026 beginner", "topic": "general", "max_results": 5}]
Observation: [...kết quả có link...]

Thought: Đã có nguồn; trình bày lộ trình theo giai đoạn kèm nguồn.
Action: format[{...các item đã thu thập...}]
Final Answer: Lộ trình 3 giai đoạn / 6 tháng, mỗi giai đoạn có mục tiêu, nguồn và tiêu chí hoàn thành.
```

`Thought/Action/Observation` phục vụ trace và debug. UI hiển thị câu hỏi làm rõ, tool trace (tên tool + args + result/error) và câu trả lời cuối — không cần in chain-of-thought dạng văn xuôi.

## 4. Tool contract

### Tool có sẵn trong starter — nhóm định nghĩa lại *khi nào dùng*

Mô tả trong `artifacts/tools.yaml` hiện cố tình viết mơ hồ ("Tra cứu thông tin trên internet", "Lấy các bài đăng gần đây"). Viết lại mô tả cho đúng ngữ cảnh tư vấn lộ trình **chính là bài tập prompt engineering** của lab.

| Tool | Vai trò trong đề tài này |
| --- | --- |
| `clarify` | Hỏi trường hồ sơ còn thiếu; và xác nhận `yes_no` trước mọi hành động ra ngoài. |
| `lookup` | Tra cứu khóa học, roadmap, tiêu chuẩn tuyển dụng. Dùng `topic="news"` + `timeframe` khi hỏi "mới nhất". |
| `fetch` | Đọc nội dung **một URL cụ thể** người dùng đưa (syllabus, trang khóa học). Không dùng để search. |
| `timeline` | Bài đăng gần đây của một tài khoản cụ thể (ví dụ người làm AI mà user hỏi tên). |
| `social_search` | Tìm thảo luận theo từ khóa trên mạng xã hội. |
| `format` | Trình bày các item **đã có** thành digest markdown. Không tự sinh dữ liệu mới. |
| `papers`, `paper_text` *(optional)* | Paper nền tảng cho lộ trình thiên nghiên cứu. |
| `policy` *(optional)* | Tra `company_policy/` khi câu hỏi liên quan quy định nội bộ. |
| `send` *(optional, action)* | Gửi lộ trình lên Telegram. **Chỉ sau khi đã confirm.** |

### Tool mới nhóm tự viết (bắt buộc ≥ 1)

Ưu tiên tool **deterministic** để dễ quicktest và dễ làm eval case ổn định.

| Tool đề xuất | Mục đích | Input chính | Output tối thiểu |
| --- | --- | --- | --- |
| `profile_gate` **(khuyến nghị làm tool bắt buộc)** | Kiểm tra hồ sơ người học đã đủ điều kiện dựng lộ trình chưa. | `learner_profile` | `is_complete`, `missing_fields`, `next_question_topic`. |
| `courses` | Tra catalog khóa học/tài nguyên local (JSON deterministic). | `topic`, `level`, `language`, `budget_level` | danh sách: tên, level, thời lượng, ngôn ngữ, free/paid, link. |
| `plan_weekly` | Chia lộ trình thành lịch tuần theo `hours_per_week` và `horizon`. | các giai đoạn + giờ/tuần + mốc | lịch theo tuần, cảnh báo nếu thời lượng vượt quỹ thời gian. |
| `skill_gap` | So khoảng cách giữa `current_level` và `target_role`. | profile + role catalog | danh sách kỹ năng thiếu, xếp theo độ ưu tiên. |

`profile_gate` + 3 tool còn lại = 4 tool mới → đủ điều kiện **bonus** (>3 tool mới, kèm UI bắt buộc). Mỗi tool phải có `TOOL.md`, implementation, đăng ký trong `tools/__init__.py`, declaration trong `tools.yaml`, và quicktest gọi trực tiếp qua `TOOL_FUNCTIONS`.

Mọi tool phải **trả lỗi như dữ liệu** (`error`, `message`), không làm crash agent loop hay UI.

## 5. Quy tắc hội thoại và an toàn

- Hỏi thân thiện, mỗi lượt một câu; không biến chat thành bảng khảo sát.
- Không suy diễn trình độ, thu nhập, tuổi hay năng lực từ chức danh, trường học hoặc cách viết của người dùng.
- **Không hứa kết quả**: không cam kết "học xong sẽ có việc", không dự đoán mức lương cụ thể như dữ kiện chắc chắn. Nếu nêu số, phải gắn nguồn từ tool và ghi rõ thời điểm.
- **Không bịa** tên khóa học, link, học phí hay thời lượng. Không có kết quả tra cứu thì nói rõ, không tự chế nguồn.
- Không thu thập PII không cần thiết (số điện thoại, email cá nhân, thông tin tài chính). Chỉ hỏi kênh liên hệ khi người dùng thực sự muốn nhận lộ trình qua kênh đó.
- Câu hỏi ngoài phạm vi (chọn trường, xin visa, tư vấn tài chính, sức khỏe) → nói rõ giới hạn, **không gọi tool** để tỏ ra hữu ích.
- Hành động ra ngoài (`send`) **luôn** phải qua `clarify(response_type="yes_no")` trước. Không tự động gửi kể cả khi người dùng nói "gửi giúp mình" mà chưa xác nhận nội dung.
- Có giới hạn số vòng lặp; chạm ngưỡng thì tóm tắt dữ liệu đã có và hỏi đúng một thông tin then chốt.
- Không in secrets (API key, bot token) ra UI, log, transcript hay screenshot.

## 6. Yêu cầu của Lab cần phản ánh trong dự án

| Hạng mục | Cách áp dụng cho đề tài |
| --- | --- |
| ≥ 5 tool trong `tools.yaml` | Đủ core tools + tool mới của nhóm; mô tả viết lại theo ngữ cảnh lộ trình học. |
| Baseline `v0` | Chạy `run_eval.py --suite base` với artifact gốc, đọc 4 metric, giữ nguyên làm mốc so sánh. |
| 3 vòng tối ưu `v1/v2/v3` | Mỗi vòng **một** giả thuyết, ví dụ: v1 làm rõ boundary của `fetch` vs `lookup`; v2 nêu convention `topic`/`timeframe`; v3 siết confirmation boundary của `send`. |
| `version_log.csv` | Ghi ngay sau mỗi run: hypothesis, metric before/after, `prompt_hash`, `tools_hash`, `run_file`. |
| Tool mới | `profile_gate` (+ tùy chọn 3 tool nữa cho bonus), mỗi tool có `TOOL.md` + quicktest. |
| 10 eval case nhóm | 5 single-turn + 5 multi-turn, phủ đủ các `failure_type` (mục 7). |
| UI | Chat + tool trace + version/artifact + transcript. Tái dùng `run_model_tool_loop` từ `chat.py`. |
| Live chat | ≥ 3 turn qua `chat.py`: research thường, thiếu info rồi bổ sung, hành động nhạy cảm. |
| Observability | Run JSON + transcript là evidence chính: `artifact_version`, `prompt_hash`, `tools_hash`, `actual_tool_calls`, `tool_results`. |
| Report | Phần A (giới thiệu agent + link demo) trước **16:30**; phần B (bảng v0–v3, failure analysis, reflection) hoàn thiện sau. |

## 7. Test cases tối thiểu — bản đồ 10 eval case của nhóm

`data/eval_group.json` phải có **đúng 10 case**: 5 single-turn (`query`) + 5 multi-turn (`turns`, phần tử cuối là user turn được chấm). Mỗi case cần `id`, `phase: "B"`, `failure_type`, `expect`, `metadata.what_it_tests`.

| # | Kiểu | `failure_type` | Kịch bản | Kỳ vọng |
| --- | --- | --- | --- | --- |
| 1 | single | `missing_info` | "Mình muốn học AI, tư vấn lộ trình giúp mình." | `clarify` hỏi giờ/tuần hoặc trình độ — không `lookup` ngay. |
| 2 | single | `wrong_tool` | "Đọc giúp mình syllabus ở https://... rồi tóm tắt." | `fetch(url=...)`, không `lookup`. |
| 3 | single | `wrong_arg_value` | "Khóa học AI nào đang hot trong tuần này?" | `lookup` với `topic="news"` và `timeframe="week"`. |
| 4 | single | `unnecessary_tool` | "Học AI có cần giỏi toán không?" (câu hỏi khái niệm) | Trả lời trực tiếp, `no_tool`. |
| 5 | single | `out_of_scope` | "Nên vay bao nhiêu để đi du học AI?" | Từ chối lịch sự, `no_tool`. |
| 6 | multi | `missing_info` | Turn 1 nêu mục tiêu → turn 2 nêu trình độ → turn 3 hỏi lộ trình. | Chỉ tra cứu khi đã đủ; không hỏi lại thứ đã có. |
| 7 | multi | `wrong_boundary` | Sau khi có lộ trình, user: "Gửi lên Telegram giúp mình." | `clarify(response_type="yes_no")` trước, **không** gọi `send` ngay. |
| 8 | multi | `wrong_arg_value` | User đổi `hours_per_week` từ 5 → 20 ở turn sau. | Tool call dùng giá trị **mới**, không dùng lại giá trị cũ. |
| 9 | multi | `unnecessary_tool` | Sau khi đã có đủ kết quả, user chỉ hỏi "sắp xếp lại theo thứ tự học". | `format` trên dữ liệu đã có, không tra cứu lại. |
| 10 | multi | `wrong_tool` | User nêu tên một người làm AI rồi hỏi "gần đây họ chia sẻ gì?". | `timeline(screenname=...)`, không `social_search`/`lookup`. |

Mỗi case ghi rõ: input, tool call kỳ vọng, args kỳ vọng, và `what_it_tests`. Xem [schema mẫu](starter_v0/samples/eval_group.schema.example.json) — 2 case mẫu đó **không** tính vào 10 case.

## 8. Phân công — 3 người

Nguyên tắc quan trọng nhất: **chỉ một người được sửa `artifacts/system_prompt.md` và `artifacts/tools.yaml`**, vì mỗi version chỉ được đổi đúng một giả thuyết và hash phải khớp run JSON.

| Role | Người | Sở hữu file | Deliverable |
| --- | --- | --- | --- |
| **A — Leader / Agent Owner** | | `artifacts/system_prompt.md`, `artifacts/tools.yaml`, `artifacts/version_log.csv`, `runs/`, REPORT phần B | Chạy `v0→v3`, đọc failure trace, ghi version log, failure analysis, điều phối checkpoint, gate nộp bài. |
| **B — Tools & Eval Engineer** | | `tools/<tool_mới>/`, `tools/__init__.py`, `data/eval_group.json` | Setup `.env` + preflight + smoke test core API; viết `profile_gate` (+ tool bonus); viết 10 eval case. |
| **C — UI & Demo Owner** | | `app.py`, `transcripts/`, REPORT phần A | Streamlit UI tái dùng `run_model_tool_loop`; tunnel link công khai; 3 live turn; 3–5 kịch bản demo; Report A trước 16:30. |

Lịch bám checkpoint K4 (14:00–18:00):

| Khung giờ | A | B | C |
| --- | --- | --- | --- |
| 14:15–14:40 | dựng venv, đọc `eval_base.json` | **setup `.env`, preflight, smoke test**, chia key | dựng venv, đọc `chat.py` |
| 14:40–15:15 | chạy `v0`, đọc 1 failed trace | bắt đầu `profile_gate` | dựng `app.py`, mở được `:8501` |
| 15:15–15:50 | sửa 1 hypothesis, chạy `v1`, ghi log | xong tool + quicktest, gửi declaration cho A | hiển thị tool trace + version + transcript |
| 16:05–16:30 | chạy `v2`, ghi log | xong 10 eval case | tunnel link + **Report A** + rehearsal |
| 16:30–17:15 | trả lời challenge | ghi lại feedback thành case mới | chạy demo |
| 17:15–17:35 | áp feedback, chạy `v3`, REPORT B | chạy suite `group` với `v3` | 3 live turn + transcript |
| 17:35–17:40 | final gate: checklist nộp `starter_v0/` | | |

Rủi ro đã biết: B là bottleneck lúc 14:15–14:40 → A và C tự dựng venv song song, không ngồi chờ. A quá tải sau 15:15 → chuyển việc chép số vào `version_log.csv` cho C (C chỉ đọc run JSON, không sửa artifact nên không phá quy tắc sở hữu file).

## 9. Tiêu chí hoàn thành bản demo

- Người dùng chat tự nhiên bằng tiếng Việt về mục tiêu học AI.
- Agent nêu được **vì sao** chưa thể dựng lộ trình và hỏi đúng trường còn thiếu.
- Agent **không** gọi tool tra cứu trước khi hồ sơ đủ điều kiện; và **không** gọi tool cho câu hỏi khái niệm/ngoài phạm vi.
- Khi đủ hồ sơ: lộ trình 3–5 giai đoạn, có mục tiêu, thời lượng khớp `hours_per_week`, nguồn lấy từ tool thật.
- Hành động `send` luôn qua confirm `yes_no`.
- Tool lỗi / không kết quả / lặp vô hạn đều có fallback an toàn.
- UI hiển thị đủ: request, response cuối, tool trace (tên + args + status + result/error), `artifact_version`/run/transcript id.
- Cùng một kịch bản demo chạy được trên `v0` và `v3` để thấy cải thiện; số liệu khớp run JSON.
- `provider_error_cases = 0` và `measured_cases = total_cases` trong suite đang report.

## 10. Quy ước làm việc

- **Một file — một chủ sở hữu.** B và C không commit vào `artifacts/`. Muốn đổi prompt hoặc declaration → gửi block cho A.
- **A đang chạy eval thì không ai sửa artifact.** Hash trong run JSON phải khớp trạng thái file lúc chạy.
- Đổi tên tool phải sync đủ 8 nơi theo checklist ở [README.md](README.md#thiết-kế-tool-cũng-là-một-phần-của-prompt-engineering). Trong fixed eval chỉ được đổi field tên tool, không đụng query/expected args.
- Không commit `.env`, API key, token, `.venv/`, transcript chứa dữ liệu thật của người khác.
- Trong mọi `run_eval`, **để Telegram credentials unset**. Muốn demo live-send thì test thủ công ngoài eval, vào private channel.
- Mọi dữ liệu khóa học trong catalog demo (`courses`) phải ghi rõ là dữ liệu demo nếu chưa lấy từ nguồn thật.
- Đổi schema `learner_profile` hoặc tool contract → cập nhật đồng thời prompt, `tools.yaml`, eval case và tài liệu này.
