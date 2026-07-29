"""Streamlit UI App for the Research Agent (Role C - UI & Demo Owner).

Features:
- Live Chat Interface with interactive turn management.
- Real-time Tool Call Trace & Inspection (Tool Name, Arguments, Output JSON).
- Artifact & System Versioning (Prompt Hash, Tools Hash, Version Label).
- Automatic Transcript Logging & Session Exporter.
- Pre-configured Demo Scenarios for fast, flawless live presentation.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import (
    now_iso,
    run_model_tool_loop,
    safe_slug,
    trim_history,
    write_transcript,
)
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"
TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
load_lab_env(ROOT)

st.set_page_config(
    page_title="Research Agent",
    # Phai la emoji that: ky tu dingbat nhu "✦" bi Streamlit hieu la duong dan file.
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ------------------------------------------------------------------ metadata

# Ten tieng Viet cho tung tool, de dong trace doc duoc khi trinh chieu thay vi
# bat nguoi xem tu dich ten ham.
TOOL_LABELS = {
    "clarify": ("💬", "Hỏi lại người dùng"),
    "lookup": ("🔎", "Tìm trên web"),
    "fetch": ("📄", "Đọc nội dung một URL"),
    "timeline": ("🐦", "Bài đăng của một tài khoản"),
    "social_search": ("💭", "Tìm thảo luận mạng xã hội"),
    "format": ("📝", "Trình bày thành digest"),
    "send": ("📤", "Đăng lên Telegram"),
    "policy": ("📕", "Tra quy định nội bộ"),
    "papers": ("🔬", "Tìm paper arXiv"),
    "paper_text": ("📃", "Trích text từ paper"),
    "profile_gate": ("🧾", "Kiểm tra hồ sơ người học"),
    "skill_gap": ("📊", "Phân tích kỹ năng còn thiếu"),
    "courses": ("📚", "Tra khóa học trong catalog"),
    "plan_weekly": ("🗓️", "Lập lịch học theo tuần"),
}

# Nhom tool trong sidebar de nguoi cham nhin ra dau la core co san, dau la tool
# nhom tu viet. Khu vuc chat khong hien phan loai nay.
TOOL_GROUPS = [
    ("Tra cứu & đọc nguồn", ["lookup", "fetch", "timeline", "social_search", "papers", "paper_text", "policy"]),
    ("Đối thoại & hành động", ["clarify", "format", "send"]),
    ("Tư vấn lộ trình học — tool nhóm tự viết", ["profile_gate", "skill_gap", "courses", "plan_weekly"]),
]

# (nhan, cau hoi, ghi chu) — ghi chu bao truoc tool nao can API key chua co trong .env.
SUGGESTIONS = [
    ("Tìm khóa học", "Có khóa học nào dạy RAG cho người mới không?", None),
    ("Dựng lộ trình học", "Mình biết Python cơ bản, muốn thành ML Engineer, học 10 giờ/tuần trong 6 tháng.", None),
    ("Hỏi kiến thức", "Học AI có cần giỏi đại số tuyến tính không?", None),
    ("Tóm tắt một bài viết", "Tóm tắt bài viết này hộ mình.", None),
    ("Tin tức mới nhất", "Tin tức AI hôm nay có gì nổi bật?", "cần TAVILY_API_KEY"),
    ("Đăng lên Telegram", "Đăng bản tin này lên Telegram giúp mình.", None),
]

CSS = """
<style>
  /* An toolbar dev cua Streamlit khi demo: hamburger menu (Rerun / Clear caches /
     Settings), nut Deploy va footer. Giu lai nut mo sidebar. */
  [data-testid="stToolbar"] { display: none !important; }
  [data-testid="stDecoration"] { display: none !important; }
  [data-testid="stStatusWidget"] { display: none !important; }
  #MainMenu { display: none !important; }
  footer { display: none !important; }

  .block-container { max-width: 780px; padding-top: 1.6rem; padding-bottom: 7rem; }

  .topbar {
    display: flex; align-items: center; gap: .5rem;
    padding-bottom: .7rem; margin-bottom: .4rem;
    border-bottom: 1px solid rgba(128,128,128,.16);
  }
  .topbar .brand { font-weight: 600; font-size: .95rem; letter-spacing: .01em; }
  .topbar .spacer { flex: 1; }
  .topbar .meta {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: .68rem; opacity: .5;
  }

  .greeting { text-align: center; padding: 3.4rem 0 2rem; }
  .greeting h1 {
    font-size: 2.05rem; font-weight: 600; margin: 0 0 .35rem;
    background: linear-gradient(92deg, #60a5fa, #c084fc 55%, #f472b6);
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .greeting p { margin: 0; opacity: .55; font-size: .95rem; }

  /* The goi y kieu Gemini */
  div[data-testid="stButton"] > button {
    text-align: left; white-space: normal; height: 100%;
    padding: .8rem .9rem; font-size: .87rem; font-weight: 500;
    border-radius: 12px; line-height: 1.4;
  }

  /* Dong trace: gon nhu chip "Searched the web" cua ChatGPT */
  .trace {
    border-left: 2px solid rgba(96,165,250,.55); border-radius: 4px;
    padding: .35rem .6rem; margin: .3rem 0; font-size: .82rem;
    background: rgba(96,165,250,.06);
  }
  .trace.err  { border-left-color: #ef4444; background: rgba(239,68,68,.07); }
  .trace.wait { border-left-color: #f59e0b; background: rgba(245,158,11,.08); }
  .trace .head { font-weight: 600; }
  .trace .args { font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
                 font-size: .75rem; opacity: .7; margin-top: .15rem; }
  .trace .out  { font-size: .76rem; opacity: .78; margin-top: .15rem; }

  .footnote { font-size: .72rem; opacity: .45; text-align: center; margin-top: 1.4rem; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# --------------------------------------------------------------------- state

for key, default in [
    ("messages", []),
    ("history", []),
    ("turns_log", []),
    ("transcript_id", None),
    ("pending_input", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ------------------------------------------------------------------- sidebar

with st.sidebar:
    st.subheader("⚙️ Cấu hình")

    # openrouter dat dau tien: day la provider duy nhat co key trong .env va cung la
    # provider da dung cho toan bo run v0-v5, nen UI khop voi evidence trong runs/.
    provider_choice = st.selectbox(
        "Model provider",
        options=["openrouter", "gemini", "openai", "anthropic"],
        index=0,
    )
    custom_model = st.text_input(
        "Model tuỳ chọn", value="", placeholder="Để trống = default của provider",
        help="Để trống khi demo, để số liệu khớp với các run trong runs/.",
    )
    version_label = st.selectbox(
        "Nhãn artifact version",
        options=["v5", "v4", "v3", "v2", "v1", "v0"],
        index=0,
        help="Chỉ là NHÃN ghi vào transcript. Prompt và tools luôn đọc từ artifacts/ "
             "hiện tại — hai hash bên dưới mới là thứ xác thực bạn đang chạy bản nào.",
    )
    max_tool_rounds = st.slider("Max tool rounds", 1, 8, 4)
    history_window = st.slider("History window", 1, 10, 5)

    st.divider()
    st.caption("📜 Artifact đang nạp")

    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"

    if system_prompt_path.exists():
        system_prompt_text = system_prompt_path.read_text(encoding="utf-8")
        with st.expander("Xem system prompt"):
            st.code(system_prompt_text, language="markdown")
    else:
        system_prompt_text = ""
        st.error(f"Không tìm thấy `{system_prompt_path}`")

    if tools_path.exists():
        tool_decls = load_tool_declarations(tools_path)
        openai_tools = to_openai_tools(tool_decls)
        by_name = {item.get("function", {}).get("name"): item.get("function", {})
                   for item in openai_tools}
        with st.expander(f"Xem {len(openai_tools)} tool declaration"):
            listed: set[str] = set()
            for group_title, names in TOOL_GROUPS:
                present = [n for n in names if n in by_name]
                if not present:
                    continue
                st.markdown(f"**{group_title}**")
                for name in present:
                    listed.add(name)
                    icon, label = TOOL_LABELS.get(name, ("🔧", ""))
                    st.markdown(f"{icon} `{name}` — {label}")
                    st.caption(by_name[name].get("description", ""))
                st.markdown("")
            for name, fn in by_name.items():
                if name not in listed:
                    st.markdown(f"🔧 `{name}`")
                    st.caption(fn.get("description", ""))
    else:
        openai_tools = []
        st.error(f"Không tìm thấy `{tools_path}`")

    if system_prompt_path.exists() and tools_path.exists():
        art_ver = build_artifact_version(version_label, system_prompt_path, tools_path)
        st.caption(f"prompt_hash `{art_ver.prompt_hash}`")
        st.caption(f"tools_hash  `{art_ver.tools_hash}`")
    else:
        art_ver = None

    st.divider()
    if st.button("🗑️ Cuộc trò chuyện mới", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history = []
        st.session_state.turns_log = []
        st.session_state.transcript_id = None
        st.rerun()

# ------------------------------------------------------------------ provider

try:
    provider_inst = make_provider(provider_choice)
    selected_model_name = custom_model.strip() or getattr(provider_inst, "default_model", None)
except Exception as exc:
    provider_inst = None
    selected_model_name = None
    st.error(f"Không khởi tạo được provider `{provider_choice}`: {exc}")

if st.session_state.transcript_id is None and art_ver:
    st.session_state.transcript_id = "_".join([
        safe_slug(version_label),
        safe_slug(provider_choice),
        datetime.now().strftime("%Y%m%dT%H%M%S%f"),
    ])

transcript_path = (
    TRANSCRIPTS_DIR / f"{st.session_state.transcript_id}.transcript.json"
    if st.session_state.transcript_id else None
)

# -------------------------------------------------------------------- topbar

st.markdown(
    f"""
    <div class="topbar">
      <span class="brand">✦ Research Agent</span>
      <span class="spacer"></span>
      <span class="meta">{art_ver.artifact_version if art_ver else 'no artifact'}
        · {selected_model_name or provider_choice}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------- trace


def summarize_result(name: str, result: Any) -> str:
    """Một dòng tiếng Việt mô tả tool trả về gì, để khỏi phải đọc JSON khi demo."""
    if not isinstance(result, dict):
        return ""
    if result.get("error"):
        return f"lỗi: {result.get('error')}"
    if name == "profile_gate":
        if result.get("is_complete"):
            return f"hồ sơ đủ · quỹ {result.get('total_study_hours_available')} giờ"
        return f"còn thiếu: {', '.join(result.get('missing_fields') or [])}"
    if name == "skill_gap":
        if result.get("known_role") is False:
            return "vai trò không có trong catalog → cần hỏi lại"
        return (f"đạt {result.get('coverage', 0):.0%} · nên học tiếp: "
                f"{', '.join(result.get('next_skills') or [])}")
    if name == "plan_weekly":
        return f"{result.get('total_weeks')} tuần · " + ("khả thi" if result.get("feasible") else "VƯỢT quỹ thời gian")
    if name == "clarify":
        return f"chờ người dùng trả lời ({result.get('response_type')})"
    if "items" in result:
        return f"{len(result.get('items') or [])} kết quả"
    if result.get("status"):
        return str(result["status"])
    return "hoàn tất"


def render_trace(events: list[dict[str, Any]]) -> None:
    """Trace gọn như chip 'Searched the web', mở ra mới thấy JSON đầy đủ."""
    if not events:
        return
    names = " · ".join(dict.fromkeys(ev.get("tool") or "?" for ev in events))
    with st.expander(f"🔧 Đã dùng {len(events)} công cụ — {names}"):
        for ev in events:
            name = ev.get("tool") or ev.get("name") or "?"
            args = ev.get("args") or {}
            result = ev.get("result")
            icon, label = TOOL_LABELS.get(name, ("🔧", ""))

            css = "trace"
            if isinstance(result, dict):
                if result.get("error"):
                    css += " err"
                elif result.get("awaiting_user"):
                    css += " wait"

            arg_text = " · ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in args.items())
            out_text = summarize_result(name, result)

            st.markdown(
                f"""<div class="{css}">
                      <div class="head">{icon} {name}
                        <span style="opacity:.6;font-weight:400">— {label}</span></div>
                      {f'<div class="args">{arg_text}</div>' if arg_text else ''}
                      {f'<div class="out">↳ {out_text}</div>' if out_text else ''}
                    </div>""",
                unsafe_allow_html=True,
            )
            st.json({"args": args, "result": result}, expanded=False)


# ---------------------------------------------------------------------- tabs

tab_chat, tab_trace, tab_log = st.tabs(["💬 Trò chuyện", "🔍 Trace chi tiết", "📊 Transcript"])

with tab_chat:
    if not st.session_state.messages:
        st.markdown(
            """
            <div class="greeting">
              <h1>Xin chào 👋</h1>
              <p>Hôm nay bạn muốn tìm hiểu gì?</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for row in range(0, len(SUGGESTIONS), 2):
            cols = st.columns(2)
            for col, (label, text, note) in zip(cols, SUGGESTIONS[row:row + 2]):
                with col:
                    if st.button(label, key=f"sg_{label}", use_container_width=True):
                        st.session_state.pending_input = text
                        st.rerun()
                    st.caption(f"⚠️ {note}" if note else text)

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"], avatar="👤" if msg["role"] == "user" else "✨"):
            st.markdown(msg["content"])
            render_trace(msg.get("tool_events") or [])

user_prompt = st.chat_input("Nhắn tin cho Research Agent…")
if not user_prompt and st.session_state.pending_input:
    user_prompt = st.session_state.pending_input
    st.session_state.pending_input = ""

if user_prompt:
    with tab_chat:
        if not provider_inst or not system_prompt_text or not openai_tools:
            st.error("Chưa sẵn sàng: thiếu provider, system prompt hoặc tool declaration.")
        else:
            st.session_state.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user", avatar="👤"):
                st.markdown(user_prompt)

            messages_payload = [
                {"role": "system", "content": system_prompt_text},
                *trim_history(st.session_state.history, history_window),
                {"role": "user", "content": user_prompt},
            ]

            turn_record: dict[str, Any] = {
                "turn_index": len(st.session_state.turns_log) + 1,
                "started_at": now_iso(),
                "user": user_prompt,
                "status": "started",
                "assistant_text": None,
                "rounds": [],
                "tool_events": [],
            }

            with st.chat_message("assistant", avatar="✨"):
                with st.spinner("Đang suy nghĩ…"):
                    try:
                        result = run_model_tool_loop(
                            provider=provider_inst,
                            messages=messages_payload,
                            tools=openai_tools,
                            model=selected_model_name,
                            max_tool_rounds=max_tool_rounds,
                        )
                        assistant_text = result["assistant_text"]
                        tool_events = result.get("tool_events", [])

                        st.markdown(assistant_text)
                        render_trace(tool_events)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": assistant_text,
                            "tool_events": tool_events,
                        })
                        st.session_state.history.append({"role": "user", "content": user_prompt})
                        st.session_state.history.append({"role": "assistant", "content": assistant_text})

                        turn_record.update(result)
                        turn_record["ended_at"] = now_iso()
                        st.session_state.turns_log.append(turn_record)

                        if transcript_path and art_ver:
                            write_transcript(transcript_path, {
                                "transcript_id": st.session_state.transcript_id,
                                **artifact_version_dict(art_ver),
                                "provider": provider_choice,
                                "model": selected_model_name,
                                "system_prompt": str(system_prompt_path),
                                "tools": str(tools_path),
                                "history_window": history_window,
                                "max_tool_rounds": max_tool_rounds,
                                "created_at": now_iso(),
                                "updated_at": now_iso(),
                                "turns": st.session_state.turns_log,
                            })
                            st.caption(f"💾 Đã ghi `{transcript_path.name}`")

                    except Exception as exc:
                        st.error(f"Lỗi khi xử lý lượt này: {exc}")
                        turn_record.update({
                            "status": "provider_error",
                            "error": f"{type(exc).__name__}: {exc}",
                            "ended_at": now_iso(),
                        })
                        st.session_state.turns_log.append(turn_record)

    st.markdown(
        '<div class="footnote">Agent có thể sai. Kiểm chứng lại thông tin quan trọng. '
        'Dữ liệu khóa học lấy từ catalog demo của lab.</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------- trace tab

with tab_trace:
    if not st.session_state.turns_log:
        st.info("Chưa có lượt nào. Chat ở tab 💬 Trò chuyện rồi quay lại đây.")
    else:
        for turn in st.session_state.turns_log:
            st.markdown(f"##### Lượt {turn['turn_index']} · `{turn.get('status')}`")
            st.caption(f"👤 {turn['user']}")
            rounds = turn.get("rounds") or []
            if not rounds:
                st.write("Không gọi tool nào — trả lời trực tiếp.")
            for r in rounds:
                st.markdown(f"**Round {r.get('round')}**")
                col_req, col_res = st.columns(2)
                with col_req:
                    st.caption("Tool calls")
                    st.json(r.get("tool_calls", []))
                with col_res:
                    st.caption("Tool results")
                    st.json(r.get("tool_results", []))
            st.divider()

# ------------------------------------------------------------ transcript tab

with tab_log:
    if transcript_path and transcript_path.exists():
        content = transcript_path.read_text(encoding="utf-8")
        st.success(f"Phiên hiện tại: `{transcript_path.name}`")
        st.download_button("📥 Tải transcript phiên này", data=content,
                           file_name=transcript_path.name, mime="application/json")
        with st.expander("Xem JSON đầy đủ"):
            st.code(content, language="json")
    else:
        st.warning("Phiên này chưa phát sinh transcript.")

    st.markdown("##### Transcript đã lưu trong `transcripts/`")
    saved = sorted(TRANSCRIPTS_DIR.glob("*.transcript.json"), reverse=True)
    if not saved:
        st.write("Chưa có file nào.")
    for path in saved:
        with st.expander(f"📄 {path.name}  ·  {path.stat().st_size:,} bytes"):
            st.code(path.read_text(encoding="utf-8"), language="json")
