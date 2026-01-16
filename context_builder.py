from __future__ import annotations

from typing import Any

from models import CacheEntry, State


def build_context(state: State, history: list[CacheEntry]) -> str:
    sections: list[str] = []

    if state.game_notes.strip():
        sections.append(f"## GAME INFO\n{state.game_notes.strip()}")

    if state.session.scene_summary.strip():
        sections.append(f"## CURRENT SCENE\n{state.session.scene_summary.strip()}")

    if history:
        formatted_lines: list[str] = []
        for entry in history:
            formatted_lines.append(f"{entry.source}\n→ {entry.trans}")

        sections.append("## RECENT DIALOGUE\n" + "\n\n".join(formatted_lines))

    return "\n\n".join(sections) if sections else ""


def _extract_text_from_message_content(content: Any) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "\n".join(parts)

    return ""


def extract_last_user_text(messages: list[dict[str, Any]]) -> str:
    for msg in reversed(messages or []):
        if msg.get("role") == "user":
            return _extract_text_from_message_content(msg.get("content"))
    return ""


def inject_context(prompt_template: str, context: str, original_messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Create the outbound messages list for the real LLM request.

    If the prompt_template contains placeholders (default behavior), we wrap the
    last user message's text into the template and send a single user message.

    Otherwise, we keep the original messages and inject context as a system
    message if needed.
    """

    user_text = extract_last_user_text(original_messages)

    if prompt_template.strip() and ("{{text}}" in prompt_template or "{{CONTEXT}}" in prompt_template):
        content = (
            prompt_template.replace("{{CONTEXT}}", context).replace("{{text}}", user_text)
        )
        return [{"role": "user", "content": content}]

    modified: list[dict[str, Any]] = []
    for msg in original_messages or []:
        content = msg.get("content")
        if isinstance(content, str) and "{{CONTEXT}}" in content:
            content = content.replace("{{CONTEXT}}", context)
        if isinstance(content, str) and "{{text}}" in content:
            content = content.replace("{{text}}", user_text)
        modified.append({**msg, "content": content})

    if context and not any(
        isinstance(m.get("content"), str) and "{{CONTEXT}}" in (m.get("content") or "")
        for m in original_messages or []
    ):
        modified.insert(0, {"role": "system", "content": context})

    return modified
