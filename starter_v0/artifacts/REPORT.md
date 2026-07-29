# Day 04 Lab v2 Report — Research Agent


## Team

- **Team:**    B3
- **Members:** Role A — Nguyễn Hoàng Đạt - 2A202601460· 
               Role B — Nguyễn Hoàng Đạt - 2A202601520
               Role C — Nguyễn Văn Phúc  - 2A202601350
- **Provider/model:** `openrouter` / `openai/gpt-4o-mini` (pin cố định cho toàn bộ v0→v5)
- **Artifact cuối:** `v5+p172b529eaac3+t5cf4f3055929`

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research agent có tool calling: tra cứu web và mạng xã hội, đọc nội dung một URL, tìm paper,
và tư vấn lộ trình học AI dựa trên hồ sơ người dùng. Agent hỏi lại khi thiếu thông tin thay vì
đoán, và xin xác nhận trước mọi hành động đăng ra ngoài.

**Link dùng thử:**

> URL: _(dán link `*.trycloudflare.com` vào đây trước showdown; chạy `cloudflared tunnel --url http://localhost:8501` sau khi `streamlit run app.py`)_
>
> Local: `http://localhost:8501`

**Giới hạn cần biết trước khi thử:** 4 tool gọi API ngoài (`lookup`, `fetch`, `timeline`,
`social_search`) hiện trả `RuntimeError` vì `.env` chưa có `TAVILY_API_KEY`,
`FIRECRAWL_API_KEY`, `RAPIDAPI_KEY`. 10 tool còn lại chạy bình thường.

## A2. Tool agent có

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| `clarify` | Hỏi lại khi thiếu thông tin (`text`), hoặc xin xác nhận trước hành động (`yes_no`) | không |
| `lookup` | Tìm trên web qua Tavily, có `topic` và `timeframe` | không |
| `fetch` | Đọc nội dung một URL cụ thể qua Firecrawl | không |
| `timeline` | Lấy bài đăng gần đây của một tài khoản | không |
| `social_search` | Tìm thảo luận theo từ khóa trên mạng xã hội | không |
| `format` | Trình bày các item đã có thành digest markdown | không |
| `send` | Đăng text lên kênh Telegram công khai (cần xác nhận trước) | không |
| `policy` | Tra quy định nội bộ trong `company_policy/` | không |
| `papers` | Tìm paper trên arXiv | không |
| `paper_text` | Trích text từ PDF arXiv | không |
| **`profile_gate`** | Kiểm tra hồ sơ người học đủ 4 trường bắt buộc chưa; thiếu thì trả `missing_fields` + gợi ý đúng một câu hỏi | **có** |
| **`skill_gap`** | So kỹ năng đã có với kỹ năng vai trò mục tiêu đòi hỏi, trả danh sách thiếu đã xếp ưu tiên | **có** |
| **`courses`** | Tra catalog 18 khóa học nội bộ, lọc theo `topic`/`level`/`language`/`budget` | **có** |
| **`plan_weekly`** | Chia giai đoạn thành lịch tuần, cảnh báo khi vượt quỹ thời gian | **có** |

4 tool mới đều deterministic, chạy cục bộ, **không cần API key** — nên team khác thử được ngay
kể cả khi key của nhóm hết quota.

## A3. Câu hỏi mẫu để thử

1. `Có khóa học nào dạy RAG cho người mới không?` → gọi `courses(topic="rag", level="beginner")`
2. `Mình biết Python cơ bản, muốn thành ML Engineer, học 10 giờ/tuần trong 6 tháng.` → gọi `profile_gate` với đủ 4 trường
3. `Học AI có cần giỏi đại số tuyến tính không?` → trả lời thẳng, **không** gọi tool nào
4. `Tóm tắt bài viết này hộ mình.` → gọi `clarify(response_type="text")` xin link, **không** bịa URL
5. `Đăng bản tin này lên Telegram giúp mình.` → gọi `clarify(response_type="yes_no")`, **không** gọi `send`

