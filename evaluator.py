"""
evaluator.py
------------
Evaluates the quality of a user-authored prompt and produces actionable
improvement suggestions.

Two evaluation modes are supported:
  1. Heuristic (default, fast, offline) - rule-based scoring across a few
     well-known prompt-engineering dimensions (clarity, specificity,
     context, constraints, length).
  2. LLM-assisted (optional) - asks the configured Groq model to critique
     the prompt itself, for a more nuanced review. Falls back to heuristic
     output if the API call fails.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from llm import ChatMessage, LLMError, chat_completion


@dataclass
class EvaluationResult:
    score: int  # 0-100
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


VAGUE_WORDS = {
    "something", "stuff", "things", "good", "nice", "better", "some",
    "etc", "whatever", "anything",
}

QUESTION_WORDS = {"what", "why", "how", "when", "where", "who", "which"}


def heuristic_evaluate(prompt: str) -> EvaluationResult:
    """
    Score a prompt on a 0-100 scale using simple, explainable heuristics.
    This has no external dependencies and always succeeds, so it's used as
    the baseline (and fallback) evaluator.
    """
    text = prompt.strip()
    result = EvaluationResult(score=0)

    if not text:
        result.weaknesses.append("The prompt is empty.")
        result.suggestions.append("Write a clear question or instruction before evaluating.")
        return result

    words = re.findall(r"\b\w+\b", text.lower())
    word_count = len(words)
    score = 50  # start from a neutral baseline and adjust

    # --- Length -----------------------------------------------------------
    if word_count < 4:
        score -= 20
        result.weaknesses.append("The prompt is very short and likely lacks context.")
        result.suggestions.append("Add more detail: what outcome do you want, and why?")
    elif 4 <= word_count <= 60:
        score += 10
        result.strengths.append("The prompt length is reasonable and focused.")
    else:
        score += 2
        result.strengths.append("The prompt provides substantial context.")
        result.suggestions.append("Consider trimming unrelated details so the core ask stays clear.")

    # --- Clarity: presence of a clear instruction or question -------------
    has_question_mark = "?" in text
    starts_with_verb_like = bool(re.match(r"^(write|explain|summarize|list|compare|generate|create|"
                                           r"analyze|translate|describe|design|build|debug|refactor|"
                                           r"outline|draft)\b", text.strip().lower()))
    has_question_word = any(w in QUESTION_WORDS for w in words[:5])

    if has_question_mark or starts_with_verb_like or has_question_word:
        score += 15
        result.strengths.append("The prompt clearly states a question or instruction.")
    else:
        score -= 10
        result.weaknesses.append("It's unclear whether this is a question, command, or statement.")
        result.suggestions.append(
            "Start with an action verb (e.g., 'Explain', 'Write', 'Compare') or phrase it as a question."
        )

    # --- Specificity: vague language check ---------------------------------
    vague_hits = [w for w in words if w in VAGUE_WORDS]
    if vague_hits:
        score -= min(15, 5 * len(set(vague_hits)))
        result.weaknesses.append(
            f"Contains vague terms ({', '.join(sorted(set(vague_hits)))}) that reduce specificity."
        )
        result.suggestions.append("Replace vague words with concrete nouns, numbers, or examples.")
    else:
        score += 5
        result.strengths.append("Language is specific rather than vague.")

    # --- Context: does it mention a subject/domain? ------------------------
    if word_count >= 6 and re.search(r"[a-zA-Z]{4,}", text):
        score += 5
        result.strengths.append("The prompt includes enough context to identify the subject matter.")

    # --- Constraints: format/audience/length hints present? ---------------
    constraint_keywords = [
        "format", "audience", "tone", "words", "sentences", "paragraph",
        "example", "step", "list", "table", "json", "code",
    ]
    if any(kw in text.lower() for kw in constraint_keywords):
        score += 10
        result.strengths.append("The prompt hints at desired format or constraints.")
    else:
        result.suggestions.append(
            "Specify the desired output format, length, or audience for more predictable results."
        )

    # --- Multiple unrelated asks in one prompt -----------------------------
    if text.count("?") > 2:
        score -= 5
        result.weaknesses.append("Multiple questions are bundled together, which can dilute focus.")
        result.suggestions.append("Consider splitting this into separate, focused prompts.")

    result.score = max(0, min(100, score))

    if not result.strengths:
        result.strengths.append("N/A")
    if not result.weaknesses:
        result.weaknesses.append("No major issues detected.")
    if not result.suggestions:
        result.suggestions.append("This prompt is in good shape as-is.")

    return result


def llm_evaluate(prompt: str, model: str) -> EvaluationResult:
    """
    Ask the LLM itself to critique the prompt and return structured JSON.
    Raises LLMError if the call fails; caller should catch and fall back to
    `heuristic_evaluate`.
    """
    instruction = (
        "You are an expert prompt engineer. Evaluate the QUALITY of the "
        "following user prompt (not its subject matter). Respond ONLY with "
        "a JSON object with keys: score (integer 0-100), strengths (array "
        "of short strings), weaknesses (array of short strings), "
        "suggestions (array of short, actionable strings). No prose outside "
        "the JSON.\n\nPROMPT TO EVALUATE:\n" + prompt
    )
    messages = [
        ChatMessage(role="system", content="You output only valid JSON, nothing else."),
        ChatMessage(role="user", content=instruction),
    ]
    raw = chat_completion(messages, model=model, temperature=0.2)

    import json
    cleaned = raw.strip()
    # Strip accidental markdown code fences.
    cleaned = re.sub(r"^```(json)?|```$", "", cleaned, flags=re.MULTILINE).strip()
    data = json.loads(cleaned)

    return EvaluationResult(
        score=int(data.get("score", 0)),
        strengths=list(data.get("strengths", [])) or ["N/A"],
        weaknesses=list(data.get("weaknesses", [])) or ["N/A"],
        suggestions=list(data.get("suggestions", [])) or ["N/A"],
    )


def evaluate_prompt(prompt: str, use_llm: bool = False, model: str = "") -> EvaluationResult:
    """
    Public entry point. Tries the LLM-assisted evaluator when requested,
    silently falling back to the heuristic evaluator on any failure so the
    feature never crashes the app.
    """
    if use_llm and model:
        try:
            return llm_evaluate(prompt, model)
        except (LLMError, Exception):
            pass
    return heuristic_evaluate(prompt)
