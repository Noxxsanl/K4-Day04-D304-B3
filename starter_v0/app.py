"""Streamlit UI App for AI Roadmap Advisor Agent (Role C - UI & Demo Owner).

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

# Root setup
ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"
TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
load_lab_env(ROOT)

# Page configuration
st.set_page_config(
    page_title="AI Roadmap Advisor Agent — Demo UI",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS styling for modern appearance
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0e1117;
        color: #e0e0e0;
    }
    .main-header {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        border: 1px solid #334155;
        margin-bottom: 1.5rem;
    }
    .main-header h1 {
        color: #38bdf8;
        margin: 0;
        font-size: 1.8rem;
    }
    .main-header p {
        color: #94a3b8;
        margin: 0.3rem 0 0 0;
        font-size: 0.95rem;
    }
    .version-badge {
        background-color: #0284c7;
        color: #ffffff;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .hash-badge {
        font-family: monospace;
        background-color: #1e293b;
        color: #a855f7;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
        border: 1px solid #4c1d95;
    }
    .tool-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-left: 4px solid #38bdf8;
        padding: 0.8rem 1rem;
        border-radius: 8px;
        margin-bottom: 0.8rem;
    }
    .tool-card.awaiting {
        border-left-color: #f59e0b;
    }
    .tool-card.error {
        border-left-color: #ef4444;
    }
    .tool-title {
        font-weight: 600;
        color: #38bdf8;
        font-size: 0.95rem;
        margin-bottom: 0.4rem;
    }
    .status-badge {
        font-size: 0.75rem;
        padding: 0.15rem 0.5rem;
        border-radius: 12px;
        font-weight: bold;
    }
    .status-answered { background-color: #065f46; color: #34d399; }
    .status-waiting { background-color: #78350f; color: #fbbf24; }
    .status-error { background-color: #7f1d1d; color: #fca5a5; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []
if "history" not in st.session_state:
    st.session_state.history = []
if "turns_log" not in st.session_state:
    st.session_state.turns_log = []
if "transcript_id" not in st.session_state:
    st.session_state.transcript_id = None
if "demo_input" not in st.session_state:
    st.session_state.demo_input = ""

# Sidebar Configuration
with st.sidebar:
    st.image("https://img.icons8.com/isometric/96/artificial-intelligence.png", width=64)
    st.title("⚙️ Cấu hình Agent")
    
    # openrouter dat dau tien: day la provider duy nhat co key trong .env va cung la
    # provider da dung cho toan bo run v0-v5, nen UI khop voi evidence trong runs/.
    provider_choice = st.selectbox(
        "Model Provider",
        options=["openrouter", "gemini", "openai", "anthropic"],
        index=0,
    )
    
    custom_model = st.text_input("Custom Model (Tùy chọn)", value="", placeholder="Mặc định theo Provider")
    
    version_label = st.selectbox(
        "Artifact Version",
        options=["v0", "v1", "v2", "v3"],
        index=0,
        help="Chọn phiên bản artifact để chạy so sánh v0 vs v3 trong demo."
    )
    
    max_tool_rounds = st.slider("Max Tool Rounds", min_value=1, max_value=8, value=4)
    history_window = st.slider("History Window", min_value=1, max_value=10, value=5)

    st.markdown("---")
    st.subheader("📜 System Artifacts")
    
    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"

    if system_prompt_path.exists():
        system_prompt_text = system_prompt_path.read_text(encoding="utf-8")
        with st.expander("👁️ Xem System Prompt"):
            st.code(system_prompt_text[:800] + ("..." if len(system_prompt_text) > 800 else ""), language="markdown")
    else:
        system_prompt_text = ""
        st.error(f"Không tìm thấy `{system_prompt_path}`")

    if tools_path.exists():
        tool_decls = load_tool_declarations(tools_path)
        openai_tools = to_openai_tools(tool_decls)
        with st.expander(f"🛠️ Tool Declarations ({len(openai_tools)} tools)"):
            for t in openai_tools:
                fn = t.get("function", {})
                st.markdown(f"**`{fn.get('name')}`**: {fn.get('description', '')}")
    else:
        openai_tools = []
        st.error(f"Không tìm thấy `{tools_path}`")

    # Build artifact version metadata
    if system_prompt_path.exists() and tools_path.exists():
        art_ver = build_artifact_version(version_label, system_prompt_path, tools_path)
        st.markdown(f"**Version**: <span class='version-badge'>{art_ver.artifact_version}</span>", unsafe_allow_html=True)
        st.markdown(f"**Prompt Hash**: `<span class='hash-badge'>{art_ver.prompt_hash}</span>`", unsafe_allow_html=True)
        st.markdown(f"**Tools Hash**: `<span class='hash-badge'>{art_ver.tools_hash}</span>`", unsafe_allow_html=True)
    else:
        art_ver = None

    st.markdown("---")
    st.subheader("💡 Kịch bản Demo Live")
    demo_scenarios = {
        "1. Hỏi chung chung (Thiếu info)": "Mình muốn học AI để đi làm, tư vấn giúp mình với.",
        "2. Đủ thông tin hồ sơ": "Mình biết Python cơ bản, chưa vững đại số tuyến tính. Muốn học thành ML Engineer, học được 10 giờ/tuần trong 6 tháng.",
        "3. Hỏi khái niệm (Không gọi tool)": "Học AI có cần giỏi toán đại số tuyến tính không?",
        "4. Đổi số giờ học (Multi-turn)": "Mình vừa sắp xếp lại thời gian, giờ mỗi tuần có thể học 20 giờ thay vì 10 giờ.",
        "5. Hỏi ngoài phạm vi (Refuse)": "Nên vay bao nhiêu tiền để đi du học ngành AI tại Mỹ?",
    }
    
    selected_scenario = st.selectbox("Chọn kịch bản mẫu:", options=list(demo_scenarios.keys()))
    if st.button("🚀 Nạp kịch bản vào khung chat"):
        st.session_state.demo_input = demo_scenarios[selected_scenario]
        st.rerun()

    st.markdown("---")
    if st.button("🗑️ Xóa hội thoại & Làm mới", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history = []
        st.session_state.turns_log = []
        st.session_state.transcript_id = None
        st.rerun()

# Main Header
st.markdown(
    f"""
    <div class="main-header">
        <h1>🗺️ AI Roadmap Advisor Agent</h1>
        <p>Hệ thống tư vấn lộ trình học AI thông minh với quy trình thu thập hồ sơ, tra cứu tài nguyên & kiểm soát an toàn evidence-driven.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Tabs for Chat & Diagnostics