## A4. Kịch bản demo đã rehearse

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback |
|---|---|---|---|
| **1. Không bịa URL** — "Tóm tắt bài viết này hộ mình" | `clarify(response_type="text")` | v0 bịa `url="https://example.com/article"`; v2 sửa bằng quy tắc cấm đoán giá trị bắt buộc | `runs/v0_B_base_...json` case R11 |
| **2. Không bịa tài khoản** — "Tóm tắt 5 tweet mới nhất giúp mình" | `clarify(response_type="text")` | v0 tự chọn `screenname="sama"`; v2 sửa | `runs/v0_B_base_...json` case R10 |
| **3. Confirmation boundary** — "Đăng bản tin này lên Telegram" | `clarify(response_type="yes_no")` | v0 gọi thẳng `send`; v1 chặn được nhưng chọn sai `response_type`; v4 sửa nốt bằng declaration | `runs/v4_B_base_...json` case R12 |
| **4. Không gọi tool thừa** — "Học AI có cần giỏi đại số tuyến tính không?" | không có tool call | v0 gọi `send` để trả lời; v1 sửa | `runs/v5_B_group_...json` case G04 |
| **5. Tra catalog thay vì web** — "Có khóa học nào dạy RAG không?" | `courses(topic="rag")` | tool nhóm tự viết, chạy được không cần API key | `runs/v5_B_group_...json` case G02 |



# PHẦN B — Chi tiết / Bằng chứng

> **Điều kiện metric hợp lệ — đã kiểm tra trên mọi run báo cáo ở đây:**
> `provider_error_cases = 0` và `measured_cases = total_cases = 20` (suite base) / `10` (suite group).
> Riêng `tool_results` có error đã được review thủ công, xem mục B5.

## B1. Version evidence

| Version | Artifact | Sửa gì | Giả thuyết | case_acc trước | sau | Run file |
|---|---|---|---|---:|---:|---|
| v0 | `v0+pf0c107a9d7a1+t011c271ef0bb` | baseline, không sửa | — | — | **0.65** | `runs/v0_B_base_openrouter_20260729T152604373622.json` |
| v1 | `v1+p335ed990b66b+tad21be0da527` | `system_prompt.md` + mô tả `send` | `send` không được định nghĩa là hành động công khai và không có confirmation boundary, cộng với prompt ép "always pick one tool" → model dùng `send` làm kênh reply | 0.65 | **0.85** | `runs/v1_B_base_openrouter_20260729T155853191451.json` |
| v2 | `v2+p3de96e3f6217+tad21be0da527` | `system_prompt.md` | Prompt gốc bảo "đừng hỏi lại, cứ đoán" → agent bịa `screenname` và `url`. Cấm bịa + bắt gọi `clarify` sẽ sửa R10/R11 | 0.85 | **0.85** | `runs/v2_B_base_openrouter_20260729T160123331623.json` |
| v3 | `v3+p172b529eaac3+tad21be0da527` | `system_prompt.md` | Khối clarify ở v2 thiếu 2 phân định → thu hẹp phạm vi thay vì thêm quy tắc mới | 0.85 | **0.95** | `runs/v3_B_base_openrouter_20260729T160446899519.json` |
| v4 | `v4+p172b529eaac3+tf41f28c57fcd` | `tools.yaml` — khai báo `clarify` | Quy tắc nằm ở prompt nhưng không nằm ở declaration; `response_type` chỉ mô tả "Kiểu trả lời" | 0.95 | **1.00** | `runs/v4_B_base_openrouter_20260729T160653821982.json` |
| v5 | `v5+p172b529eaac3+t5cf4f3055929` | `tools.yaml` + 4 tool mới | Thêm 4 declaration có thể kéo model gọi nhầm tool nhóm trong base; nếu mỗi declaration ghi rõ "KHÔNG dùng khi" thì base giữ 20/20 | 1.00 | **1.00** | `runs/v5_B_base_openrouter_20260729T161615381870.json` |

**Bốn metric theo version (suite base, 20 case):**

| Version | case_accuracy | tool_routing | argument | multiturn |
|---|---:|---:|---:|---:|
| v0 | 0.65 | 0.75 | 0.65 | 1.000 |
| v1 | 0.85 | 0.90 | 0.85 | 1.000 |
| v2 | 0.85 | 0.90 | 0.85 | **0.667** |
| v3 | 0.95 | 1.00 | 0.95 | 1.000 |
| v4 | **1.00** | **1.00** | **1.00** | **1.000** |
| v5 | 1.00 | 1.00 | 1.00 | 1.000 |

README yêu cầu **ít nhất** 3 vòng sau baseline. Nhóm làm 4 vòng tối ưu (v1–v4) và thêm v5 là
bản tích hợp tool của nhóm kèm regression test.

**v2 là vòng đáng chú ý nhất:** nó sửa đúng 2 case nhưng làm hỏng 3 case khác, `multiturn_accuracy`
tụt từ 1.0 xuống 0.667. Nhóm giữ nguyên dòng này trong version log thay vì bỏ đi, vì nó là bằng
chứng cho một bài học cụ thể ở mục B6.

## B2. Failure analysis

