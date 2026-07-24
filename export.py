"""
export.py
---------
Utilities for exporting chat history to JSON and CSV, suitable for wiring
up to Streamlit's `st.download_button`.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Dict, List


def _flatten_messages(chats: List[dict]) -> List[dict]:
    """Flatten the nested chats -> messages structure into a single list of
    rows, convenient for both CSV export and tabular display."""
    rows = []
    for chat in chats:
        for message in chat["messages"]:
            rows.append(
                {
                    "chat_id": chat["id"],
                    "chat_title": chat["title"],
                    "chat_created_at": chat["created_at"],
                    "role": message["role"],
                    "content": message["content"],
                    "timestamp": message["timestamp"],
                    "prompt_type": (message.get("options") or {}).get("prompt_type", ""),
                    "audience": (message.get("options") or {}).get("audience", ""),
                    "output_format": (message.get("options") or {}).get("output_format", ""),
                    "response_length": (message.get("options") or {}).get("response_length", ""),
                    "evaluation_score": (message.get("evaluation") or {}).get("score", ""),
                }
            )
    return rows


def export_to_json(chats: List[dict]) -> bytes:
    """Serialize the full chat history (all chats) to pretty-printed JSON
    bytes, ready for a download button."""
    payload = {
        "export_type": "ai_prompt_playground_history",
        "chat_count": len(chats),
        "chats": chats,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def export_to_csv(chats: List[dict]) -> bytes:
    """Flatten and serialize the full chat history to CSV bytes."""
    rows = _flatten_messages(chats)
    buffer = io.StringIO()

    fieldnames = [
        "chat_id", "chat_title", "chat_created_at", "role", "content",
        "timestamp", "prompt_type", "audience", "output_format",
        "response_length", "evaluation_score",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

    return buffer.getvalue().encode("utf-8")


def export_single_chat_to_json(chat: dict) -> bytes:
    return json.dumps(chat, indent=2, ensure_ascii=False).encode("utf-8")


def export_single_chat_to_csv(chat: dict) -> bytes:
    return export_to_csv([chat])