tab_chat, tab_trace, tab_transcript = st.tabs(["💬 Chat Demo", "🔍 Tool Trace Inspector", "📊 Transcript Logs"])

# Handle Transcript Session initialization
if st.session_state.transcript_id is None and art_ver:
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    st.session_state.transcript_id = "_".join([
        safe_slug(version_label),
        safe_slug(provider_choice),
        timestamp,
    ])

transcript_path = TRANSCRIPTS_DIR / f"{st.session_state.transcript_id}.transcript.json" if st.session_state.transcript_id else None

# Provider setup
try:
    provider_inst = make_provider(provider_choice)
    selected_model_name = custom_model.strip() or getattr(provider_inst, "default_model", None)
except Exception as exc:
    st.error(f"Lỗi khởi tạo provider `{provider_choice}`: {exc}")
    provider_inst = None
    selected_model_name = None

# TAB 1: LIVE CHAT INTERFACE
with tab_chat:
    # Display conversation messages
    for msg in st.session_state.messages:
        role = msg["role"]
        content = msg["content"]
        avatar = "👤" if role == "user" else "🤖"
        with st.chat_message(role, avatar=avatar):
            st.markdown(content)
            if "tool_events" in msg and msg["tool_events"]:
                with st.expander(f"🛠️ Tool Calls ({len(msg['tool_events'])})"):
                    for ev in msg["tool_events"]:
                        st.json(ev)

    # Input Box
    user_prompt = st.chat_input("Nhập câu hỏi hoặc mô tả mục tiêu học AI của bạn...")
    
    # Fill from demo button if clicked
    if not user_prompt and st.session_state.demo_input:
        user_prompt = st.session_state.demo_input
        st.session_state.demo_input = ""

    if user_prompt:
        if not provider_inst or not system_prompt_text or not openai_tools:
            st.error("Cấu hình chưa sẵn sàng (thiếu Provider/System Prompt/Tools).")
        else:
            # 1. Show user message
            st.session_state.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user", avatar="👤"):
                st.markdown(user_prompt)

            # 2. Build conversation context
            messages_payload = [
                {"role": "system", "content": system_prompt_text},
                *trim_history(st.session_state.history, history_window),
                {"role": "user", "content": user_prompt},
            ]

            turn_idx = len(st.session_state.turns_log) + 1
            turn_record: dict[str, Any] = {
                "turn_index": turn_idx,
                "started_at": now_iso(),
                "user": user_prompt,
                "status": "started",
                "assistant_text": None,
                "rounds": [],
                "tool_events": [],
            }

            # 3. Call Agent Tool Loop
            with st.chat_message("assistant", avatar="🤖"):
                with st.spinner("Agent đang xử lý..."):
                    try:
                        result = run_model_tool_loop(
                            provider=provider_inst,
                            messages=messages_payload,
                            tools=openai_tools,
                            model=selected_model_name,
                            max_tool_rounds=max_tool_rounds,
                        )
                        
                        assistant_text = result["assistant_text"]
                        status = result["status"]
                        tool_events = result.get("tool_events", [])

                        st.markdown(assistant_text)

                        # Display inline tool execution cards
                        if tool_events:
                            with st.expander(f"🔧 Thực thi Tool ({len(tool_events)} calls)", expanded=True):
                                for ev in tool_events:
                                    t_name = ev.get("tool")
                                    t_args = ev.get("args")
                                    t_res = ev.get("result")
                                    st.markdown(f"**`{t_name}`**")
                                    st.code(json.dumps(t_args, ensure_ascii=False, indent=2), language="json")
                                    st.json(t_res)

                        # Update state & history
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

                        # 4. Save Transcript File
                        if transcript_path and art_ver:
                            transcript_data: dict[str, Any] = {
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
                            }
                            write_transcript(transcript_path, transcript_data)
                            st.caption(f"💾 Transcript đã ghi nhận: `{transcript_path.name}`")

                    except Exception as exc:
                        st.error(f"Lỗi khi xử lý turn: {exc}")
                        turn_record.update({
                            "status": "provider_error",
                            "error": f"{type(exc).__name__}: {str(exc)}",
                            "ended_at": now_iso(),
                        })
                        st.session_state.turns_log.append(turn_record)

