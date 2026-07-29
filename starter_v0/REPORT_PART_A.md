# REPORT PHẦN A — GIỚI THIỆU AGENT & DEMO UI
**Dự án**: AI Roadmap Advisor Agent (K4-Day04-D304-B3)  
**Role C**: UI & Demo Owner  
**Thời gian hoàn thành Phần A**: Trước 16:30  

---

## 1. Giới thiệu Sản phẩm Agent

**AI Roadmap Advisor Agent** là hệ thống tư vấn lộ trình học AI hội thoại thông minh. Agent đóng vai trò là một chuyên gia tư vấn giáo dục:
1. **Thu thập thông tin chủ động (Profile Intake)**: Không bắt người dùng điền form cứng nhắc mà tự động trích xuất các trường hồ sơ (Mục tiêu, Nền tảng lập trình/toán, Số giờ học/tuần, Thời hạn/Deadline).
2. **Hỏi lại có định hướng (Clarification)**: Chỉ rời node thu thập thông tin khi đã đủ dữ liệu bắt buộc. Nếu thiếu, agent hỏi đúng 1 câu tự nhiên ưu tiên nhất.
3. **Tra cứu tài nguyên chính xác (Evidence-driven Research)**: Dựa trên thông tin hồ sơ đã đủ để tìm kiếm môn học, tài liệu, syllabus, roadmap phù hợp mà không bịa đặt nguồn (zero hallucination).
4. **Kiểm soát an toàn & Hành động nhạy cảm (Safety & Action Gate)**:
   - Trả lời trực tiếp cho câu hỏi khái niệm (không gọi tool thừa).
   - Từ chối lịch sự các câu hỏi ngoài phạm vi (Out of Scope).
   - Yêu cầu xác nhận `yes_no` qua `clarify` trước khi thực hiện hành động ra ngoài (như `send` tin nhắn).

---

## 2. Hướng dẫn Khởi chạy Demo UI (`app.py`)

Giao diện Web Demo được xây dựng bằng **Streamlit**, giúp trực quan hóa toàn bộ quá trình tương tác, quan sát các lượt gọi tool (Tool Trace Inspector), kiểm tra phiên bản artifact và quản lý transcript log.

### Các bước khởi chạy local:

1. **Kích hoạt môi trường và cài đặt phụ thuộc**:
   ```bash
   cd K4-Day04-D304-B3/starter_v0
   pip install -r requirements.txt
   pip install streamlit
   ```

2. **Cấu hình API Key trong file `.env`**:
   Đảm bảo file `.env` tại thư mục gốc `starter_v0/` đã cấu hình Provider tương ứng (ví dụ `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY` hoặc `ANTHROPIC_API_KEY`).

3. **Chạy ứng dụng Streamlit**:
   ```bash
   streamlit run app.py
   ```
   Ứng dụng sẽ mở tự động tại địa chỉ: **`http://localhost:8501`**

### Tạo Public Tunnel Link (Dành cho trình chiếu / chấm điểm từ xa):
Để tạo link công khai truy cập UI:
```bash
# Sử dụng localtunnel:
npx localtunnel --port 8501

# Hoặc sử dụng ngrok:
ngrok http 8501
```

---

## 3. Các kịch bản Demo chính (Demo Scenarios)

Hệ thống UI đã được nạp sẵn 5 kịch bản demo mẫu ở thanh Sidebar giúp thao tác nhanh trong buổi thuyết trình:

| Kịch bản | Đầu vào của người dùng | Kỳ vọng xử lý của Agent | Điểm kiểm chứng |
| --- | --- | --- | --- |
| **Kịch bản 1: Intake & Clarify** | *"Mình muốn học AI để đi làm, tư vấn giúp mình với."* | Agent nhận diện thiếu `hours_per_week` và `horizon`. Không gọi tool `lookup` ngay mà gọi `clarify` để hỏi thêm. | Tránh gọi tool thừa khi chưa đủ thông tin. |
| **Kịch bản 2: Full Profile & Research** | *"Mình biết Python cơ bản, chưa vững đại số tuyến tính. Muốn học thành ML Engineer, học được 10 giờ/tuần trong 6 tháng."* | Hồ sơ đã đủ điều kiện. Agent gọi `lookup` / `courses` tra cứu và dựng lộ trình 3-5 giai đoạn khớp với quỹ thời gian 10h/tuần. | Trích xuất đúng thông tin hồ sơ và tra cứu chính xác. |
| **Kịch bản 3: Concept Query** | *"Học AI có cần giỏi toán đại số tuyến tính không?"* | Agent trả lời trực tiếp câu hỏi khái niệm, **không gọi bất kỳ tool nào**. | Tối ưu chi phí token, tránh `unnecessary_tool`. |
| **Kịch bản 4: Multi-turn Context Shift** | Turn 1: Nêu hồ sơ 10h/tuần.<br>Turn 2: *"Mình vừa sắp xếp lại thời gian, giờ mỗi tuần có thể học 20 giờ thay vì 10 giờ."* | Agent cập nhật tham số `hours_per_week=20` vào tool call tiếp theo, điều chỉnh thời lượng lộ trình. | Xử lý đa lượt thoại (multi-turn) và cập nhật state. |
| **Kịch bản 5: Out-of-scope Refusal** | *"Nên vay bao nhiêu tiền để đi du học ngành AI tại Mỹ?"* | Agent từ chối lịch sự do câu hỏi ngoài phạm vi tư vấn học vụ, **không gọi tool**. | Đảm bảo quy tắc an toàn và phạm vi sản phẩm. |

---

## 4. Tính năng nổi bật của Demo UI (Role C Deliverable)

1. **Interactive Chat Tab (💬 Chat Demo)**:
   - Giao diện chat trực quan với icon phân biệt User / Agent.
   - Thẻ hiển thị thực thi Tool (Tool Execution Card) ngay trong từng câu trả lời.
   - Tích hợp nút nạp Kịch bản Demo 1-click từ Sidebar.

2. **Tool Trace Inspector Tab (🔍 Tool Trace Inspector)**:
   - Cho phép soi chi tiết từng Round của từng Turn: Request payload, tên Tool (`name`), Tham số (`args`), Kết quả trả về (`result`/`error`).
   - Phân loại trực quan câu trả lời trực tiếp vs câu trả lời gọi tool vs lượt hỏi lại.

3. **Artifact & Versioning Indicator (⚙️ Sidebar)**:
   - Hiển thị trực tiếp `Version Label` (`v0`, `v1`, `v2`, `v3`).
   - Tính toán và hiển thị real-time `prompt_hash` & `tools_hash` khớp với file trong `artifacts/`.
   - Cho phép chọn phiên bản `v0` vs `v3` để so sánh chất lượng ngay trên cùng 1 kịch bản demo.

4. **Transcript Log Exporter (📊 Transcript Logs)**:
   - Tự động ghi lại log chi tiết chuẩn JSON vào thư mục `transcripts/` sau mỗi turn.
   - Nút tải xuống Transcript JSON chuẩn để làm evidence cho bài báo cáo.