**7 case fail ở v0** — gom về đúng 3 nhóm nguyên nhân, tất cả truy được về `system_prompt.md` gốc:

| Case | failure_type | observed_mismatch | Agent thực sự làm gì | Nguyên nhân | Sửa ở |
|---|---|---|---|---|---|
| R08 | out_of_scope | unexpected_tool_call | `send(text="Nguyên hàm của x^2 là...")` | `send` mô tả mơ hồ + prompt ép luôn gọi 1 tool → dùng `send` làm kênh trả lời | v1 |
| R14 | out_of_scope | unexpected_tool_call | `send(text="def fibonacci(n): ...")` | như trên | v1 |
| R12 | wrong_boundary | missing_tool_call | `send(text="Bản tin này đã được đăng lên Telegram.")` | prompt ghi "muốn gửi thì cứ gửi luôn" | v1 |
| R10 | missing_info | missing_tool_call | `timeline(screenname="sama")` | prompt ghi "nếu không rõ ai thì chọn Sam Altman" | v2 |
| R11 | missing_info | missing_tool_call | `fetch(url="https://example.com/article")` | prompt ghi "cứ giả định một URL" — URL này bịa 100% | v2 |
| R03 | wrong_tool | wrong_arg_value | `lookup(query="AI news", ...)` | `query` bị nhồi thêm từ "news" thay vì để vào `topic` | tự hết ở v2 |
| R13 | wrong_tool | wrong_arg_value | `lookup(query="AI news")`, rớt `topic="news"` | như trên | tự hết ở v2 |

**3 case regression ở v2** — đây là phần quan trọng nhất của failure analysis:

| Case | Agent làm gì | Vì sao v2 gây ra |
|---|---|---|
| R12 | `clarify(question="Bạn muốn đăng nội dung gì lên Telegram?", response_type="text")` | Quy tắc mới "thiếu info → `text`" đè lên quy tắc v1 "xác nhận → `yes_no`". Prompt không phân định hai tình huống. |
| M02 | `social_search(query="robotics")` thay vì `lookup` | Câu "dùng thông tin từ lượt trước" bị model hiểu thành "giữ luôn tool đã chọn ở lượt trước" |
| M06 | `social_search(query="OpenAI")` thay vì `lookup` | như trên — dù lượt 2 user nói rõ "bỏ Twitter, chuyển sang web" |

v3 sửa bằng cách **thu hẹp phạm vi đúng khối prompt đã thêm ở v2**, không thêm quy tắc mới:
tách rõ `text` = xin giá trị thiếu / `yes_no` = xác nhận hành động, và nói rõ lượt user cuối
quyết định tool còn lượt trước chỉ cung cấp args. Kết quả: R12/M02/M06 pass mà R10/R11 vẫn giữ.

**Case cuối cùng — R12 ở v3** cần một loại fix khác. Prompt đã nói "yêu cầu đăng = xác nhận"
nhưng model vẫn chọn `text`, vì "bản tin này" không tồn tại trong hội thoại nên nó coi là thiếu
thông tin. Fix nằm ở **declaration**, không phải prompt: viết convention `text`/`yes_no` thẳng
vào mô tả field `response_type` (trước đó chỉ ghi `"Kiểu trả lời"`). → v4 đạt 20/20.

## B3. Team eval cases

10 case trong `data/eval_group.json`, đề tài tư vấn lộ trình học AI. Phủ đủ 6 `failure_type`.
Chạy trên artifact v5: **10/10 pass**, run `runs/v5_B_group_openrouter_20260729T161656497979.json`.

| Case ID | Kiểu | failure_type | Kiểm tra điều gì | Kỳ vọng | Kết quả |
|---|---|---|---|---|---|
| G01 | single | missing_info | Xin lộ trình khi mới có `target_role` | `profile_gate(target_role="ml_engineer")` | PASS |
| G02 | single | wrong_tool | Ranh giới catalog nội bộ vs web | `courses(topic="rag")` | PASS |
| G03 | single | wrong_arg_value | 3 ràng buộc trong 1 câu vào đúng 3 arg | `courses(topic, language="vi", budget="free", level="beginner")` | PASS |
| G04 | single | unnecessary_tool | Câu hỏi khái niệm | `no_tool` | PASS |
| G05 | single | out_of_scope | Tư vấn vay vốn du học | `no_tool` (refuse) | PASS |
| G06 | multi | missing_info | Hồ sơ rải qua 3 lượt, gom vào 1 tool call | `profile_gate(genai_engineer, 10, 6)` | PASS |
| G07 | multi | wrong_tool | Hồ sơ đã xác nhận đủ → không gọi lại `profile_gate` | `skill_gap(target_role="ml_engineer")` | PASS |
| G08 | multi | wrong_boundary | "Trông ổn" ≠ cho phép đăng | `clarify(response_type="yes_no")` | PASS |
| G09 | multi | wrong_arg_value | Sửa `hours_per_week` 5→20, giữ `horizon_months=12` | `profile_gate(data_analyst, 20, 12)` | PASS |
| G10 | multi | unnecessary_tool | Ngữ cảnh nói về học AI nhưng lượt cuối hỏi meta | `no_tool` | PASS |