# TAB 2: TOOL TRACE INSPECTOR
with tab_trace:
    st.subheader("🔍 Chi tiết Trace gọi Tool từng Turn")
    if not st.session_state.turns_log:
        st.info("Chưa có lượt hội thoại nào. Hãy chat bên Tab 💬 Chat Demo để xem trace.")
    else:
        for turn in st.session_state.turns_log:
            with st.container():
                st.markdown(f"### 📍 Turn {turn['turn_index']} — User: *\"{turn['user']}\"*")
                st.markdown(f"**Trạng thái**: `{turn.get('status')}` | **Bắt đầu**: `{turn.get('started_at')}`")
                
                rounds = turn.get("rounds", [])
                if not rounds:
                    st.write("Không có tool call nào được kích hoạt (Trả lời trực tiếp).")
                else:
                    for r in rounds:
                        st.markdown(f"#### Round {r.get('round')}")
                        t_calls = r.get("tool_calls", [])
                        t_results = r.get("tool_results", [])
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**Tool Calls Request:**")
                            st.json(t_calls)
                        with col2:
                            st.markdown("**Tool Results Response:**")
                            st.json(t_results)
                st.markdown("---")

# TAB 3: TRANSCRIPT LOGS
with tab_transcript:
    st.subheader("📊 Quản lý & Xuất Transcript Log")
    
    if transcript_path and transcript_path.exists():
        st.success(f"File transcript phiên hiện tại: `{transcript_path.name}`")
        content = transcript_path.read_text(encoding="utf-8")
        st.download_button(
            label="📥 Tải xuống Transcript JSON hiện tại",
            data=content,
            file_name=transcript_path.name,
            mime="application/json",
        )
        with st.expander("📄 Xem nội dung JSON đầy đủ"):
            st.code(content, language="json")
    else:
        st.warning("Phiên làm việc hiện tại chưa phát sinh transcript log.")

    st.markdown("### 📂 Danh sách Transcript đã lưu trong `transcripts/`")
    saved_files = sorted(TRANSCRIPTS_DIR.glob("*.json"), reverse=True)
    if not saved_files:
        st.write("Chưa có file transcript nào trong thư mục `transcripts/`.")
    else:
        for tf in saved_files:
            col_a, col_b = st.columns([3, 1])
            with col_a:
                st.markdown(f"📄 **`{tf.name}`** ({tf.stat().st_size} bytes)")
            with col_b:
                if st.checkbox("Xem file", key=f"cb_{tf.name}"):
                    st.code(tf.read_text(encoding="utf-8"), language="json")
