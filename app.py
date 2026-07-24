"""
app.py
------
Entry point for the AI Prompt Playground Streamlit application.

This module is intentionally "thin" on business logic — it wires together
the sidebar controls, the chat rendering, and the bottom input box, while
delegating actual work to:

  config.py          static configuration & options
  llm.py              Groq API client
  prompt_builder.py   turns options + user text into LLM messages
  evaluator.py         prompt quality scoring & suggestions
  history.py           session-based chat storage
  export.py            JSON / CSV export
  styles.py             custom
  """
from __future__ import annotations

from dotenv import load_dotenv

# Load variables from .env file
load_dotenv()


# Load environment variables from a local .env file (if present) before
# anything else runs, so GROQ_API_KEY set there is picked up by llm.py's
# os.environ lookup. This is optional — env vars and Streamlit secrets
# still work exactly as before if you don't use a .env file.
import os
import streamlit as st

import html
import json
from dataclasses import asdict
api_key = os.getenv("GROQ_API_KEY")
st.write("API Key loaded:", api_key is not None)
import config
import export
import history
from evaluator import EvaluationResult, evaluate_prompt
from llm import LLMError, chat_completion_stream
from prompt_builder import FewShotExample, PromptOptions, build_messages
from styles import get_custom_css

# ==============================================================================
# Page setup
# ==============================================================================
st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="centered",
    initial_sidebar_state="expanded",
)

if "theme" not in st.session_state:
    st.session_state.theme = "light"

st.markdown(get_custom_css(st.session_state.theme), unsafe_allow_html=True)

history.init_session_state()

# Settings defaults, stored in session_state so they persist across reruns.
_DEFAULTS = {
    "settings_model": config.DEFAULT_MODEL,
    "settings_temperature": config.DEFAULT_TEMPERATURE,
    "settings_top_p": config.DEFAULT_TOP_P,
    "settings_system_prompt": config.DEFAULT_SYSTEM_PROMPT,
    "settings_prompt_type": config.PROMPT_TYPES[0],
    "settings_audience": config.AUDIENCES[0],
    "settings_output_format": config.OUTPUT_FORMATS[0],
    "settings_response_length": config.DEFAULT_RESPONSE_LENGTH,
    "settings_examples": [],  # list[FewShotExample]
    "settings_eval_enabled": True,
    "settings_eval_use_llm": False,
    "settings_api_key_override": "",
}
for key, value in _DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==============================================================================
# Helpers
# ==============================================================================
def _current_options() -> PromptOptions:
    return PromptOptions(
        system_prompt=st.session_state.settings_system_prompt,
        prompt_type=st.session_state.settings_prompt_type,
        audience=st.session_state.settings_audience,
        output_format=st.session_state.settings_output_format,
        response_length=st.session_state.settings_response_length,
        examples=st.session_state.settings_examples,
    )


def _relative_time_label(iso_timestamp: str) -> str:
    """Turn an ISO timestamp into a friendly 'Today, HH:MM AM/PM' style
    label for the sidebar history cards, falling back gracefully."""
    from datetime import datetime, date

    try:
        dt = datetime.fromisoformat(iso_timestamp)
    except (ValueError, TypeError):
        return iso_timestamp

    today = date.today()
    time_part = dt.strftime("%I:%M %p").lstrip("0")
    if dt.date() == today:
        return f"Today, {time_part}"
    return dt.strftime("%b %d, ") + time_part


def _copy_button(text: str, key: str) -> None:
    """Render a small 'Copy' button that copies `text` to the clipboard via
    a tiny embedded JS snippet (no external clipboard libraries needed)."""
    safe_text = json.dumps(text)
    st.components.v1.html(
        f"""
        <button id="{key}" style="
            background-color:#ffffff;color:#55565c;border:1px solid #e3e4e8;
            border-radius:8px;padding:4px 10px;font-size:12px;cursor:pointer;
            font-family:inherit;box-shadow:0 1px 2px rgba(16,24,40,0.06);">
            📋 Copy
        </button>
        <script>
        document.getElementById("{key}").addEventListener("click", function() {{
            navigator.clipboard.writeText({safe_text});
            this.innerText = "✅ Copied";
            setTimeout(() => this.innerText = "📋 Copy", 1500);
        }});
        </script>
        """,
        height=34,
    )