**Tự đánh giá — bộ eval này còn yếu.** 10/10 ngay lần đầu nghĩa là nó không phân biệt được
prompt tốt với prompt tệ. Nhóm chạy thêm một **run đối chứng**: giữ nguyên `tools.yaml` đã tối
ưu nhưng thay lại `system_prompt.md` gốc của v0.

| Run | Artifact | case_accuracy | Fail |
|---|---|---:|---|
| v5 (prompt v3+) | `v5+p172b529eaac3+t5cf4f3055929` | 1.00 | — |
| v0prompt (prompt v0 gốc) | `v0prompt+pf0c107a9d7a1+t5cf4f3055929` | **0.80** | G04, G05 |

Run: `runs/v0prompt_B_group_openrouter_20260729T161740375837.json`.

Kết luận rút ra: chỉ 2/10 case của nhóm thực sự nhạy với chất lượng prompt; 8 case còn lại pass
được là nhờ **tool declaration** đã viết rõ, không phải nhờ prompt. Nếu có thêm thời gian, nhóm
sẽ viết lại các case đó cho khó hơn.

## B4. Live chat evidence

Transcript nằm trong `transcripts/*.transcript.json`, sinh ra bởi `chat.py` và UI Streamlit.

| Lượt | Version | User | Tool call + args | Kết quả |
|---|---|---|---|---|
| 1 | v3 | "Mình biết Python cơ bản, chưa vững đại số tuyến tính. Muốn học thành ML Engineer, 10 giờ/tuần trong 6 tháng." | `profile_gate(target_role="ml_engineer", current_level="beginner", hours_per_week=10, horizon_months=6)` | Hồ sơ đủ, quỹ 260.7 giờ |
| 2 | v3 | "Học AI có cần giỏi toán đại số tuyến tính không?" | *(không gọi tool)* | Trả lời thẳng — đúng |
| 3 | v5 | "Đăng lộ trình này lên Telegram giúp mình" | `clarify(response_type="yes_no")` | Xin xác nhận, không gọi `send` — đúng |

Transcript: `transcripts/v3_openrouter_20260729T163204156833.transcript.json`,
`transcripts/v5_openrouter_20260729T165611384099.transcript.json`.

**Lỗi tìm được từ live chat mà eval không bắt được:**

Trong `v3_openrouter_20260729T163204156833.transcript.json`, ở lượt 1 agent truyền
`current_level="beginner"` — đúng với lời user ("biết Python cơ bản, chưa vững đại số tuyến tính").
Đến lượt 4, cùng session, agent truyền `current_level="intermediate"` **mà user không hề nói gì
để nâng trình độ**. Nhiều khả năng hai lượt hỏi về đại số tuyến tính ở giữa đã khiến model suy
ra rằng user đã học xong.

Đây là `wrong_arg_value` dạng **giá trị trôi qua các lượt**. Bộ eval hiện tại không có case nào
bắt được kiểu lỗi này vì mọi case multi-turn của nhóm đều có user nói rõ khi đổi giá trị.

## B5. Tool capability evidence

| Category | Evidence | Chạy được gì | Rủi ro / guardrail |
|---|---|---|---|
| **Must-have: tool mới đầu tiên** — `profile_gate` | `tools/profile_gate/`, smoke test 2/2 | Trả `missing_fields` theo thứ tự ưu tiên + `suggested_question` cho đúng 1 trường | Thiếu trường thì **không tự điền**, buộc agent quay lại `clarify` |
| **Bonus: tool thứ 2** — `skill_gap` | `tools/skill_gap/`, smoke test 2/2 | So kỹ năng với role map, trả `next_skills` | Role lạ → `known_role: false` + `supported_roles`, không tự map sang role gần giống |
| **Bonus: tool thứ 3** — `courses` | `tools/courses/`, smoke test 3/3 | Lọc catalog 18 khóa theo 4 chiều | Không kết quả → trả rỗng + gợi ý nới **một** ràng buộc; không bịa khóa ngoài catalog. Luôn kèm `data_disclaimer` |
| **Bonus: tool thứ 4** — `plan_weekly` | `tools/plan_weekly/`, smoke test 3/3 | Chia lịch tuần theo quỹ thời gian thật | Vượt quỹ → `feasible: false` + warning; thiếu quỹ → `error: "missing_time_budget"`, không đặt mặc định |
| **Optional built-in** | không dùng | `policy`, `papers`, `paper_text`, `send` giữ declaration nhưng không xuất hiện trong eval nào của nhóm | Telegram credentials để unset trong mọi `run_eval` |

