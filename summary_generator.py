from __future__ import annotations

from models import CacheEntry, State


def build_summary_prompt(
    state: State,
    history: list[CacheEntry]
) -> str:
    """Build the prompt for summary generation with all placeholders replaced."""

    prompt = state.summary_settings.prompt

    # 1. Insert game notes
    if state.game_notes.strip():
        game_notes_section = f"Game info:\n{state.game_notes}"
    else:
        game_notes_section = ""
    prompt = prompt.replace("{{GAME_NOTES}}", game_notes_section)

    # 2. Insert previous summary (if enabled and exists)
    if (state.summary_settings.include_previous_summary
            and state.session.scene_summary.strip()):
        previous_section = f"Previous summary:\n{state.session.scene_summary}"
    else:
        previous_section = ""
    prompt = prompt.replace("{{PREVIOUS_SUMMARY}}", previous_section)

    # 3. Insert dialogue history
    dialogue = "\n\n".join([
        f"{entry.source}\n→ {entry.trans}"
        for entry in history
    ])
    prompt = prompt.replace("{{DIALOGUE}}", dialogue)

    # Clean up empty lines from unused placeholders
    while "\n\n\n" in prompt:
        prompt = prompt.replace("\n\n\n", "\n\n")

    return prompt.strip()