def _render_message(message: dict, is_last_assistant: bool) -> None:
    role = message["role"]
    content = message["content"]
    timestamp = message.get("timestamp", "")

    # Escape user-provided / model-provided text before injecting into HTML,
    # since bubbles are rendered via raw markdown for full layout control.
    safe_content = html.escape(content).replace("\n", "<br>")

    is_warning = role == "assistant" and content.startswith("⚠️")
    bubble_classes = f"msg-bubble {role}" + (" warning" if is_warning else "")
    meta_extra = (
        '<span class="read-check">✓</span>' if role == "user" else ""
    )

    with st.container():
        st.markdown(
            f"""
            <div class="msg-row {role}">
                <div class="avatar {'user' if role == 'user' else 'assistant'}">{'🧑' if role=='user' else '🤖'}</div>
                <div>
                    <div class="{bubble_classes}">{safe_content}</div>
                    <div class="msg-meta">{timestamp}{meta_extra}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Evaluation card, shown under user messages when available.
        if role == "user" and message.get("evaluation"):
            _render_evaluation_card(message["evaluation"])

        # Action row for assistant messages: copy + (regenerate on last only)
        if role == "assistant":
            cols = st.columns([1, 1, 6])
            with cols[0]:
                _copy_button(content, key=f"copy_{id(message)}")
            if is_last_assistant:
                with cols[1]:
                    if st.button("🔄 Regenerate", key=f"regen_{id(message)}"):
                        _regenerate_last_response()


def _render_evaluation_card(evaluation: dict) -> None:
    score = evaluation.get("score", 0)
    color = "#22c55e" if score >= 75 else "#eab308" if score >= 50 else "#ef4444"
    strengths = evaluation.get("strengths", [])
    weaknesses = evaluation.get("weaknesses", [])
    suggestions = evaluation.get("suggestions", [])

    with st.expander(f"📊 Prompt evaluation — score {score}/100", expanded=False):
        st.markdown(
            f'<span class="eval-score-badge" style="background-color:{color}22;'
            f'color:{color};">{score}/100</span>',
            unsafe_allow_html=True,
        )
        st.markdown("**✅ Strengths**")
        for s in strengths:
            st.markdown(f"- {s}")
        st.markdown("**⚠️ Weaknesses**")
        for w in weaknesses:
            st.markdown(f"- {w}")
        st.markdown("**💡 Suggestions to improve**")
        for sug in suggestions:
            st.markdown(f"- {sug}")


def _typing_indicator_placeholder():
    placeholder = st.empty()
    placeholder.markdown(
        """
        <div class="msg-row assistant">
            <div class="avatar assistant">🤖</div>
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    return placeholder


def _stream_assistant_reply(messages, placeholder) -> str:
    """Stream the model's reply into `placeholder`, updating incrementally
    to create a live typing effect. Returns the full text once complete."""
    full_text = ""
    try:
        for chunk in chat_completion_stream(
            messages,
            model=st.session_state.settings_model,
            temperature=st.session_state.settings_temperature,
            top_p=st.session_state.settings_top_p,
        ):
            full_text += chunk
            safe_partial = html.escape(full_text).replace("\n", "<br>")
            placeholder.markdown(
                f"""
                <div class="msg-row assistant">
                    <div class="avatar assistant">🤖</div>
                    <div class="msg-bubble assistant">{safe_partial}▌</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    except LLMError as exc:
        full_text = f"⚠️ Error contacting Groq API: {exc}"
        safe_error = html.escape(full_text).replace("\n", "<br>")
        placeholder.markdown(
            f"""
            <div class="msg-row assistant">
                <div class="avatar assistant">🤖</div>
                <div class="msg-bubble assistant warning">{safe_error}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    return full_text


def _send_user_message(user_input: str) -> None:
    if not user_input.strip():
        return

    options = _current_options()
    chat = history.get_active_chat()
    prior_history = history.conversation_as_chat_messages(chat)

    evaluation_dict = None
    if st.session_state.settings_eval_enabled:
        result: EvaluationResult = evaluate_prompt(
            user_input,
            use_llm=st.session_state.settings_eval_use_llm,
            model=st.session_state.settings_model,
        )
        evaluation_dict = asdict(result)

    history.add_message("user", user_input, options=asdict(options), evaluation=evaluation_dict)

    # Re-render the newly added user message immediately.
    _render_message(chat["messages"][-1], is_last_assistant=False)

    # Show typing indicator, then stream the real response in its place.
    placeholder = _typing_indicator_placeholder()
    llm_messages = build_messages(user_input, options, conversation_history=prior_history)
    reply_text = _stream_assistant_reply(llm_messages, placeholder)
    placeholder.empty()

    history.add_message("assistant", reply_text)
    st.rerun()


def _regenerate_last_response() -> None:
    last_user = history.get_last_user_message()
    if not last_user:
        return

    options_dict = last_user.get("options") or asdict(_current_options())
    options = PromptOptions(
        system_prompt=options_dict.get("system_prompt", config.DEFAULT_SYSTEM_PROMPT),
        prompt_type=options_dict.get("prompt_type", "Zero-shot"),
        audience=options_dict.get("audience", "General Public"),
        output_format=options_dict.get("output_format", "Plain Text"),
        response_length=options_dict.get("response_length", config.DEFAULT_RESPONSE_LENGTH),
        examples=[FewShotExample(**e) if isinstance(e, dict) else e
                  for e in options_dict.get("examples", [])],
    )

    history.remove_last_assistant_message()
    chat = history.get_active_chat()
    # History excluding the very last user message (it's re-added by build_messages).
    prior_history = history.conversation_as_chat_messages(chat)[:-1]

    placeholder = _typing_indicator_placeholder()
    llm_messages = build_messages(last_user["content"], options, conversation_history=prior_history)
    reply_text = _stream_assistant_reply(llm_messages, placeholder)
    placeholder.empty()

    history.add_message("assistant", reply_text)
    st.rerun()


# ==============================================================================
# Sidebar
# ==============================================================================
with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-brand">
            <div class="sidebar-brand-icon">{config.APP_ICON}</div>
            <div class="sidebar-brand-text">
                <h1>{config.APP_TITLE}</h1>
                <p>Design • Test • Improve</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("➕ New Chat", type="primary", use_container_width=True):
        history.new_chat()
        st.rerun()

    st.markdown('<div class="sidebar-section-label">Prompt History</div>', unsafe_allow_html=True)
    chats = history.all_chats_sorted()
    if not chats:
        st.caption("No conversations yet.")
    for chat in chats[:config.MAX_HISTORY_SESSIONS]:
        is_active = chat["id"] == st.session_state.active_chat_id
        with st.container(border=True):
            if is_active:
                st.markdown('<span class="active-chat-marker"></span>', unsafe_allow_html=True)
            col_a, col_b = st.columns([5, 1])
            with col_a:
                st.markdown(
                    f"""
                    <div class="history-card-title">💬 {chat['title'] or 'New Chat'}</div>
                    <div class="history-card-time">{_relative_time_label(chat['created_at'])}</div>
                    """,
                    unsafe_allow_html=True,
                )
            with col_b:
                if st.button("🗑️", key=f"del_{chat['id']}", help="Delete this chat"):
                    history.delete_chat(chat["id"])
                    st.rerun()
            if not is_active:
                if st.button("Open", key=f"hist_{chat['id']}", use_container_width=True):
                    history.set_active_chat(chat["id"])
                    st.rerun()

    st.markdown('<div class="sidebar-section-label">Export</div>', unsafe_allow_html=True)
    all_chats_list = list(st.session_state.chats.values())
    exp_col1, exp_col2 = st.columns(2)
    with exp_col1:
        st.download_button(
            "⬇ JSON",
            data=export.export_to_json(all_chats_list),
            file_name="prompt_playground_history.json",
            mime="application/json",
            use_container_width=True,
        )
    with exp_col2:
        st.download_button(
            "⬇ CSV",
            data=export.export_to_csv(all_chats_list),
            file_name="prompt_playground_history.csv",
            mime="text/csv",
            use_container_width=True,
        )

    if st.button("🧹 Clear Conversation", use_container_width=True):
        history.clear_active_chat()
        st.rerun()

    st.markdown('<div class="sidebar-section-label">Settings</div>', unsafe_allow_html=True)
    with st.expander("⚙️ Model & API", expanded=False):
        from llm import get_api_key

        key_present = bool(get_api_key())
        st.markdown(
            f"API key status: {'🟢 Detected' if key_present else '🔴 Not found'}"
        )
        st.caption(
            "Set the `GROQ_API_KEY` environment variable or add it to "
            "`.streamlit/secrets.toml` as `GROQ_API_KEY = \"...\"`."
        )
        st.session_state.settings_model = st.selectbox(
            "Model", config.AVAILABLE_MODELS,
            index=config.AVAILABLE_MODELS.index(st.session_state.settings_model),
        )
        st.session_state.settings_temperature = st.slider(
            "Temperature", 0.0, 2.0, st.session_state.settings_temperature, 0.05
        )
        st.session_state.settings_top_p = st.slider(
            "Top-p", 0.0, 1.0, st.session_state.settings_top_p, 0.05
        )

    with st.expander("🧭 Prompt Engineering", expanded=True):
        st.session_state.settings_system_prompt = st.text_area(
            "System Prompt", st.session_state.settings_system_prompt, height=100
        )
        st.session_state.settings_prompt_type = st.radio(
            "Prompt Type", config.PROMPT_TYPES,
            index=config.PROMPT_TYPES.index(st.session_state.settings_prompt_type),
            horizontal=True,
        )
        st.session_state.settings_audience = st.selectbox(
            "Audience", config.AUDIENCES,
            index=config.AUDIENCES.index(st.session_state.settings_audience),
        )
        st.session_state.settings_output_format = st.selectbox(
            "Output Format", config.OUTPUT_FORMATS,
            index=config.OUTPUT_FORMATS.index(st.session_state.settings_output_format),
        )
        st.session_state.settings_response_length = st.select_slider(
            "Response Length",
            options=list(config.RESPONSE_LENGTHS.keys()),
            value=st.session_state.settings_response_length,
        )

        if st.session_state.settings_prompt_type in ("One-shot", "Few-shot"):
            st.markdown("**Examples**")
            max_examples = 1 if st.session_state.settings_prompt_type == "One-shot" else 5
            if not st.session_state.settings_examples:
                st.session_state.settings_examples = [FewShotExample("", "")]

            for idx, example in enumerate(st.session_state.settings_examples[:max_examples]):
                st.caption(f"Example {idx + 1}")
                example.user_input = st.text_input(
                    f"Input {idx + 1}", example.user_input, key=f"ex_in_{idx}"
                )
                example.ideal_output = st.text_area(
                    f"Ideal output {idx + 1}", example.ideal_output, key=f"ex_out_{idx}", height=70
                )

            if st.session_state.settings_prompt_type == "Few-shot":
                col_add, col_rm = st.columns(2)
                with col_add:
                    if len(st.session_state.settings_examples) < max_examples and st.button("➕ Add example"):
                        st.session_state.settings_examples.append(FewShotExample("", ""))
                        st.rerun()
                with col_rm:
                    if len(st.session_state.settings_examples) > 1 and st.button("➖ Remove last"):
                        st.session_state.settings_examples.pop()
                        st.rerun()

    with st.expander("📊 Evaluation", expanded=False):
        st.session_state.settings_eval_enabled = st.checkbox(
            "Evaluate prompts automatically", st.session_state.settings_eval_enabled
        )
        st.session_state.settings_eval_use_llm = st.checkbox(
            "Use LLM for deeper evaluation (uses an extra API call)",
            st.session_state.settings_eval_use_llm,
        )


# ==============================================================================
# Top status bar: connection badge + theme toggle
# ==============================================================================
from llm import get_api_key as _get_api_key_for_badge

_api_key = _get_api_key_for_badge()
_connected = bool(_api_key)
_masked_key = (_api_key[:6] + "•" * 10) if _api_key else "not set"

bar_col1, bar_col2 = st.columns([6, 1])
with bar_col1:
    st.markdown(
        f"""
        <div class="top-bar">
            <div class="status-badge">
                ⚡ <span class="model-name">{st.session_state.settings_model}</span>
                <span style="opacity:0.5;">({_masked_key})</span>
                <span class="status-dot {'connected' if _connected else 'disconnected'}"></span>
                <span class="status-text {'connected' if _connected else 'disconnected'}">
                    {'Connected' if _connected else 'Disconnected'}
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with bar_col2:
    st.markdown('<div class="theme-toggle-wrap">', unsafe_allow_html=True)
    toggle_icon = "🌙" if st.session_state.theme == "light" else "☀️"
    if st.button(toggle_icon, key="theme_toggle", help="Toggle light / dark theme"):
        st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# Main chat area
# ==============================================================================
active_chat = history.get_active_chat()

if not active_chat["messages"]:
    st.markdown(
        f"""
        <div class="chat-header">
            <h1>{config.APP_ICON} {config.APP_TITLE}</h1>
            <p>{config.APP_SUBTITLE} — configure options in the sidebar, then start typing below.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Determine index of the last assistant message so we know where to show
# the Regenerate button.
last_assistant_idx = None
for i, m in enumerate(active_chat["messages"]):
    if m["role"] == "assistant":
        last_assistant_idx = i

for i, message in enumerate(active_chat["messages"]):
    _render_message(message, is_last_assistant=(i == last_assistant_idx))

# ==============================================================================
# Bottom input
# ==============================================================================
user_prompt = st.chat_input("Message the Prompt Playground…")
if user_prompt:
    _send_user_message(user_prompt)