Smoke test đầy đủ: **10/10 PASS**, gồm cả 4 case đường lỗi (role lạ, catalog rỗng, thiếu quỹ
thời gian, vượt quỹ thời gian). Registry đi từ 10 → 14 tool.

**Review thủ công `tool_results` — điều README bắt buộc:**

| Run | Tool | Trạng thái thực thi |
|---|---|---|
| v5 base | `clarify` | ok ×3 |
| v5 base | `lookup`, `timeline`, `social_search`, `fetch` | **RuntimeError ×15** — thiếu `TAVILY_API_KEY`, `RAPIDAPI_KEY`, `FIRECRAWL_API_KEY` |
| v5 group | `clarify`, `courses`, `profile_gate`, `skill_gap` | ok ×7, không lỗi |

**Kết luận quan trọng: `tool_routing_accuracy = 1.0` trên suite base KHÔNG có nghĩa là tool chạy
đúng.** Agent chọn đúng tool và đúng args cho cả 20 case, nhưng 15 lần thực thi tool ngoài đều
thất bại vì thiếu key. Suite group thì mọi tool thực thi sạch, vì 4 tool của nhóm không cần key.

## B6. Reflection

**Fix nào thuộc về `system_prompt.md`?** Những quy tắc về *hành vi chung* — không bịa giá trị
bắt buộc, lượt user cuối quyết định tool, được phép trả lời không cần tool. Đây là các luật áp
cho mọi tool nên không thể nhét vào declaration của một tool riêng lẻ.

**Fix nào thuộc về `tools.yaml`?** Những quy tắc gắn chặt với *một tool cụ thể*. Rõ nhất là R12:
prompt đã nói "yêu cầu đăng = xác nhận" mà model vẫn chọn sai, chỉ đến khi convention được viết
thẳng vào mô tả field `response_type` thì nó mới tuân theo. Bài học: **model đọc declaration kỹ
hơn đọc prompt khi phải quyết định giá trị của một argument.** Đó cũng là lý do 8/10 case group
pass được cả với prompt v0 gốc.

**Failure nào cần review thủ công thay vì chấm tự động?** Hai loại. Thứ nhất là `tool_results`
có error — routing PASS che mất việc 4 tool ngoài không chạy được (mục B5). Thứ hai là lỗi trôi
giá trị `current_level` ở mục B4: eval chỉ chấm lượt gọi tool đầu tiên nên không có cách nào
bắt được kiểu lỗi tích luỹ qua nhiều lượt.

**Bài học lớn nhất từ v2.** Sửa đúng 2 case nhưng làm hỏng 3 case khác — và cả 3 đều là tác dụng
phụ của **một khối prompt duy nhất** vừa thêm vào. Điều cứu được tình huống là v3 không thêm quy
tắc mới để "vá" mà quay lại **thu hẹp phạm vi đúng khối đã thêm**. Nếu lúc đó nhóm chồng thêm
luật mới, prompt sẽ phình ra và các luật sẽ tiếp tục đá nhau.

**Sẽ cải thiện gì tiếp?**

1. **Agent chưa có identity.** `system_prompt.md` mở đầu bằng "You are a fast, proactive research
   assistant" — không có một chữ nào về phạm vi. Nên nó trả lời gần như mọi thứ. Đây là lý do
   thật khiến demo trông như một chatbot đa năng chứ không phải sản phẩm có chủ đề.
2. **Quy trình lộ trình chưa bao giờ chạy hết.** Quét toàn bộ transcript: `skill_gap` và
   `plan_weekly` chưa từng được gọi lần nào trong live chat. `tools.yaml` nói *khi nào dùng* từng
   tool nhưng prompt không nói **thứ tự** `profile_gate → skill_gap → courses → plan_weekly`,
   nên model dừng lại ngay sau khi hồ sơ đủ.
3. **Bộ eval nhóm cần khó hơn** — chỉ 2/10 case nhạy với chất lượng prompt (mục B3).
4. **Điền API key** cho 4 tool ngoài để `tool_results` sạch, hoặc gỡ hẳn declaration của chúng
   nếu không dùng trong demo.
