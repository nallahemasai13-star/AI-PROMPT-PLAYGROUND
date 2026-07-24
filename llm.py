"""
llm.py
------
Thin, resilient client around the Groq (xAI) Chat Completions API.

Responsibilities:
  * Resolve the API key from environment variables or Streamlit secrets.
  * Send chat completion requests (streaming and non-streaming).
  * Normalize errors into a single `LLMError` so callers don't need to know
    about `requests` internals.
  * Retry transient failures with simple exponential backoff.

This module has no Streamlit UI code in it (aside from optional secrets
lookup) so it can be unit tested independently of the app.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Generator, List, Optional

import requests

import config


class LLMError(Exception):
    """Raised whenever the Groq API cannot be reached or returns an error."""


@dataclass
class ChatMessage:
    """A single message in a chat conversation, OpenAI/Groq schema."""
    role: str  # "system" | "user" | "assistant"
    content: str

    def to_dict(self) -> dict:
        return {"role": self.role, "content": self.content}


def get_api_key() -> Optional[str]:
    """
    Resolve the Groq API key.

    Resolution order:
      1. `GROQ_API_KEY` environment variable.
      2. Streamlit secrets (`st.secrets["GROQ_API_KEY"]`) if a Streamlit
         runtime is active and secrets have been configured.

    Returns None if no key could be found; callers should surface a clear
    message to the user rather than crash.
    """
    import os

    key = os.environ.get(config.GROQ_API_KEY_ENV_VAR)
    if key:
        return key

    try:
        import streamlit as st
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        # No Streamlit runtime, no secrets.toml, or key not present.
        pass

    return None


def _headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def _build_payload(
    messages: List[ChatMessage],
    model: str,
    temperature: float,
    top_p: float,
    stream: bool,
) -> dict:
    return {
        "model": model,
        "messages": [m.to_dict() for m in messages],
        "temperature": temperature,
        "top_p": top_p,
        "stream": stream,
    }


def chat_completion(
    messages: List[ChatMessage],
    model: str = config.DEFAULT_MODEL,
    temperature: float = config.DEFAULT_TEMPERATURE,
    top_p: float = config.DEFAULT_TOP_P,
) -> str:
    """
    Send a non-streaming chat completion request and return the assistant's
    reply text. Raises LLMError on failure.
    """
    api_key = get_api_key()
    if not api_key:
        raise LLMError(
            "No Groq API key found. Set the GROQ_API_KEY environment "
            "variable or add it to Streamlit secrets."
        )

    payload = _build_payload(messages, model, temperature, top_p, stream=False)

    last_error: Optional[Exception] = None
    for attempt in range(config.MAX_RETRIES + 1):
        try:
            response = requests.post(
                config.GROQ_CHAT_ENDPOINT,
                headers=_headers(api_key),
                json=payload,
                timeout=config.REQUEST_TIMEOUT_SECONDS,
            )
            if response.status_code == 200:
                data = response.json()
                return data["choices"][0]["message"]["content"]

            # Non-200: capture a helpful message and decide whether to retry.
            error_detail = _extract_error_detail(response)
            if response.status_code in (429, 500, 502, 503, 504) and attempt < config.MAX_RETRIES:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise LLMError(f"Groq API error ({response.status_code}): {error_detail}")

        except requests.exceptions.Timeout as exc:
            last_error = exc
            if attempt < config.MAX_RETRIES:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise LLMError("Request to Groq API timed out. Please try again.") from exc

        except requests.exceptions.RequestException as exc:
            last_error = exc
            if attempt < config.MAX_RETRIES:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise LLMError(f"Network error contacting Groq API: {exc}") from exc

    # Should not be reached, but keeps type-checkers happy.
    raise LLMError(f"Failed to get a response from Groq API: {last_error}")


def chat_completion_stream(
    messages: List[ChatMessage],
    model: str = config.DEFAULT_MODEL,
    temperature: float = config.DEFAULT_TEMPERATURE,
    top_p: float = config.DEFAULT_TOP_P,
) -> Generator[str, None, None]:
    """
    Send a streaming chat completion request, yielding text chunks as they
    arrive (Server-Sent Events, OpenAI-compatible `data: {...}` lines).

    Falls back gracefully: if the stream errors out mid-way, the exception
    is raised as LLMError so the caller can show a partial-response notice.
    """
    api_key = get_api_key()
    if not api_key:
        raise LLMError(
            "No Groq API key found. Set the GROQ_API_KEY environment "
            "variable or add it to Streamlit secrets."
        )

    payload = _build_payload(messages, model, temperature, top_p, stream=True)

    try:
        with requests.post(
            config.GROQ_CHAT_ENDPOINT,
            headers=_headers(api_key),
            json=payload,
            timeout=config.REQUEST_TIMEOUT_SECONDS,
            stream=True,
        ) as response:
            if response.status_code != 200:
                error_detail = _extract_error_detail(response)
                raise LLMError(f"Groq API error ({response.status_code}): {error_detail}")

            for line in response.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[len("data:"):].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                    delta = chunk["choices"][0]["delta"].get("content")
                    if delta:
                        yield delta
                except (json.JSONDecodeError, KeyError, IndexError):
                    # Skip malformed / keep-alive lines silently.
                    continue

    except requests.exceptions.RequestException as exc:
        raise LLMError(f"Network error contacting Groq API: {exc}") from exc


def _extract_error_detail(response: requests.Response) -> str:
    """Best-effort extraction of a human-readable error message from a
    non-200 response body."""
    try:
        body = response.json()
        return body.get("error", {}).get("message", response.text[:300])
    except Exception:
        return response.text[:300] if response.text else "Unknown error"
