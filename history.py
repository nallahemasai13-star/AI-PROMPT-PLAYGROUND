"""
history.py
----------
Manages session-based chat history for the Prompt Playground.

Everything lives in `st.session_state` so history persists only for the
duration of the browser session (no external database required). The data
model supports multiple named chats, each holding an ordered list of
messages plus the prompt-engineering options used to generate them, which
enables features like "Regenerate" and "Export".

Data shape stored in session_state:

st.session_state.chats = {
    "<chat_id>": {
        "id": str,
        "title": str,
        "created_at": iso8601 str,
        "messages": [
            {
                "role": "user" | "assistant",
                "content": str,
                "timestamp": iso8601 str,
                "options": dict | None,   # prompt options used (user turns)
                "evaluation": dict | None # evaluation result (user turns)
            },
            ...
        ],
    },
    ...
}
st.session_state.active_chat_id = "<chat_id>"
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict, List, Optional

import streamlit as st

import config


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def init_session_state() -> None:
    """Ensure all required keys exist in session_state. Safe to call on
    every rerun."""
    if "chats" not in st.session_state:
        st.session_state.chats = {}
    if "active_chat_id" not in st.session_state:
        st.session_state.active_chat_id = None
    if "pending_response" not in st.session_state:
        st.session_state.pending_response = False

    if st.session_state.active_chat_id is None:
        new_chat()


def new_chat(title: str = "New Chat") -> str:
    """Create a new empty chat, make it active, and return its id."""
    chat_id = str(uuid.uuid4())
    st.session_state.chats[chat_id] = {
        "id": chat_id,
        "title": title,
        "created_at": _now_iso(),
        "messages": [],
    }
    st.session_state.active_chat_id = chat_id

    # Enforce a safety cap on stored sessions (drop oldest).
    if len(st.session_state.chats) > config.MAX_HISTORY_SESSIONS:
        oldest_id = min(
            st.session_state.chats,
            key=lambda cid: st.session_state.chats[cid]["created_at"],
        )
        if oldest_id != chat_id:
            del st.session_state.chats[oldest_id]

    return chat_id


def get_active_chat() -> dict:
    return st.session_state.chats[st.session_state.active_chat_id]


def set_active_chat(chat_id: str) -> None:
    if chat_id in st.session_state.chats:
        st.session_state.active_chat_id = chat_id


def add_message(
    role: str,
    content: str,
    options: Optional[dict] = None,
    evaluation: Optional[dict] = None,
) -> None:
    """Append a message to the currently active chat."""
    chat = get_active_chat()
    chat["messages"].append(
        {
            "role": role,
            "content": content,
            "timestamp": _now_iso(),
            "options": options,
            "evaluation": evaluation,
        }
    )
    # Auto-title the chat from the first user message.
    if role == "user" and chat["title"] == "New Chat":
        title = content.strip().splitlines()[0][:50]
        chat["title"] = title if title else "New Chat"


def update_last_assistant_message(content: str) -> None:
    """Replace the content of the most recent assistant message (used for
    regenerate)."""
    chat = get_active_chat()
    for message in reversed(chat["messages"]):
        if message["role"] == "assistant":
            message["content"] = content
            message["timestamp"] = _now_iso()
            return


def remove_last_assistant_message() -> None:
    """Pop the last assistant message, e.g. before regenerating it."""
    chat = get_active_chat()
    for i in range(len(chat["messages"]) - 1, -1, -1):
        if chat["messages"][i]["role"] == "assistant":
            del chat["messages"][i]
            return


def get_last_user_message() -> Optional[dict]:
    chat = get_active_chat()
    for message in reversed(chat["messages"]):
        if message["role"] == "user":
            return message
    return None


def clear_active_chat() -> None:
    """Clear messages in the active chat but keep the chat entry itself."""
    chat = get_active_chat()
    chat["messages"] = []
    chat["title"] = "New Chat"


def delete_chat(chat_id: str) -> None:
    if chat_id in st.session_state.chats:
        del st.session_state.chats[chat_id]
    if st.session_state.active_chat_id == chat_id:
        remaining = list(st.session_state.chats.keys())
        if remaining:
            st.session_state.active_chat_id = remaining[-1]
        else:
            new_chat()


def all_chats_sorted() -> List[dict]:
    """Return all chats, most recently created first."""
    return sorted(
        st.session_state.chats.values(),
        key=lambda c: c["created_at"],
        reverse=True,
    )


def conversation_as_chat_messages(chat: dict):
    """Convert a stored chat's messages into llm.ChatMessage objects for
    sending prior turns back to the model (used for multi-turn context)."""
    from llm import ChatMessage

    return [
        ChatMessage(role=m["role"], content=m["content"])
        for m in chat["messages"]
    ]
