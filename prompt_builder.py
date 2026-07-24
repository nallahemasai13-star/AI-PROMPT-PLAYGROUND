"""
prompt_builder.py
------------------
Turns the user's raw question plus the "prompt engineering" options chosen
in the sidebar (prompt type, audience, output format, response length, and
few-shot examples) into the final list of chat messages sent to the LLM.

Keeping this logic separate from app.py means the prompt-construction
strategy can be tested and evolved independently of the UI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import config
from llm import ChatMessage


@dataclass
class FewShotExample:
    """A single input/output example used for one-shot / few-shot prompting."""
    user_input: str
    ideal_output: str


@dataclass
class PromptOptions:
    """All the knobs exposed in the sidebar that shape the final prompt."""
    system_prompt: str = config.DEFAULT_SYSTEM_PROMPT
    prompt_type: str = "Zero-shot"
    audience: str = "General Public"
    output_format: str = "Plain Text"
    response_length: str = config.DEFAULT_RESPONSE_LENGTH
    examples: List[FewShotExample] = field(default_factory=list)


def _format_instruction(output_format: str) -> str:
    mapping = {
        "Plain Text": "Respond in plain prose without special formatting.",
        "Markdown": "Format your response using Markdown (headings, bold, etc. where useful).",
        "Bullet Points": "Format your response as a bulleted list.",
        "Numbered List": "Format your response as a numbered list.",
        "Table": "Format your response as a Markdown table where appropriate.",
        "JSON": "Respond ONLY with valid JSON. Do not include any prose outside the JSON object.",
        "Code Block": "Respond with the relevant content inside a fenced code block.",
        "Step-by-Step Guide": "Format your response as a clear, sequential step-by-step guide.",
    }
    return mapping.get(output_format, "")


def _audience_instruction(audience: str) -> str:
    return (
        f"Tailor your language, tone, and level of technical depth for the "
        f"following audience: {audience}."
    )


def _length_instruction(response_length: str) -> str:
    return config.RESPONSE_LENGTHS.get(response_length, "")


def build_system_message(options: PromptOptions) -> ChatMessage:
    """
    Compose the full system message by layering the user's custom system
    prompt with structured instructions derived from the selected audience,
    format, and length options.
    """
    parts = [options.system_prompt.strip()]

    audience_instruction = _audience_instruction(options.audience)
    if audience_instruction:
        parts.append(audience_instruction)

    format_instruction = _format_instruction(options.output_format)
    if format_instruction:
        parts.append(format_instruction)

    length_instruction = _length_instruction(options.response_length)
    if length_instruction:
        parts.append(length_instruction)

    combined = "\n".join(f"- {p}" if i > 0 else p for i, p in enumerate(parts))
    return ChatMessage(role="system", content=combined)


def build_messages(
    user_input: str,
    options: PromptOptions,
    conversation_history: Optional[List[ChatMessage]] = None,
) -> List[ChatMessage]:
    """
    Build the full message list to send to the LLM:
      [system] + [few-shot examples as user/assistant pairs] + [prior turns] + [new user turn]

    `conversation_history` should be the prior turns of the *current* chat
    (excluding the new user_input), used so multi-turn context is preserved
    even while prompt-engineering options are applied to the system message.
    """
    messages: List[ChatMessage] = [build_system_message(options)]

    # Zero-shot: no examples injected, regardless of what's stored.
    if options.prompt_type in ("One-shot", "Few-shot") and options.examples:
        example_count = 1 if options.prompt_type == "One-shot" else len(options.examples)
        for example in options.examples[:example_count]:
            if example.user_input.strip():
                messages.append(ChatMessage(role="user", content=example.user_input.strip()))
            if example.ideal_output.strip():
                messages.append(ChatMessage(role="assistant", content=example.ideal_output.strip()))

    if conversation_history:
        messages.extend(conversation_history)

    messages.append(ChatMessage(role="user", content=user_input.strip()))
    return messages


def default_examples_for_type(prompt_type: str) -> List[FewShotExample]:
    """Provide sensible placeholder examples so the UI isn't blank when a
    user switches to One-shot / Few-shot mode."""
    if prompt_type == "One-shot":
        return [FewShotExample(user_input="", ideal_output="")]
    if prompt_type == "Few-shot":
        return [
            FewShotExample(user_input="", ideal_output=""),
            FewShotExample(user_input="", ideal_output=""),
        ]
    return []
